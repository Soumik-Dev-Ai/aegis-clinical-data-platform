"""Durable import processing. Run from a dedicated worker account."""
from datetime import timedelta
from hashlib import sha256
import shutil
import sqlite3
from time import monotonic
import uuid

from django.conf import settings
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from aegis.archive import unpack
from aegis.contracts import FILES, MIB, POLICY, IntakeError, Limits
from aegis.inspection import digest, inspect_oci, verify_digests
from aegis.normalize import normalize
from aegis.publish import publish_candidate, resolve_terminology
from aegis.quality import load_bindings, review
from aegis.research import assess_evidence, evaluate_primary_sql, evaluate_reference_python
from aegis.disclosure import encode_cohort

from .access import capabilities_for
from .models import (
    Audit, Import, Membership, Part, ResearchExecution, Snapshot,
    TerminologyPackage, Throttle, Workspace,
)
from .transfers import area

RUNNING = ("inspecting", "processing")
RETRIES = 3


def _live(job):
    return not job.dataset.deleted and Membership.objects.filter(
        pk=job.membership_id_at_start, generation=job.membership_generation,
        workspace_id=job.dataset.workspace_id, workspace__active=True, user_id=job.importer_id,
        user__is_active=True, role__in=(Membership.OWNER, Membership.MANAGER),
    ).exists()


def claim():
    # A workspace lock serializes admission and policy mutations.
    ids = list(Import.objects.filter(status="queued").order_by("created_at").values_list(
        "id", "dataset__workspace_id",
    )[:50])
    for job_id, workspace_id in ids:
        with transaction.atomic():
            Workspace.objects.select_for_update().get(pk=workspace_id)
            job = Import.objects.select_for_update(of=("self",)).select_related("dataset").get(pk=job_id)
            if job.status != "queued":
                continue
            if not _live(job):
                job.status, job.reason = "cancelled", "grant_revoked"
                job.save(update_fields=("status", "reason"))
                continue
            if Import.objects.filter(dataset__workspace_id=workspace_id, status__in=RUNNING).exists():
                continue
            job.status = "inspecting"
            job.attempt += 1
            job.lease = uuid.uuid4()
            job.lease_until = timezone.now() + timedelta(minutes=45)
            job.save(update_fields=("status", "attempt", "lease", "lease_until"))
            return job
    return None


def _locked(job):
    Workspace.objects.select_for_update().get(pk=job.dataset.workspace_id)
    return Import.objects.select_for_update(of=("self",)).select_related("dataset").get(pk=job.pk)


def _check(job, status=None, evidence=None, report=None, candidate=None):
    with transaction.atomic():
        current = _locked(job)
        if current.lease != job.lease or current.status not in RUNNING or not _live(current):
            raise IntakeError("job_stopped")
        if current.lease_until <= timezone.now():
            raise IntakeError("worker_lease_expired", retryable=True)
        if status is None:
            return
        current.status = status
        if evidence is not None:
            current.inspect_evidence = evidence
        if report is not None:
            current.report = report
        if candidate is not None:
            current.candidate = candidate
            current.lease = current.lease_until = None
        current.save(update_fields=("status", "inspect_evidence", "report", "candidate", "lease", "lease_until"))
        Audit.objects.create(workspace_id=current.dataset.workspace_id, actor_id=current.importer_id,
                             object_id=current.pk, action=status)


def assemble(job, target):
    parts = area(job.pk) / "parts"
    for role, descriptor in job.manifest.items():
        full = sha256()
        size = 0
        with (target / role).open("xb") as handle:
            for receipt in Part.objects.filter(upload=job, role=role).order_by("number").iterator():
                part_hash = sha256()
                part_size = 0
                with (parts / receipt.blob.hex).open("rb") as part:
                    while block := part.read(1024 * 1024):
                        part_size += len(block)
                        size += len(block)
                        if part_size > receipt.length or size > descriptor["size"]:
                            raise IntakeError("object_integrity")
                        handle.write(block)
                        part_hash.update(block)
                        full.update(block)
                if part_size != receipt.length or part_hash.hexdigest() != receipt.digest:
                    raise IntakeError("object_integrity")
            if size != descriptor["size"] or full.hexdigest() != descriptor["sha256"]:
                raise IntakeError("object_integrity")


