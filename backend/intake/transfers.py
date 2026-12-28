from datetime import timedelta
import errno
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re
import shutil
import tempfile
from uuid import UUID, uuid4

from django.conf import settings
from django.core import signing
from django.db import transaction
from django.http import JsonResponse
from django.utils import timezone

from aegis.ai_summary import summarize_quality
from aegis.contracts import FILES, MIB, PART_BYTES, Limits
from aegis.quality import explain_failure

from .access import accessible_dataset_ids, capabilities_for, member, recent_mfa, require_capability
from .http import APIError, api, body, required_text
from .models import Audit, Dataset, Import, Membership, Part, Workspace

DIGEST = re.compile(r"[0-9a-f]{64}")
PART_SALT = "aegis.upload-part.v1"
LIMITS = Limits()
OPEN = ("uploading", "queued", "inspecting", "processing", "inspection_pending")


def area(upload_id) -> Path:
    return settings.AEGIS_STORAGE / upload_id.hex


def require_storage(required_bytes):
    """Leave room for the control database even when a local volume fills up."""
    root = settings.AEGIS_STORAGE
    try:
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        free = shutil.disk_usage(root).free
    except OSError as exc:
        raise APIError(503, "storage_unavailable") from exc
    if free < required_bytes + 64 * MIB:
        raise APIError(507, "storage_capacity")


def locked_workspace(request, workspace_id):
    Workspace.objects.select_for_update().filter(pk=workspace_id).first()
    return member(request, workspace_id, write=True)


def visible_upload(grant, upload_id, *, locked=False, own=False):
    queryset = Import.objects.filter(pk=upload_id, dataset__workspace_id=grant.workspace_id,
                                     dataset__deleted=False)
    if own:
        queryset = queryset.filter(importer_id=grant.user_id, membership_id_at_start=grant.pk,
                                   membership_generation=grant.generation)
    job = (queryset.select_for_update(of=("self",)) if locked else queryset).first()
    if not job:
        raise APIError(404, "not_found")
    return job


def ensure_uploading(job):
    if job.expires_at <= timezone.now() or job.status in ("cancelled", "expired"):
        raise APIError(410, "upload_closed")
    if job.status != "uploading":
        raise APIError(409, "upload_finalized")


def manifest_from(data):
    manifest = data.get("files")
    if not isinstance(manifest, dict) or set(manifest) not in (set(FILES), {"archive.zip"}):
        raise APIError(422, "required_file_roles")
    total = 0
    for role, item in manifest.items():
        if (not isinstance(item, dict) or set(item) != {"size", "sha256"} or
                type(item["size"]) is not int or item["size"] < 1 or
                not isinstance(item["sha256"], str) or not DIGEST.fullmatch(item["sha256"])):
            raise APIError(422, "invalid_manifest")
        total += item["size"]
        if item["size"] > (LIMITS.total if role == "archive.zip" else LIMITS.member):
            raise APIError(413, "transfer_size")
    if total > LIMITS.total:
        raise APIError(413, "transfer_size")
    return manifest


@api("GET")
def capabilities(request, workspace_id):
    member(request, workspace_id, write=True)
    return JsonResponse({"maxFileBytes": LIMITS.member, "maxTotalBytes": LIMITS.total, "zipEnabled": True})


