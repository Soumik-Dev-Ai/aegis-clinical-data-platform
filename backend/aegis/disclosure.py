"""Centralized privacy and disclosure control across all release channels."""
from hashlib import sha256
import json
import zlib

from django.db import transaction

from intake.http import APIError

PLATFORM_FLOOR = 10
SUPPRESSED_MESSAGE = "Result withheld under the applicable privacy policy."


def encode_cohort(persons: set[bytes]) -> bytes:
    if not persons:
        return b""
    return zlib.compress(b"".join(sorted(persons)), level=6)


def decode_cohort(blob: bytes) -> set[bytes]:
    if not blob:
        return set()
    raw = zlib.decompress(blob)
    return {raw[i:i + 32] for i in range(0, len(raw), 32)}


def suppressed_payload() -> dict:
    return {"status": "suppressed", "message": SUPPRESSED_MESSAGE}


def is_safe_cell(candidate: set[bytes], prior_sets: list[set[bytes]], floor: int) -> bool:
    if len(candidate) < floor:
        return False
    for prior in prior_sets:
        diff_a = len(candidate - prior)
        diff_b = len(prior - candidate)
        if 0 < diff_a < floor or 0 < diff_b < floor:
            return False
    return True


def evaluate_multi_cell_release(
    final_set: set[bytes],
    optional_cells: list[tuple[str, set[bytes]]],
    prior_sets: list[set[bytes]],
    floor: int,
) -> tuple[bool, list[str]]:
    """Prioritize the final answer, then retain safe optional cells in declared order (DEC-S29)."""
    effective_floor = max(PLATFORM_FLOOR, floor)
    if not is_safe_cell(final_set, prior_sets, effective_floor):
        return False, []
    accepted = [final_set]
    kept_names: list[str] = []
    # Check partitions against prior + already accepted cells, including sums/complements.
    for name, cell in optional_cells:
        if is_safe_cell(cell, prior_sets + accepted, effective_floor):
            # Guard against 2-way and n-way disjoint subsets leaving a small remainder in a larger cell.
            safe_combo = True
            for larger in prior_sets + accepted:
                if cell < larger:
                    if 0 < len(larger - cell) < effective_floor:
                        safe_combo = False
                        break
                    union = set(cell)
                    for other in prior_sets + accepted:
                        if other is not larger and other <= larger and union.isdisjoint(other):
                            union |= other
                            rem = len(larger - union)
                            if 0 < rem < effective_floor:
                                safe_combo = False
                                break
                if not safe_combo:
                    break
            if safe_combo:
                accepted.append(cell)
                kept_names.append(name)
    return True, kept_names


def _source_digest(snapshot) -> str:
    """Stable digest of uploaded data contents across dataset versions and copied uploads."""
    source = snapshot.source_import
    digests = (source.inspect_evidence or {}).get("digests")
    if isinstance(digests, dict) and digests:
        return sha256(json.dumps(digests, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    manifest = source.manifest or {}
    if isinstance(manifest, dict) and manifest:
        return sha256(json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return source.request_digest or snapshot.artifact_sha256


def commit_release(workspace_id, execution, actor_id, *, related_cells=None):
    """Serialize release evaluation against related dataset and source disclosure history."""
    from django.db.models import Q
    from intake.access import capabilities_for
    from intake.models import Audit, Dataset, Membership, ReleaseDecision, Workspace

    if execution.status == "evidence_unavailable":
        raise APIError(422, execution.reason or "evidence_unavailable")
    if execution.verification_status == "disagreement":
        raise APIError(409, "verification_failed")
    if execution.status != "completed":
        raise APIError(409, "execution_incomplete")

    cohort = decode_cohort(execution.cohort_blob)
    source_digest = _source_digest(execution.snapshot)

    with transaction.atomic():
        workspace = Workspace.objects.select_for_update().get(pk=workspace_id)
        dataset = Dataset.objects.select_for_update().get(pk=execution.snapshot.dataset_id)
        execution.refresh_from_db()
        if (not workspace.active or dataset.deleted or
                execution.snapshot.status != "published" or
                execution.status != "completed"):
            raise APIError(409, "stale_state")
        membership = Membership.objects.select_related("workspace").filter(
            workspace=workspace, user_id=actor_id, user__is_active=True,
        ).first()
        if not membership:
            raise APIError(403, "forbidden")
        caps = set(capabilities_for(membership, dataset_id=dataset.pk))
        if not (caps & {"research.execute", "report.read", "report.export"}):
            raise APIError(403, "forbidden")

        prior_qs = ReleaseDecision.objects.filter(
            workspace=workspace, status="approved",
        ).filter(Q(dataset=dataset) | (Q(source_digest=source_digest) if source_digest else Q(pk=None)))
        if dataset.history_generation > 1 and not prior_qs.exists():
            raise APIError(503, "disclosure_history_unavailable")

        prior_rows = list(prior_qs.values_list("dataset_id", "approved_count", "cohort_blob"))
        if any(cnt is not None and not blob for _, cnt, blob in prior_rows):
            raise APIError(503, "disclosure_history_unavailable")

        floor = max(PLATFORM_FLOOR, workspace.disclosure_floor)
        same_ds_sets = [decode_cohort(blob) for ds_id, _, blob in prior_rows if blob and ds_id == dataset.pk]
        cross_ds_counts = [len(decode_cohort(blob)) for ds_id, _, blob in prior_rows if blob and ds_id != dataset.pk]
        if related_cells:
            safe, _ = evaluate_multi_cell_release(cohort, related_cells, same_ds_sets, floor)
        else:
            safe = is_safe_cell(cohort, same_ds_sets, floor)
        if safe and any(0 < abs(len(cohort) - prior_n) < floor for prior_n in cross_ds_counts):
            safe = False

        if safe:
            dataset.history_generation += 1
            dataset.save(update_fields=("history_generation",))
            payload = {
                "status": "approved",
                "count": len(cohort),
                "execution_id": str(execution.pk),
                "snapshot_id": str(execution.snapshot_id),
                "revision_id": str(execution.revision_id),
                "profile": execution.profile,
                "verification_status": execution.verification_status,
            }
            decision = ReleaseDecision.objects.create(
                workspace=workspace, dataset=dataset, execution=execution, actor_id=actor_id,
                history_generation=dataset.history_generation, floor=floor, status="approved",
                approved_count=len(cohort), cohort_blob=execution.cohort_blob,
                source_digest=source_digest, payload=payload,
            )
            action = "release_approved"
        else:
            payload = suppressed_payload()
            decision = ReleaseDecision.objects.create(
                workspace=workspace, dataset=dataset, execution=execution, actor_id=actor_id,
                history_generation=dataset.history_generation, floor=floor, status="suppressed",
                approved_count=None, cohort_blob=b"", source_digest=source_digest, payload=payload,
            )
            action = "release_suppressed"
        Audit.objects.create(workspace=workspace, actor_id=actor_id, object_id=decision.pk, action=action)
        return decision