def _fail(job, failure):
    with transaction.atomic():
        current = _locked(job)
        if current.lease != job.lease:
            return
        if current.status in RUNNING:
            if not _live(current):
                current.status, current.reason = "cancelled", "grant_revoked"
            elif failure.retryable:
                current.status = "inspection_pending"
                current.reason = failure.reason if current.attempt < RETRIES else "operator_review_required"
            else:
                current.status, current.reason = "blocked", failure.reason
        current.lease = current.lease_until = None
        current.save(update_fields=("status", "reason", "lease", "lease_until"))
        Audit.objects.create(workspace_id=current.dataset.workspace_id, actor_id=current.importer_id,
                             object_id=current.pk, action=current.status)


def _remove(path):
    if path.exists():
        shutil.rmtree(path)


def configured_inspector(directory):
    return inspect_oci(directory, settings.AEGIS_INSPECTION_IMAGE, settings.AEGIS_SIGNATURES)


def _check_space(job):
    total = sum(item["size"] for item in job.manifest.values())
    expanded = min(Limits().total, total * Limits().ratio) if "archive.zip" in job.manifest else total
    if shutil.disk_usage(settings.AEGIS_STORAGE).free < total + 4 * expanded + 64 * MIB:
        raise IntakeError("storage_capacity", retryable=True)


def _run_import_job(job, inspector):
    attempt = area(job.pk) / "attempts" / job.lease.hex
    original = attempt / "source"
    private = attempt / "protected"
    committed = False
    started = monotonic()
    try:
        _check_space(job)
        attempt.mkdir(mode=0o700, parents=True)
        original.mkdir(mode=0o755)
        private.mkdir(mode=0o700)
        assemble(job, original)
        assembled = monotonic()
        # Only this directory is mounted into the unprivileged scan container.
        # Its parent remains private on the worker host.
        original.chmod(0o755)
        for role in job.manifest:
            (original / role).chmod(0o644)
        evidence = inspector(original)
        inspected = monotonic()
        if evidence.get("status") != "clear" or evidence.get("policy") != POLICY:
            raise IntakeError("inspection_incomplete", retryable=True)
        _check(job, "processing", evidence=evidence)
        data = original
        if "archive.zip" in job.manifest:
            verify_digests(original, {"archive.zip": job.manifest["archive.zip"]["sha256"]})
            data = attempt / "extracted"
            data.mkdir(mode=0o700)
            unpack(original / "archive.zip", data)
        if set(evidence.get("digests", ())) != set(FILES) or set(evidence.get("records", ())) != set(FILES):
            raise IntakeError("inspection_incomplete", retryable=True)
        if data == original and any(evidence["digests"][name] != job.manifest[name]["sha256"] for name in FILES):
            raise IntakeError("object_integrity")
        verify_digests(data, evidence["digests"])
        bindings = load_bindings(settings.AEGIS_BINDINGS, settings.AEGIS_BINDINGS_SHA256)
        term_rules, term_digest = _optional_terminology(job.dataset.workspace)
        report = normalize(
            data, private, scope=(str(job.dataset.workspace_id), str(job.dataset_id)),
            key=settings.LINKAGE_KEY.encode(), inspected_counts=evidence["records"],
            trusted_systems=job.declaration["profile"] == "coherent_csv",
            bindings=bindings,
            terminology=term_rules,
            heartbeat=lambda: _check(job),
        )
        verify_digests(data, evidence["digests"])
        if data != original:
            _remove(data)
        report["profile"] = job.declaration["profile"]
        report["bindings"] = settings.AEGIS_BINDINGS_SHA256 or "builtin-v1"
        report["terminology_digest"] = term_digest
        prior = Import.objects.filter(
            dataset_id=job.dataset_id, status="baseline", created_at__lt=job.created_at,
            report__profile=report["profile"], report__bindings=report["bindings"],
            report__ruleset=report["ruleset"],
        ).order_by("-created_at", "-id").first()
        report["baseline"] = str(prior.pk) if prior else None
        report["review"] = review(report, prior.report if prior else None)
        report["artifact_sha256"] = digest(private / "candidate.sqlite3")
        report["elapsed_seconds"] = {
            "assemble": round(assembled - started, 3),
            "inspection": round(inspected - assembled, 3),
            "processing": round(monotonic() - inspected, 3),
        }
        _check(job, "review_required" if report["review"] else "candidate",
               report=report, candidate=job.lease.hex)
        committed = True
    except IntakeError as exc:
        _fail(job, exc)
    except (OSError, sqlite3.OperationalError):
        _fail(job, IntakeError("storage_unavailable", retryable=True))
    finally:
        if not committed:
            # Each attempt owns its own directory. Never remove a successor's work.
            _remove(attempt)
    return True