@api("POST")
def create_upload(request, workspace_id):
    member(request, workspace_id, write=True)
    data = body(request)
    manifest = manifest_from(data)
    if data.get("synthetic") is not True:
        raise APIError(422, "synthetic_declaration_required")
    declaration = {
        "synthetic": True, "source": required_text(data, "source", 200),
        "purpose": required_text(data, "purpose", 200),
    }
    if data.get("profile") not in (None, "explicit_systems", "coherent_csv"):
        raise APIError(422, "unsupported_profile")
    declaration["profile"] = data.get("profile") or "explicit_systems"
    request_key = request.headers.get("Idempotency-Key")
    if request_key is not None and not re.fullmatch(r"[A-Za-z0-9_.-]{8,128}", request_key):
        raise APIError(422, "invalid_idempotency_key")
    parent = data.get("dataset_id")
    if parent is not None:
        try:
            parent = UUID(parent)
        except (ValueError, TypeError, AttributeError) as exc:
            raise APIError(422, "invalid_dataset") from exc
    name = required_text(data, "name", 80) if not parent else None
    request_digest = sha256(json.dumps(
        [str(parent) if parent else None, name, manifest, declaration],
        sort_keys=True, separators=(",", ":"),
    ).encode()).hexdigest()
    with transaction.atomic():
        grant = locked_workspace(request, workspace_id)
        scoped_key = None
        if request_key is not None:
            scoped_key = sha256(f"{workspace_id}:{grant.pk}:{request_key}".encode()).hexdigest()
            previous = Import.objects.filter(request_key=scoped_key).first()
            if previous:
                if previous.request_digest != request_digest:
                    raise APIError(409, "idempotency_conflict")
                previous = visible_upload(grant, previous.pk, own=True)
                return upload_created(previous, status=200)
        if Import.objects.filter(dataset__workspace_id=workspace_id, status__in=OPEN).exclude(
            status="uploading", expires_at__lte=timezone.now(),
        ).count() >= 5:
            raise APIError(429, "import_capacity")
        reserved = Import.objects.filter(dataset__workspace_id=workspace_id, cleanup_done=False).exclude(
            status="deleted",
        ) | Import.objects.filter(
            dataset__workspace_id=workspace_id, cleanup_done=True, status__in=("candidate", "review_required", "baseline"),
        )
        total_reserved = sum(
            item["size"] for previous in reserved.values_list("manifest", flat=True).iterator()
            for item in previous.values()
        )
        size = sum(item["size"] for item in manifest.values())
        if total_reserved + size > 8192 * MIB:
            raise APIError(429, "storage_capacity")
        expanded = min(LIMITS.total, size * LIMITS.ratio) if "archive.zip" in manifest else size
        require_storage(2 * size + 4 * expanded)
        if Dataset.objects.filter(workspace_id=workspace_id, deleted=False).count() >= 20 and not parent:
            raise APIError(429, "dataset_capacity")
        if parent and Import.objects.filter(dataset_id=parent, dataset__workspace_id=workspace_id).exclude(
            status__in=("deleted", "cancelled", "expired", "blocked"),
        ).count() >= 10:
            raise APIError(429, "version_capacity")
        if parent:
            dataset = Dataset.objects.filter(pk=parent, workspace_id=workspace_id, deleted=False).first()
            if not dataset:
                raise APIError(404, "not_found")
            if dataset.archived:
                raise APIError(409, "dataset_archived")
        else:
            dataset = Dataset.objects.create(workspace_id=workspace_id, name=name)
        job = Import.objects.create(
            dataset=dataset, importer=request.user, membership_id_at_start=grant.pk,
            membership_generation=grant.generation, manifest=manifest, declaration=declaration,
            expires_at=timezone.now() + timedelta(hours=24),
            request_key=scoped_key, request_digest=request_digest,
        )
        Audit.objects.create(workspace_id=workspace_id, actor=request.user, object_id=job.pk, action="upload_created")
    return upload_created(job, status=201)


def upload_created(job, *, status):
    return JsonResponse({"id": job.pk, "dataset_id": job.dataset_id, "part_bytes": PART_BYTES,
                         "expires_at": job.expires_at, "status": job.status}, status=status)


@api("GET")
def upload_status(request, workspace_id, upload_id):
    grant = member(request, workspace_id)
    job = visible_upload(grant, upload_id, own=True)
    status = "expired" if job.status == "uploading" and job.expires_at <= timezone.now() else job.status
    return JsonResponse({
        "id": job.pk, "dataset_id": job.dataset_id, "status": status, "reason": job.reason,
        "expires_at": job.expires_at, "part_bytes": PART_BYTES,
        "receipts": list(Part.objects.filter(upload=job).order_by("role", "number").values(
            "role", "number", "digest", "length",
        )),
    })


def part_length(job, role, number):
    item = job.manifest.get(role)
    if not item or type(number) is not int or not 1 <= number <= math.ceil(item["size"] / PART_BYTES):
        raise APIError(422, "invalid_part")
    return min(PART_BYTES, item["size"] - (number - 1) * PART_BYTES)


@api("POST")
def authorize_part(request, workspace_id, upload_id):
    grant = member(request, workspace_id, write=True)
    job = visible_upload(grant, upload_id, own=True)
    ensure_uploading(job)
    data = body(request)
    role = required_text(data, "role", 24)
    number = data.get("number")
    length = part_length(job, role, number)
    digest = required_text(data, "sha256", 64)
    if not DIGEST.fullmatch(digest):
        raise APIError(422, "invalid_digest")
    proof = signing.dumps([str(job.pk), str(grant.pk), grant.generation, role, number, digest], salt=PART_SALT)
    seconds = max(0, min(600, int((job.expires_at - timezone.now()).total_seconds())))
    return JsonResponse({"authorization": proof, "length": length, "expires_in": seconds})