def _optional_terminology(workspace):
    """Return active approved/pinned terminology when available at intake without blocking unapproved uploads."""
    try:
        term_rules, term_digest, _ = resolve_terminology(workspace, None)
        return term_rules, term_digest
    except IntakeError:
        return None, None


def _has_research_access(ex) -> bool:
    """Confirm actor still holds active membership and research.execute capability at execution boundaries."""
    grant = Membership.objects.select_related("workspace", "user").filter(
        pk=ex.membership_id, generation=ex.membership_generation,
        workspace_id=ex.workspace_id, workspace__active=True,
        user_id=ex.actor_id, user__is_active=True,
    ).first()
    return bool(grant and "research.execute" in capabilities_for(grant, ex.snapshot.dataset_id))


@transaction.atomic
def _run_snapshot_publish():
    snap = Snapshot.objects.select_for_update(of=("self",), skip_locked=True).select_related(
        "workspace", "dataset", "source_import",
    ).filter(status="staging").order_by("created_at", "pk").first()
    if snap is None:
        return False
    pkg = TerminologyPackage.objects.filter(
        workspace_id=snap.workspace_id, digest=snap.dictionary_digest, status="approved",
    ).first()
    try:
        term_rules, term_digest, term_approved = resolve_terminology(
            snap.workspace, pkg.pk if pkg else None,
        )
        if term_digest != snap.dictionary_digest:
            raise IntakeError("terminology_mismatch")
        candidate_path = (
            area(snap.source_import_id) / "attempts" / snap.source_import.candidate /
            "protected" / "candidate.sqlite3"
        )
        publish_candidate(snap, candidate_path, term_rules, term_digest, term_approved)
    except IntakeError as exc:
        snap.status = "failed"
        snap.reason = exc.reason
        snap.save(update_fields=("status", "reason"))
    return True


def _run_research_execution():
    ex_id = ResearchExecution.objects.filter(status="queued").order_by("created_at").values_list("id", flat=True).first()
    if ex_id is None:
        return False
    with transaction.atomic():
        ex = ResearchExecution.objects.select_for_update(of=("self",)).select_related(
            "workspace", "snapshot", "snapshot__dataset", "revision",
        ).filter(pk=ex_id, status="queued").first()
        if not ex:
            return False
        if (ex.snapshot.dataset.deleted or ex.snapshot.status != "published" or
                not _has_research_access(ex)):
            ex.status, ex.reason = "cancelled", "grant_revoked"
            ex.save(update_fields=("status", "reason"))
            return True
        ex.status = "running"
        ex.attempt += 1
        ex.lease = uuid.uuid4()
        ex.lease_until = timezone.now() + timedelta(minutes=10)
        ex.save(update_fields=("status", "attempt", "lease", "lease_until"))

    snap = ex.snapshot
    pkg = TerminologyPackage.objects.filter(
        workspace_id=snap.workspace_id, digest=snap.dictionary_digest, status="approved",
    ).first()
    defn = ex.revision.definition
    try:
        term_rules, digest_value, _ = resolve_terminology(snap.workspace, pkg.pk if pkg else None)
        if digest_value != snap.dictionary_digest:
            raise IntakeError("terminology_mismatch")
        blocked, _ = assess_evidence(snap, defn, term_rules)
    except IntakeError as exc:
        blocked = exc.reason
    if blocked:
        with transaction.atomic():
            current = ResearchExecution.objects.select_for_update().get(pk=ex.pk)
            if current.lease == ex.lease and current.status == "running":
                current.status, current.reason = "evidence_unavailable", blocked
                current.lease = current.lease_until = None
                current.completed_at = timezone.now()
                current.save(update_fields=("status", "reason", "lease", "lease_until", "completed_at"))
        return True

    started = monotonic()
    primary_set = evaluate_primary_sql(snap, defn, term_rules)
    elapsed_ms = max(1, int((monotonic() - started) * 1000))
    ref_set = evaluate_reference_python(snap, defn, term_rules)

    with transaction.atomic():
        current = ResearchExecution.objects.select_for_update(of=("self",)).select_related("snapshot", "snapshot__dataset").get(pk=ex.pk)
        if current.lease != ex.lease or current.status != "running" or current.lease_until <= timezone.now():
            return True
        if (current.snapshot.dataset.deleted or current.snapshot.status != "published" or
                not _has_research_access(current)):
            current.status, current.reason = "cancelled", "grant_revoked"
            current.lease = current.lease_until = None
            current.save(update_fields=("status", "reason", "lease", "lease_until"))
            return True

        current.elapsed_ms = elapsed_ms
        current.lease = current.lease_until = None
        current.completed_at = timezone.now()
        if primary_set != ref_set:
            current.status = "failed"
            current.reason = "verification_failed"
            current.verification_status = "disagreement"
            current.save(update_fields=(
                "status", "reason", "verification_status", "elapsed_ms",
                "lease", "lease_until", "completed_at",
            ))
            return True

        current.status = "completed"
        current.private_count = len(primary_set)
        current.cohort_blob = encode_cohort(primary_set)
        current.verification_status = "ordinary_dual_checked"
        current.result_payload = {
            "status": "completed",
            "snapshot_id": str(snap.pk),
            "revision_id": str(current.revision_id),
            "profile": current.profile,
            "verification_status": "ordinary_dual_checked",
        }
        current.save(update_fields=(
            "status", "elapsed_ms", "private_count", "cohort_blob", "verification_status",
            "result_payload", "lease", "lease_until", "completed_at",
        ))
    return True