@api("PUT")
def accept_part(request, workspace_id, upload_id):
    grant = member(request, workspace_id, write=True)
    job = visible_upload(grant, upload_id, own=True)
    ensure_uploading(job)
    token = request.headers.get("Upload-Authorization", "")
    if len(token) > 2048:
        raise APIError(403, "invalid_part_authorization")
    try:
        job_id, grant_id, generation, role, number, checksum = signing.loads(token, salt=PART_SALT, max_age=600)
    except (signing.BadSignature, ValueError, TypeError) as exc:
        raise APIError(403, "invalid_part_authorization") from exc
    if (job_id, grant_id, generation) != (str(job.pk), str(grant.pk), grant.generation):
        raise APIError(403, "invalid_part_authorization")
    length = part_length(job, role, number)
    if request.content_type != "application/octet-stream":
        raise APIError(415, "binary_required")
    if request.META.get("CONTENT_LENGTH") != str(length):
        raise APIError(422, "invalid_part_length")
    payload = request.body
    if len(payload) != length or sha256(payload).hexdigest() != checksum:
        raise APIError(422, "part_checksum")
    with transaction.atomic():
        grant = locked_workspace(request, workspace_id)
        job = visible_upload(grant, upload_id, own=True, locked=True)
        ensure_uploading(job)
        require_storage(length)
        path = area(job.pk) / "parts"
        temporary = None
        blob = uuid4()
        try:
            path.mkdir(parents=True, mode=0o700, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=path, delete=False) as handle:
                temporary = Path(handle.name)
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            temporary.replace(path / blob.hex)
            temporary = None
        except OSError as exc:
            if exc.errno == errno.ENOSPC or getattr(exc, "winerror", None) == 112:
                raise APIError(507, "storage_capacity") from exc
            raise APIError(503, "storage_unavailable") from exc
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
        previous = Part.objects.filter(upload=job, role=role, number=number).first()
        Part.objects.update_or_create(upload=job, role=role, number=number,
                                      defaults={"digest": checksum, "length": length, "blob": blob})
        if previous:
            earlier = path / previous.blob.hex
            transaction.on_commit(lambda: earlier.unlink(missing_ok=True), robust=True)
    return JsonResponse({"role": role, "number": number, "sha256": checksum, "length": length})


@api("POST")
def complete_upload(request, workspace_id, upload_id):
    member(request, workspace_id, write=True)
    with transaction.atomic():
        grant = locked_workspace(request, workspace_id)
        job = visible_upload(grant, upload_id, own=True, locked=True)
        if job.status not in ("uploading", "cancelled", "expired"):
            return JsonResponse({"id": job.pk, "status": job.status}, status=202)
        ensure_uploading(job)
        receipt_keys = set(Part.objects.filter(upload=job).values_list("role", "number"))
        missing = {
            role: [index for index in range(1, math.ceil(item["size"] / PART_BYTES) + 1)
                   if (role, index) not in receipt_keys]
            for role, item in job.manifest.items()
        }
        if any(missing.values()):
            return JsonResponse({"error": "incomplete_transfer", "missing": missing}, status=409)
        job.status = "queued"
        job.save(update_fields=("status",))
        Audit.objects.create(workspace_id=workspace_id, actor=request.user, object_id=job.pk, action="upload_queued")
    return JsonResponse({"id": job.pk, "status": "queued"}, status=202)


@api("POST")
def cancel_upload(request, workspace_id, upload_id):
    member(request, workspace_id, write=True)
    with transaction.atomic():
        grant = locked_workspace(request, workspace_id)
        job = visible_upload(grant, upload_id, own=True, locked=True)
        if job.status != "cancelled":
            if job.status not in OPEN:
                raise APIError(409, "upload_finished")
            job.status = "cancelled"
            job.save(update_fields=("status",))
            Audit.objects.create(workspace_id=workspace_id, actor=request.user, object_id=job.pk, action="upload_cancelled")
    return JsonResponse({"status": "cancelled"})


@api("POST")
def retry_upload(request, workspace_id, upload_id):
    member(request, workspace_id, write=True)
    with transaction.atomic():
        grant = locked_workspace(request, workspace_id)
        job = visible_upload(grant, upload_id, own=True, locked=True)
        if job.status == "queued":
            return JsonResponse({"id": job.pk, "status": job.status}, status=202)
        if job.status != "inspection_pending" or job.attempt >= 3 or job.lease:
            raise APIError(409, "retry_unavailable")
        job.status = "queued"
        job.reason = ""
        job.save(update_fields=("status", "reason"))
        Audit.objects.create(workspace_id=workspace_id, actor=request.user, object_id=job.pk, action="upload_retried")
    return JsonResponse({"id": job.pk, "status": job.status}, status=202)


@api("GET")
def datasets(request, workspace_id):
    grant = member(request, workspace_id)
    from django.db.models import OuterRef, Subquery

    allowed_ids = set()
    all_allowed = False
    for cap in ("dataset.import", "quality.view", "research.execute", "report.read"):
        ids = accessible_dataset_ids(grant, cap)
        if ids is None:
            all_allowed = True
            break
        allowed_ids |= ids

    if not all_allowed and not allowed_ids:
        return JsonResponse({"items": []})

    latest = Import.objects.filter(dataset_id=OuterRef("pk")).order_by("-created_at", "-id")
    data = Dataset.objects.filter(workspace_id=workspace_id, deleted=False)
    if not all_allowed:
        data = data.filter(pk__in=allowed_ids)
    data = data.annotate(
        latest_status=Subquery(latest.values("status")[:1]),
        updated_at=Subquery(latest.values("created_at")[:1]),
    ).order_by("-created_at", "id")
    return JsonResponse({"items": list(data.values(
        "id", "name", "created_at", "active_snapshot_id", "latest_status", "updated_at", "archived",
    )[:100])})


@api("GET", "DELETE")
def dataset(request, workspace_id, dataset_id):
    grant = member(request, workspace_id, write=request.method == "DELETE")
    if request.method == "GET":
        record = Dataset.objects.filter(pk=dataset_id, workspace_id=workspace_id, deleted=False).first()
        if not record:
            raise APIError(404, "not_found")
        caps = set(capabilities_for(grant, dataset_id=record.pk))
        if not (caps & {"dataset.import", "quality.view", "research.execute", "report.read"}):
            raise APIError(403, "forbidden")
        latest = record.import_set.order_by("-created_at").first()
        declaration = latest.declaration if latest else {}
        permitted_actions = []
        if "dataset.publish" in caps and not record.archived:
            permitted_actions.append("publish")
        if "dataset.delete" in caps:
            permitted_actions.append("delete")
            permitted_actions.append("restore" if record.archived else "archive")
        return JsonResponse({
            "purpose": declaration.get("purpose", ""), "source": declaration.get("source", ""),
            "id": record.pk, "name": record.name, "active_snapshot_id": record.active_snapshot_id,
            "created_at": record.created_at, "archived": record.archived,
            "permitted_actions": permitted_actions,
            "versions": list(record.import_set.order_by("-created_at", "id").values(
                "id", "status", "reason", "created_at",
            )[:100]),
        })
    if body(request).get("confirm") is not True:
        raise APIError(422, "confirmation_required")
    recent_mfa(request)
    with transaction.atomic():
        grant = locked_workspace(request, workspace_id)
        if grant.role != Membership.OWNER:
            raise APIError(403, "forbidden")
        record = Dataset.objects.filter(pk=dataset_id, workspace_id=workspace_id).first()
        if not record:
            raise APIError(404, "not_found")
        record.deleted = True
        record.name = ""
        record.active_snapshot = None
        record.save(update_fields=("deleted", "name", "active_snapshot"))
        record.import_set.exclude(status="deleted").update(status="deletion_pending", cleanup_done=False)
        record.snapshot_set.exclude(status="withdrawn").update(status="withdrawn", reason="dataset_deleted")
        Audit.objects.create(workspace_id=workspace_id, actor=request.user, object_id=record.pk, action="deletion_requested")
    return JsonResponse({"status": "deletion_pending"}, status=202)


@api("POST")
def archive_dataset(request, workspace_id, dataset_id):
    """Reversibly archive a dataset without destroying lineage or disclosure history."""
    member(request, workspace_id, write=True)
    recent_mfa(request)
    if body(request).get("confirm") is not True:
        raise APIError(422, "confirmation_required")
    with transaction.atomic():
        grant = locked_workspace(request, workspace_id)
        if grant.role != Membership.OWNER:
            raise APIError(403, "forbidden")
        record = Dataset.objects.filter(pk=dataset_id, workspace_id=workspace_id, deleted=False).first()
        if not record:
            raise APIError(404, "not_found")
        if not record.archived:
            record.archived = True
            record.save(update_fields=("archived",))
            Audit.objects.create(workspace_id=workspace_id, actor=request.user,
                                 object_id=record.pk, action="dataset_archived")
    return JsonResponse({"id": record.pk, "archived": True})