_DISPATCH_TURN = 0


def run_one(inspector=configured_inspector):
    """Return False if all queues are idle. Round-robin prevents import floods from starving publish/research."""
    global _DISPATCH_TURN
    def _import_step():
        job = claim()
        if job is None:
            return False
        return _run_import_job(job, inspector)

    steps = (_import_step, _run_snapshot_publish, _run_research_execution)
    start = _DISPATCH_TURN % len(steps)
    _DISPATCH_TURN = (start + 1) % len(steps)
    for offset in range(len(steps)):
        if steps[(start + offset) % len(steps)]():
            return True
    return False


def sweep():
    """Expire stale work, clean terminal uploads, preserve committed candidates."""
    now = timezone.now()
    Throttle.objects.filter(expires_at__lte=now).delete()
    ResearchExecution.objects.filter(status="running", lease_until__lte=now).update(
        status="failed", reason="worker_lease_expired", lease=None, lease_until=None,
    )
    selection = Q(status="uploading", expires_at__lte=now) | Q(lease_until__lte=now) | Q(
        status__in=("cancelled", "expired", "deletion_pending", "blocked", "candidate", "review_required", "baseline"),
        cleanup_done=False,
    )
    ids = list(Import.objects.filter(selection).exclude(
        status="deleted",
    ).order_by("created_at").values_list("id", "dataset__workspace_id")[:100])
    for job_id, workspace_id in ids:
        with transaction.atomic():
            Workspace.objects.select_for_update().get(pk=workspace_id)
            job = Import.objects.select_for_update().get(pk=job_id)
            if job.lease_until and job.lease_until > now:
                continue
            if job.status == "uploading" and job.expires_at <= now:
                job.status, job.reason = "expired", "upload_expired"
            if job.status in RUNNING and job.lease_until and job.lease_until <= now:
                job.status, job.reason = "inspection_pending", "worker_lease_expired"
            if job.status == "inspection_pending" and job.lease:
                _remove(area(job.pk) / "attempts" / job.lease.hex)
            if job.status in ("deletion_pending", "expired", "cancelled", "blocked"):
                _remove(area(job.pk))
                Part.objects.filter(upload=job).delete()
                job.cleanup_done = True
            if job.status in ("candidate", "review_required", "baseline"):
                # Keep completed receipts so a client can reconcile a completed transfer.
                _remove(area(job.pk) / "parts")
                job.cleanup_done = True
            if job.status == "deletion_pending":
                job.status = "deleted"
                job.manifest = job.declaration = job.inspect_evidence = job.report = {}
                job.request_digest = ""
                job.candidate = ""
            job.lease = job.lease_until = None
            job.save(update_fields=("status", "reason", "lease", "lease_until", "manifest",
                                    "declaration", "request_digest", "inspect_evidence", "report",
                                    "candidate", "cleanup_done"))