@api("POST")
def restore_dataset(request, workspace_id, dataset_id):
    """Restore a previously archived (non-deleted) dataset."""
    member(request, workspace_id, write=True)
    recent_mfa(request)
    if body(request).get("confirm") is not True:
        raise APIError(422, "confirmation_required")
    with transaction.atomic():
        grant = locked_workspace(request, workspace_id)
        if grant.role != Membership.OWNER:
            raise APIError(403, "forbidden")
        record = Dataset.objects.filter(pk=dataset_id, workspace_id=workspace_id, deleted=False).first()
        if not record:
            raise APIError(404, "not_found")
        if record.archived:
            record.archived = False
            record.save(update_fields=("archived",))
            Audit.objects.create(workspace_id=workspace_id, actor=request.user,
                                 object_id=record.pk, action="dataset_restored")
    return JsonResponse({"id": record.pk, "archived": False})


@api("GET")
def quality(request, workspace_id, upload_id):
    grant = member(request, workspace_id)
    job = visible_upload(grant, upload_id)
    require_capability(request, workspace_id, "quality.view", dataset_id=job.dataset_id)
    caps = set(capabilities_for(grant, dataset_id=job.dataset_id))
    own = job.importer_id == request.user.pk
    can_baseline = (
        job.status == "candidate" and not job.report.get("review") and
        not own and "quality.baseline" in caps
    )
    # Operator-only quality. Research clients receive no row counts in C1.
    return JsonResponse({
        "id": job.pk, "status": job.status, "reason": job.reason,
        "dataset_id": job.dataset_id, "dataset_name": job.dataset.name, "created_at": job.created_at,
        "attempt": job.attempt, "own": own, "can_approve_baseline": can_baseline,
        "explanation": explain_failure(job.reason, job.status),
        "quality": {key: value for key, value in job.report.items() if key != "artifact_sha256"},
        "inspection": {key: job.inspect_evidence[key] for key in ("scanner", "policy")
                       if key in job.inspect_evidence},
    })


@api("GET")
def quality_summary(request, workspace_id, upload_id):
    """Aggregate-only plain-language quality summary (deterministic fallback, optional AI rewrite)."""
    grant = member(request, workspace_id)
    job = visible_upload(grant, upload_id)
    require_capability(request, workspace_id, "quality.view", dataset_id=job.dataset_id)
    audience = request.GET.get("audience") or {
        Membership.OWNER: "simple",
        Membership.MANAGER: "technical",
        Membership.VIEWER: "researcher",
    }.get(grant.role, "simple")
    language = request.GET.get("language") or "en"
    payload = summarize_quality(
        {
            "files": job.report.get("files", {}),
            "non_accepted_reasons": job.report.get("non_accepted_reasons", {}),
            "chronology_flags_dt004": job.report.get("chronology_flags_dt004", {}),
            "review_holds": job.report.get("review", []),
            "release": {"status": "review_required" if job.report.get("review") else job.status},
        },
        audience=audience,
        language=language,
    )
    return JsonResponse({"id": job.pk, **payload})


@api("POST")
def approve_baseline(request, workspace_id, upload_id):
    """Authorize a clean import for subsequent internal quality comparisons only."""
    member(request, workspace_id)
    recent_mfa(request)
    if body(request).get("confirm") is not True:
        raise APIError(422, "confirmation_required")
    with transaction.atomic():
        Workspace.objects.select_for_update().get(pk=workspace_id)
        grant = member(request, workspace_id)
        job = visible_upload(grant, upload_id, locked=True)
        if grant.role != Membership.VIEWER or job.importer_id == request.user.pk:
            raise APIError(403, "independent_reviewer_required")
        if job.status == "candidate" and job.candidate and job.report.get("review") == []:
            job.status = "baseline"
            job.save(update_fields=("status",))
            Audit.objects.create(workspace_id=workspace_id, actor=request.user,
                                 object_id=job.pk, action="quality_baseline_approved")
        elif job.status != "baseline":
            raise APIError(409, "baseline_unavailable")
    return JsonResponse({"status": "baseline", "id": job.pk})
