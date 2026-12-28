"""C2 publication, terminology, research execution, disclosure, runs, and report endpoints."""
from datetime import timedelta
from hashlib import sha256
import json
import math
import re
from time import monotonic
from uuid import UUID

from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse, JsonResponse
from django.utils import timezone

from aegis.ai_summary import answer_workspace_question
from aegis.contracts import IntakeError
from aegis.disclosure import commit_release, encode_cohort, suppressed_payload
from aegis.publish import resolve_terminology
from aegis.reports import build_report_document, render_report_csv
from aegis.research import (
    DefinitionError, assess_evidence, evaluate_primary_sql, evaluate_reference_python,
    validate_definition,
)
from aegis.terminology import package_digest, search_concepts, validate_package

from .access import (
    accessible_dataset_ids, capabilities_for, limit, member, recent_mfa, require_capability,
)
from .http import APIError, api, body, required_text
from .models import (
    Audit, Dataset, DownloadTicket, Import, Question, QuestionRevision,
    ReleaseDecision, Report, ResearchExecution, Snapshot, SnapshotEvent,
    TerminologyPackage, Workspace,
)

IDEM_PATTERN = re.compile(r"[A-Za-z0-9_.-]{8,128}")


def _terminology_for_snapshot(snapshot):
    pkg = TerminologyPackage.objects.filter(
        workspace_id=snapshot.workspace_id, digest=snapshot.dictionary_digest,
        status="approved", revoked_at__isnull=True,
    ).first()
    try:
        if pkg:
            rules, _, _ = resolve_terminology(snapshot.workspace, pkg.pk)
            return rules
        rules, digest, _ = resolve_terminology(snapshot.workspace, None)
    except IntakeError as exc:
        raise APIError(422 if exc.reason == "terminology_approval_required" else 503, exc.reason) from exc
    if digest != snapshot.dictionary_digest:
        raise APIError(409, "terminology_mismatch")
    return rules


def _active_snapshot(workspace_id, snapshot_id):
    snap = Snapshot.objects.select_related("dataset", "workspace").filter(
        pk=snapshot_id, workspace_id=workspace_id, dataset__deleted=False,
    ).first()
    if not snap:
        raise APIError(404, "not_found")
    return snap


def _allowed_dataset_filter(grant, *caps: str):
    allowed: set = set()
    for cap in caps:
        ids = accessible_dataset_ids(grant, cap)
        if ids is None:
            return None
        allowed |= ids
    return allowed


def _check_execution_membership(ex, grant):
    if ex.actor_id == grant.user_id and (
        ex.membership_id != grant.pk or ex.membership_generation != grant.generation
    ):
        raise APIError(403, "forbidden")


def _execution_sync(execution, snap, defn, term_rules):
    """Run dual evaluation and evidence checks for an execution."""
    blocked, _ = assess_evidence(snap, defn, term_rules)
    if blocked:
        execution.status = "evidence_unavailable"
        execution.reason = blocked
        execution.completed_at = timezone.now()
        execution.save(update_fields=("status", "reason", "completed_at"))
        return execution

    started = monotonic()
    primary_set = evaluate_primary_sql(snap, defn, term_rules)
    elapsed_ms = max(1, int((monotonic() - started) * 1000))
    ref_set = evaluate_reference_python(snap, defn, term_rules)
    if primary_set != ref_set:
        execution.status = "failed"
        execution.reason = "verification_failed"
        execution.verification_status = "disagreement"
        execution.elapsed_ms = elapsed_ms
        execution.completed_at = timezone.now()
        execution.save(update_fields=(
            "status", "reason", "verification_status", "elapsed_ms", "completed_at",
        ))
        return execution

    execution.status = "completed"
    execution.elapsed_ms = elapsed_ms
    execution.private_count = len(primary_set)
    execution.cohort_blob = encode_cohort(primary_set)
    execution.verification_status = "ordinary_dual_checked"
    execution.result_payload = {
        "status": "completed",
        "snapshot_id": str(snap.pk),
        "revision_id": str(execution.revision_id),
        "profile": execution.profile,
        "verification_status": "ordinary_dual_checked",
    }
    execution.completed_at = timezone.now()
    execution.save(update_fields=(
        "status", "elapsed_ms", "private_count", "cohort_blob",
        "verification_status", "result_payload", "completed_at",
    ))
    return execution


def _interactive_admitted(workspace_id, snapshot):
    """DEC-R29: allow inline execution only with >=30 samples in 24h and p95 <= 750ms."""
    cutoff = timezone.now() - timedelta(hours=24)
    timings = sorted(
        ResearchExecution.objects.filter(
            workspace_id=workspace_id, snapshot=snapshot, status="completed",
            elapsed_ms__isnull=False, completed_at__gte=cutoff,
        ).order_by("-completed_at").values_list("elapsed_ms", flat=True)[:100]
    )
    if len(timings) < 30:
        return False
    p95 = timings[math.ceil(0.95 * len(timings)) - 1]
    if p95 > 750:
        return False
    active = ResearchExecution.objects.filter(workspace_id=workspace_id, status="running").count()
    return active < 2


@api("GET", "POST")
def terminology_list(request, workspace_id):
    grant = member(request, workspace_id)
    if request.method == "GET":
        caps = set(capabilities_for(grant))
        if not (caps & {"dataset.publish", "quality.view", "research.execute", "research.save", "terminology.approve"}):
            raise APIError(403, "forbidden")
        rows = list(TerminologyPackage.objects.filter(workspace_id=workspace_id).order_by("-created_at").values(
            "id", "name", "version", "digest", "status", "created_at", "approved_at", "expires_at", "revoked_at",
        )[:50])
        return JsonResponse({"items": rows})
    if "dataset.publish" not in capabilities_for(grant):
        raise APIError(403, "forbidden")
    data = body(request)
    name = required_text(data, "name", 80)
    try:
        rules = validate_package(data.get("rules"))
    except ValueError as exc:
        raise APIError(422, str(exc)) from exc
    expires_hours = data.get("expires_hours")
    expires_at = None
    if expires_hours is not None:
        if type(expires_hours) is not int or not 1 <= expires_hours <= 8760:
            raise APIError(422, "invalid_expiry")
        expires_at = timezone.now() + timedelta(hours=expires_hours)
    digest_val = package_digest(rules)
    if TerminologyPackage.objects.filter(workspace_id=workspace_id, digest=digest_val).exists():
        raise APIError(409, "terminology_exists")
    pkg = TerminologyPackage.objects.create(
        workspace_id=workspace_id, name=name, version=rules["version"],
        digest=digest_val, rules=rules, proposed_by=request.user, expires_at=expires_at,
    )
    Audit.objects.create(workspace_id=workspace_id, actor=request.user,
                         object_id=pkg.pk, action="terminology_proposed")
    return JsonResponse({"id": pkg.pk, "digest": pkg.digest, "status": pkg.status}, status=201)


@api("POST")
def approve_terminology(request, workspace_id, package_id):
    require_capability(request, workspace_id, "terminology.approve")
    recent_mfa(request)
    if body(request).get("confirm") is not True:
        raise APIError(422, "confirmation_required")
    with transaction.atomic():
        Workspace.objects.select_for_update().get(pk=workspace_id)
        pkg = TerminologyPackage.objects.select_for_update().filter(
            pk=package_id, workspace_id=workspace_id,
        ).first()
        if not pkg:
            raise APIError(404, "not_found")
        if pkg.proposed_by_id == request.user.pk:
            raise APIError(403, "independent_reviewer_required")
        if pkg.status != "proposed" or pkg.revoked_at is not None:
            raise APIError(409, "terminology_closed")
        if pkg.expires_at is not None and pkg.expires_at <= timezone.now():
            raise APIError(410, "terminology_expired")
        pkg.status = "approved"
        pkg.approved_by = request.user
        pkg.approved_at = timezone.now()
        pkg.save(update_fields=("status", "approved_by", "approved_at"))
        Audit.objects.create(workspace_id=workspace_id, actor=request.user,
                             object_id=pkg.pk, action="terminology_approved")
    return JsonResponse({"id": pkg.pk, "status": pkg.status, "digest": pkg.digest})


@api("POST")
def revoke_terminology(request, workspace_id, package_id):
    require_capability(request, workspace_id, "terminology.approve")
    recent_mfa(request)
    with transaction.atomic():
        Workspace.objects.select_for_update().get(pk=workspace_id)
        pkg = TerminologyPackage.objects.select_for_update().filter(
            pk=package_id, workspace_id=workspace_id,
        ).first()
        if not pkg:
            raise APIError(404, "not_found")
        if pkg.status != "revoked":
            pkg.status = "revoked"
            pkg.revoked_at = timezone.now()
            pkg.save(update_fields=("status", "revoked_at"))
            Audit.objects.create(workspace_id=workspace_id, actor=request.user,
                                 object_id=pkg.pk, action="terminology_revoked")
    return JsonResponse({"id": pkg.pk, "status": pkg.status})


@api("POST")
def publish_run(request, workspace_id, upload_id):
    grant = require_capability(request, workspace_id, "dataset.publish")
    data = body(request)
    profile = data.get("profile") or "ordinary"
    if profile == "challenge":
        raise APIError(422, "certification_unavailable")
    if profile != "ordinary":
        raise APIError(422, "unsupported_profile")

    expected_prev = data.get("expected_previous")
    if expected_prev is not None:
        try:
            expected_prev = UUID(expected_prev)
        except (ValueError, TypeError, AttributeError) as exc:
            raise APIError(422, "invalid_snapshot") from exc

    pkg_id = data.get("terminology_id")
    if pkg_id is not None:
        try:
            pkg_id = UUID(pkg_id)
        except (ValueError, TypeError, AttributeError) as exc:
            raise APIError(422, "invalid_terminology") from exc

    with transaction.atomic():
        workspace = Workspace.objects.select_for_update().get(pk=workspace_id)
        job = Import.objects.select_for_update(of=("self",)).select_related("dataset").filter(
            pk=upload_id, dataset__workspace_id=workspace_id, dataset__deleted=False,
        ).first()
        if not job:
            raise APIError(404, "not_found")
        if job.status not in ("candidate", "baseline") or not job.candidate:
            raise APIError(409, "candidate_unavailable")
        dataset = Dataset.objects.select_for_update().get(pk=job.dataset_id)
        if dataset.archived:
            raise APIError(409, "dataset_archived")
        if "expected_previous" in data and dataset.active_snapshot_id != expected_prev:
            raise APIError(409, "stale_pointer")
        try:
            _, term_digest, _ = resolve_terminology(workspace, pkg_id)
        except IntakeError as exc:
            raise APIError(422, exc.reason) from exc

        snap = Snapshot.objects.create(
            workspace=workspace, dataset=dataset, source_import=job,
            expected_previous_id=dataset.active_snapshot_id if expected_prev is None else expected_prev,
            profile=profile, status="staging",
            artifact_sha256=job.report.get("artifact_sha256", ""),
            ruleset=job.report.get("ruleset", ""),
            bindings_digest=job.report.get("bindings", ""),
            dictionary_digest=term_digest,
            requested_by=request.user, membership_id=grant.pk,
            membership_generation=grant.generation,
        )
        Audit.objects.create(workspace=workspace, actor=request.user,
                             object_id=snap.pk, action="snapshot_queued")
    return JsonResponse({"id": snap.pk, "dataset_id": dataset.pk, "status": snap.status}, status=202)


@api("GET")
def snapshots(request, workspace_id):
    grant = member(request, workspace_id)
    allowed_ids = _allowed_dataset_filter(
        grant, "dataset.publish", "research.execute", "research.save", "report.read",
    )
    if allowed_ids is not None and not allowed_ids:
        return JsonResponse({"items": []})
    qs = Snapshot.objects.filter(workspace_id=workspace_id, dataset__deleted=False)
    if allowed_ids is not None:
        qs = qs.filter(dataset_id__in=allowed_ids)
    rows = list(qs.order_by("-created_at").values(
        "id", "dataset_id", "source_import_id", "profile", "status", "reason", "capabilities",
        "dictionary_digest", "published_at", "created_at",
    )[:100])
    return JsonResponse({"items": rows})


@api("GET")
def snapshot_detail(request, workspace_id, snapshot_id):
    grant = member(request, workspace_id)
    snap = _active_snapshot(workspace_id, snapshot_id)
    caps = set(capabilities_for(grant, dataset_id=snap.dataset_id))
    if not (caps & {"dataset.publish", "research.execute", "research.save", "report.read"}):
        raise APIError(403, "forbidden")
    return JsonResponse({
        "id": snap.pk, "dataset_id": snap.dataset_id, "source_import_id": snap.source_import_id,
        "profile": snap.profile, "status": snap.status, "reason": snap.reason,
        "ruleset": snap.ruleset, "dictionary_digest": snap.dictionary_digest,
        "capabilities": snap.capabilities, "published_at": snap.published_at,
    })


@api("POST")
def withdraw_snapshot(request, workspace_id, snapshot_id):
    require_capability(request, workspace_id, "dataset.publish")
    recent_mfa(request)
    if body(request).get("confirm") is not True:
        raise APIError(422, "confirmation_required")
    with transaction.atomic():
        Workspace.objects.select_for_update().get(pk=workspace_id)
        snap = Snapshot.objects.select_for_update().filter(
            pk=snapshot_id, workspace_id=workspace_id,
        ).first()
        if not snap:
            raise APIError(404, "not_found")
        if snap.status == "published":
            snap.status = "withdrawn"
            snap.reason = "withdrawn_by_operator"
            snap.save(update_fields=("status", "reason"))
            Dataset.objects.filter(pk=snap.dataset_id, active_snapshot=snap).update(active_snapshot=None)
            Audit.objects.create(workspace_id=workspace_id, actor=request.user,
                                 object_id=snap.pk, action="snapshot_withdrawn")
    return JsonResponse({"id": snap.pk, "status": snap.status})


@api("GET")
def concepts(request, workspace_id, snapshot_id):
    grant = member(request, workspace_id)
    snap = _active_snapshot(workspace_id, snapshot_id)
    caps = set(capabilities_for(grant, dataset_id=snap.dataset_id))
    if not (caps & {"research.execute", "research.save"}):
        raise APIError(403, "forbidden")
    if snap.status != "published":
        raise APIError(409, "snapshot_unpublished")
    domain = request.GET.get("domain", "")
    query = request.GET.get("q", "")
    if len(query) > 80:
        raise APIError(422, "query_too_long")
    rules = _terminology_for_snapshot(snap)
    return JsonResponse({"items": search_concepts(rules, domain, query)})


@api("POST")
def validate_question(request, workspace_id):
    grant = member(request, workspace_id)
    if not (set(capabilities_for(grant)) & {"research.save", "research.execute"}):
        raise APIError(403, "forbidden")
    data = body(request)
    try:
        defn, semantic_hash, summary = validate_definition(data.get("definition", data))
    except DefinitionError as exc:
        raise APIError(422, exc.reason) from exc
    return JsonResponse({
        "definition": defn,
        "semantic_hash": semantic_hash,
        "summary": summary,
        "preview": {
            "population": defn["population"],
            "has_diagnosis": "diagnosis" in defn,
            "has_exposure": "exposure" in defn,
            "has_age": "age" in defn,
            "has_observation": "observation" in defn,
        },
    })


@api("GET", "POST")
def questions(request, workspace_id):
    require_capability(request, workspace_id, "research.save")
    if request.method == "GET":
        rows = list(Question.objects.filter(workspace_id=workspace_id).order_by("-created_at").values(
            "id", "name", "created_at",
        )[:100])
        return JsonResponse({"items": rows})
    data = body(request)
    name = required_text(data, "name", 120)
    try:
        defn, semantic_hash, summary = validate_definition(data.get("definition", {}))
    except DefinitionError as exc:
        raise APIError(422, exc.reason) from exc
    with transaction.atomic():
        question = Question.objects.create(workspace_id=workspace_id, name=name, created_by=request.user)
        rev = QuestionRevision.objects.create(
            workspace_id=workspace_id, question=question, revision_number=1,
            semantic_hash=semantic_hash, definition=defn, summary=summary, created_by=request.user,
        )
        Audit.objects.create(workspace_id=workspace_id, actor=request.user,
                             object_id=rev.pk, action="question_saved")
    return JsonResponse({
        "id": question.pk, "revision_id": rev.pk, "revision_number": 1,
        "semantic_hash": semantic_hash, "summary": summary, "definition": defn,
    }, status=201)


@api("GET", "POST")
def question_versions(request, workspace_id, question_id):
    require_capability(request, workspace_id, "research.save")
    question = Question.objects.filter(pk=question_id, workspace_id=workspace_id).first()
    if not question:
        raise APIError(404, "not_found")
    if request.method == "GET":
        revs = list(QuestionRevision.objects.filter(
            question=question, workspace_id=workspace_id,
        ).order_by("-revision_number").values(
            "id", "revision_number", "semantic_hash", "definition", "summary", "created_at",
        )[:50])
        return JsonResponse({"id": question.pk, "name": question.name, "revisions": revs})
    data = body(request)
    try:
        defn, semantic_hash, summary = validate_definition(data.get("definition", {}))
    except DefinitionError as exc:
        raise APIError(422, exc.reason) from exc
    with transaction.atomic():
        last = QuestionRevision.objects.select_for_update().filter(
            question=question,
        ).order_by("-revision_number").first()
        rev = QuestionRevision.objects.create(
            workspace_id=workspace_id, question=question, parent=last,
            revision_number=(last.revision_number + 1) if last else 1,
            semantic_hash=semantic_hash, definition=defn, summary=summary, created_by=request.user,
        )
    return JsonResponse({
        "id": question.pk, "revision_id": rev.pk, "revision_number": rev.revision_number,
        "semantic_hash": semantic_hash, "summary": summary, "definition": defn,
    }, status=201)


def _start_execution(request, workspace_id, snap, rev, profile, request_key):
    grant = require_capability(request, workspace_id, "research.execute", dataset_id=snap.dataset_id)
    if profile == "challenge":
        raise APIError(422, "certification_unavailable")
    if profile != "ordinary":
        raise APIError(422, "unsupported_profile")
    if snap.status != "published":
        raise APIError(409, "snapshot_unpublished")

    digest_val = sha256(json.dumps(
        [str(snap.pk), rev.semantic_hash, profile], separators=(",", ":"),
    ).encode()).hexdigest()

    with transaction.atomic():
        Workspace.objects.select_for_update().get(pk=workspace_id)
        if request_key is not None:
            scoped = sha256(f"{workspace_id}:{grant.pk}:exec:{request_key}".encode()).hexdigest()
            existing = ResearchExecution.objects.filter(request_key=scoped).first()
            if existing:
                if existing.request_digest != digest_val:
                    raise APIError(409, "idempotency_conflict")
                return existing, True
        else:
            scoped = None

        open_count = ResearchExecution.objects.filter(
            workspace_id=workspace_id, actor=request.user, status__in=("queued", "running"),
        ).count()
        if open_count >= 5:
            raise APIError(429, "execution_capacity")

        execution = ResearchExecution.objects.create(
            workspace_id=workspace_id, snapshot=snap, revision=rev, actor=request.user,
            membership_id=grant.pk, membership_generation=grant.generation,
            profile=profile, status="queued", request_key=scoped, request_digest=digest_val,
        )
        Audit.objects.create(workspace_id=workspace_id, actor=request.user,
                             object_id=execution.pk, action="execution_queued")

        inline = request.headers.get("Prefer") != "respond-async" and _interactive_admitted(workspace_id, snap)
        if inline:
            term_rules = _terminology_for_snapshot(snap)
            execution = _execution_sync(execution, snap, rev.definition, term_rules)
    return execution, False


@api("POST")
def query_count(request, workspace_id):
    grant = member(request, workspace_id)
    data = body(request)
    snap_id = data.get("snapshot_id")
    try:
        snap_uuid = UUID(snap_id)
    except (ValueError, TypeError, AttributeError) as exc:
        raise APIError(422, "invalid_snapshot") from exc
    snap = _active_snapshot(workspace_id, snap_uuid)
    if "research.execute" not in capabilities_for(grant, dataset_id=snap.dataset_id):
        raise APIError(403, "forbidden")
    profile = data.get("profile") or "ordinary"
    request_key = request.headers.get("Idempotency-Key")
    if request_key is not None and not IDEM_PATTERN.fullmatch(request_key):
        raise APIError(422, "invalid_idempotency_key")

    rev_id = data.get("revision_id")
    if rev_id is not None:
        try:
            rev_uuid = UUID(rev_id)
        except (ValueError, TypeError, AttributeError) as exc:
            raise APIError(422, "invalid_revision") from exc
        rev = QuestionRevision.objects.filter(pk=rev_uuid, workspace_id=workspace_id).first()
        if not rev:
            raise APIError(404, "not_found")
    else:
        raw_def = data.get("definition", {k: v for k, v in data.items()
                                         if k not in ("snapshot_id", "profile")})
        try:
            defn, semantic_hash, summary = validate_definition(raw_def)
        except DefinitionError as exc:
            raise APIError(422, exc.reason) from exc
        rev = QuestionRevision.objects.create(
            workspace_id=workspace_id, question=None, revision_number=1,
            semantic_hash=semantic_hash, definition=defn, summary=summary, created_by=request.user,
        )

    execution, _ = _start_execution(request, workspace_id, snap, rev, profile, request_key)
    if execution.status == "completed":
        decision = commit_release(workspace_id, execution, request.user.pk)
        return JsonResponse(decision.payload, status=200)
    if execution.status == "evidence_unavailable":
        raise APIError(422, execution.reason or "evidence_unavailable")
    if execution.status == "failed":
        raise APIError(409 if execution.reason == "verification_failed" else 503,
                       execution.reason or "execution_failed")
    return JsonResponse({"id": execution.pk, "status": execution.status}, status=202)


@api("POST")
def execute_revision(request, workspace_id, revision_id):
    grant = member(request, workspace_id)
    data = body(request)
    try:
        snap_uuid = UUID(data.get("snapshot_id"))
    except (ValueError, TypeError, AttributeError) as exc:
        raise APIError(422, "invalid_snapshot") from exc
    snap = _active_snapshot(workspace_id, snap_uuid)
    if "research.execute" not in capabilities_for(grant, dataset_id=snap.dataset_id):
        raise APIError(403, "forbidden")
    rev = QuestionRevision.objects.filter(pk=revision_id, workspace_id=workspace_id).first()
    if not rev:
        raise APIError(404, "not_found")
    request_key = request.headers.get("Idempotency-Key")
    if request_key is not None and not IDEM_PATTERN.fullmatch(request_key):
        raise APIError(422, "invalid_idempotency_key")
    execution, _ = _start_execution(request, workspace_id, snap, rev, data.get("profile") or "ordinary", request_key)
    return JsonResponse({"id": execution.pk, "status": execution.status},
                        status=200 if execution.status == "completed" else 202)


@api("GET")
def execution_detail(request, workspace_id, execution_id):
    grant = member(request, workspace_id)
    ex = ResearchExecution.objects.select_related("revision", "snapshot__dataset").filter(
        pk=execution_id, workspace_id=workspace_id, snapshot__dataset__deleted=False,
    ).first()
    if not ex:
        raise APIError(404, "not_found")
    caps = set(capabilities_for(grant, dataset_id=ex.snapshot.dataset_id))
    if not (caps & {"research.execute", "report.read"}):
        raise APIError(403, "forbidden")
    _check_execution_membership(ex, grant)
    return JsonResponse({
        "id": ex.pk, "snapshot_id": ex.snapshot_id, "revision_id": ex.revision_id,
        "definition": ex.revision.definition, "dataset_id": ex.snapshot.dataset_id,
        "dataset_name": ex.snapshot.dataset.name, "question_id": ex.revision.question_id,
        "profile": ex.profile, "status": ex.status, "reason": ex.reason,
        "verification_status": ex.verification_status, "elapsed_ms": ex.elapsed_ms,
        "created_at": ex.created_at, "completed_at": ex.completed_at,
    })


@api("GET")
def execution_result(request, workspace_id, execution_id):
    grant = member(request, workspace_id)
    ex = ResearchExecution.objects.select_related("snapshot", "snapshot__dataset").filter(
        pk=execution_id, workspace_id=workspace_id, snapshot__dataset__deleted=False,
    ).first()
    if not ex:
        raise APIError(404, "not_found")
    caps = set(capabilities_for(grant, dataset_id=ex.snapshot.dataset_id))
    if not (caps & {"research.execute", "report.read"}):
        raise APIError(403, "forbidden")
    _check_execution_membership(ex, grant)
    if ex.status in ("queued", "running"):
        return JsonResponse({"id": ex.pk, "status": ex.status}, status=202)
    if ex.status == "evidence_unavailable":
        raise APIError(422, ex.reason or "evidence_unavailable")
    if ex.status == "failed":
        raise APIError(409 if ex.reason == "verification_failed" else 503, ex.reason or "execution_failed")
    if ex.status == "cancelled":
        raise APIError(409, "execution_cancelled")

    if ex.snapshot.status != "published":
        raise APIError(409, "snapshot_unpublished")
    # Re-verify pinned terminology before serving any release.
    _terminology_for_snapshot(ex.snapshot)
    floor = max(10, grant.workspace.disclosure_floor)
    existing = ReleaseDecision.objects.filter(
        workspace_id=workspace_id, execution=ex,
        history_generation=ex.snapshot.dataset.history_generation, floor=floor,
    ).order_by("-created_at").first()
    if existing:
        return JsonResponse(existing.payload)
    decision = commit_release(workspace_id, ex, request.user.pk)
    return JsonResponse(decision.payload)


@api("POST")
def cancel_execution(request, workspace_id, execution_id):
    grant = member(request, workspace_id)
    with transaction.atomic():
        Workspace.objects.select_for_update().get(pk=workspace_id)
        ex = ResearchExecution.objects.select_for_update(of=("self",)).select_related("snapshot").filter(
            pk=execution_id, workspace_id=workspace_id, actor=request.user,
        ).first()
        if not ex:
            raise APIError(404, "not_found")
        if "research.execute" not in capabilities_for(grant, dataset_id=ex.snapshot.dataset_id):
            raise APIError(403, "forbidden")
        _check_execution_membership(ex, grant)
        if ex.status in ("queued", "running"):
            ex.status = "cancelled"
            ex.reason = "cancelled_by_user"
            ex.lease = ex.lease_until = None
            ex.save(update_fields=("status", "reason", "lease", "lease_until"))
            Audit.objects.create(workspace_id=workspace_id, actor=request.user,
                                 object_id=ex.pk, action="execution_cancelled")
        elif ex.status != "cancelled":
            raise APIError(409, "execution_finished")
    return JsonResponse({"id": ex.pk, "status": ex.status})


@api("GET")
def runs(request, workspace_id):
    grant = member(request, workspace_id)
    kind = request.GET.get("type")
    status_filter = request.GET.get("status")
    items = []
    if kind in (None, "", "import"):
        imp_ids = _allowed_dataset_filter(grant, "dataset.import", "quality.view")
        if imp_ids is None or imp_ids:
            qs = Import.objects.filter(dataset__workspace_id=workspace_id, dataset__deleted=False)
            if imp_ids is not None:
                qs = qs.filter(dataset_id__in=imp_ids)
            if status_filter:
                qs = qs.filter(status=status_filter)
            for row in qs.order_by("-created_at").values(
                "id", "dataset_id", "dataset__name", "status", "reason", "created_at",
            )[:50]:
                items.append({**row, "type": "import", "created_at": row["created_at"].isoformat()})
    if kind in (None, "", "execution"):
        ex_ids = _allowed_dataset_filter(grant, "research.execute", "report.read")
        if ex_ids is None or ex_ids:
            qs = ResearchExecution.objects.filter(
                workspace_id=workspace_id, snapshot__dataset__deleted=False,
            ).filter(~Q(actor_id=grant.user_id) | Q(membership_id=grant.pk, membership_generation=grant.generation))
            if ex_ids is not None:
                qs = qs.filter(snapshot__dataset_id__in=ex_ids)
            if status_filter:
                qs = qs.filter(status=status_filter)
            for row in qs.order_by("-created_at").values(
                "id", "snapshot_id", "snapshot__dataset_id", "snapshot__dataset__name", "revision_id",
                "profile", "status", "reason", "created_at", "completed_at",
            )[:50]:
                items.append({**row, "type": "execution", "created_at": row["created_at"].isoformat()})
    items.sort(key=lambda r: (r["created_at"], str(r["id"])), reverse=True)
    return JsonResponse({"items": items[:50]})


@api("GET", "POST")
def reports(request, workspace_id):
    grant = member(request, workspace_id)
    if request.method == "GET":
        allowed_ids = _allowed_dataset_filter(grant, "report.read", "report.export")
        if allowed_ids is not None and not allowed_ids:
            return JsonResponse({"items": []})
        qs = Report.objects.filter(
            workspace_id=workspace_id, execution__snapshot__dataset__deleted=False,
        )
        if allowed_ids is not None:
            qs = qs.filter(execution__snapshot__dataset_id__in=allowed_ids)
        rows = list(qs.order_by("-created_at").values(
            "id", "execution_id", "created_at", "execution__revision__revision_number",
        )[:50])
        return JsonResponse({"items": rows})
    data = body(request)
    try:
        exec_uuid = UUID(data.get("execution_id"))
    except (ValueError, TypeError, AttributeError) as exc:
        raise APIError(422, "invalid_execution") from exc
    ex = ResearchExecution.objects.select_related("snapshot", "snapshot__dataset", "revision").filter(
        pk=exec_uuid, workspace_id=workspace_id, snapshot__dataset__deleted=False,
    ).first()
    if not ex:
        raise APIError(404, "not_found")
    require_capability(request, workspace_id, "report.export", dataset_id=ex.snapshot.dataset_id)
    _check_execution_membership(ex, grant)
    _terminology_for_snapshot(ex.snapshot)
    decision = commit_release(workspace_id, ex, request.user.pk)
    rep = Report.objects.create(
        workspace_id=workspace_id, execution=ex, release=decision, created_by=request.user,
    )
    Audit.objects.create(workspace_id=workspace_id, actor=request.user,
                         object_id=rep.pk, action="report_created")
    return JsonResponse(build_report_document(rep, release=decision), status=201)


@api("GET")
def report_detail(request, workspace_id, report_id):
    grant = member(request, workspace_id)
    rep = Report.objects.select_related(
        "execution", "execution__snapshot", "execution__snapshot__dataset", "execution__revision", "release",
    ).filter(
        pk=report_id, workspace_id=workspace_id, execution__snapshot__dataset__deleted=False,
    ).first()
    if not rep:
        raise APIError(404, "not_found")
    if "report.read" not in capabilities_for(grant, dataset_id=rep.execution.snapshot.dataset_id):
        raise APIError(403, "forbidden")
    if rep.execution.snapshot.status != "published":
        raise APIError(409, "snapshot_unpublished")
    _terminology_for_snapshot(rep.execution.snapshot)
    floor = max(10, grant.workspace.disclosure_floor)
    release = rep.release
    if release.status == "approved" and (
        release.floor != floor or
        release.history_generation != rep.execution.snapshot.dataset.history_generation
    ):
        release = commit_release(workspace_id, rep.execution, request.user.pk)
        if release.status != "approved":
            return JsonResponse(suppressed_payload())
    return JsonResponse(build_report_document(rep, release=release))


@api("POST")
def create_download_ticket(request, workspace_id, report_id):
    grant = member(request, workspace_id)
    rep = Report.objects.select_related(
        "execution", "execution__snapshot", "execution__snapshot__dataset", "release",
    ).filter(
        pk=report_id, workspace_id=workspace_id, execution__snapshot__dataset__deleted=False,
    ).first()
    if not rep:
        raise APIError(404, "not_found")
    require_capability(request, workspace_id, "report.export", dataset_id=rep.execution.snapshot.dataset_id)
    if rep.execution.snapshot.status != "published":
        raise APIError(409, "snapshot_unpublished")
    _terminology_for_snapshot(rep.execution.snapshot)

    data = body(request)
    fmt = (data.get("format") or "csv").lower()
    if fmt not in ("csv", "json"):
        raise APIError(422, "unsupported_format")

    floor = max(10, grant.workspace.disclosure_floor)
    release = rep.release
    if release.status == "approved" and (
        release.floor != floor or
        release.history_generation != rep.execution.snapshot.dataset.history_generation
    ):
        release = commit_release(workspace_id, rep.execution, request.user.pk)
    if release.status != "approved":
        return JsonResponse(suppressed_payload())

    ticket = DownloadTicket.objects.create(
        workspace_id=workspace_id, report=rep, user=request.user,
        membership_generation=grant.generation,
        file_format=fmt,
        session_digest=sha256((request.session.session_key or "").encode()).hexdigest(),
        expires_at=timezone.now() + timedelta(seconds=60),
    )
    Audit.objects.create(workspace_id=workspace_id, actor=request.user,
                         object_id=ticket.pk, action="download_ticket_issued")
    return JsonResponse({"ticket": str(ticket.pk), "expires_in": 60, "format": fmt}, status=201)


@api("POST")
def redeem_download(request, workspace_id):
    grant = member(request, workspace_id)
    data = body(request)
    try:
        ticket_id = UUID(data.get("ticket"))
    except (ValueError, TypeError, AttributeError) as exc:
        raise APIError(422, "invalid_ticket") from exc

    with transaction.atomic():
        Workspace.objects.select_for_update().get(pk=workspace_id)
        grant = member(request, workspace_id)
        ticket = DownloadTicket.objects.select_for_update(of=("self",)).select_related(
            "report", "report__execution", "report__execution__snapshot",
            "report__execution__snapshot__dataset", "report__execution__revision", "report__release",
        ).filter(pk=ticket_id, workspace_id=workspace_id, user=request.user).first()
        if not ticket:
            raise APIError(404, "not_found")
        rep = ticket.report
        if "report.export" not in capabilities_for(grant, dataset_id=rep.execution.snapshot.dataset_id):
            raise APIError(403, "forbidden")
        req_fmt = (data.get("format") or ticket.file_format).lower()
        if (ticket.session_digest != sha256((request.session.session_key or "").encode()).hexdigest() or
                ticket.redeemed_at is not None or ticket.expires_at <= timezone.now() or
                ticket.membership_generation != grant.generation or
                ticket.file_format != req_fmt):
            raise APIError(410, "ticket_closed")
        if rep.execution.snapshot.dataset.deleted or rep.execution.snapshot.status != "published":
            raise APIError(409, "snapshot_unpublished")
        ticket.redeemed_at = timezone.now()
        ticket.save(update_fields=("redeemed_at",))

    _terminology_for_snapshot(rep.execution.snapshot)
    release = rep.release
    if release.status != "approved":
        return JsonResponse(suppressed_payload())
    floor = max(10, grant.workspace.disclosure_floor)
    if (release.floor != floor or
            release.history_generation != rep.execution.snapshot.dataset.history_generation):
        release = commit_release(workspace_id, rep.execution, request.user.pk)
        if release.status != "approved":
            return JsonResponse(suppressed_payload())
    doc = build_report_document(rep, release=release)
    if req_fmt == "csv":
        resp = HttpResponse(render_report_csv(doc), content_type="text/csv; charset=utf-8")
        resp["Content-Disposition"] = f'attachment; filename="aegis-report-{rep.pk}.csv"'
        return resp
    resp = HttpResponse(json.dumps(doc, indent=2), content_type="application/json")
    resp["Content-Disposition"] = f'attachment; filename="aegis-report-{rep.pk}.json"'
    return resp


def _concept_match_for_chat(snapshot, term_rules, question: str, floor: int) -> dict | None:
    """Safely look up aggregate distinct-patient count for a matching concept (>=floor only)."""
    tokens = [w for w in re.findall(r"[A-Za-z0-9]{3,}", question.lower())
              if w not in {"what", "which", "list", "show", "give", "many", "count", "patients", "patient",
                           "records", "deleted", "rejected", "held", "why", "with", "the", "are", "how", "for"}]
    for token in tokens[:4]:
        for domain, role in (("diagnosis", "conditions.csv"), ("exposure", "medications.csv"), ("observation", "observations.csv")):
            hits = search_concepts(term_rules, domain, token, limit=5)
            if not hits:
                continue
            codes = []
            for h in hits:
                if h.get("code"):
                    codes.append(h["code"])
                elif h.get("ingredient") and domain == "exposure":
                    codes.extend(c for c, m in term_rules.get("medications", {}).items() if h["ingredient"] in m.get("ingredients", []))
            if not codes:
                continue
            n = SnapshotEvent.objects.filter(
                snapshot=snapshot, role=role, code__in=codes,
            ).values("person").distinct().count()
            if n < floor:
                return {"term": hits[0].get("label") or token, "dataset": snapshot.dataset.name, "status": "suppressed"}
            return {"term": hits[0].get("label") or token, "dataset": snapshot.dataset.name,
                    "status": "approved", "distinct_patients": n}
    return None


@api("POST")
def chat_assistant(request, workspace_id):
    """Aggregate-only natural-language & multilingual workspace assistant (no patient rows)."""
    grant = member(request, workspace_id)
    limit("chat", request.user.pk, maximum=30, seconds=60)
    data = body(request)
    question = required_text(data, "message", 500)
    language = (data.get("language") or "auto").strip()[:32] or "auto"
    floor = max(10, grant.workspace.disclosure_floor)

    quality_runs = []
    q_ids = _allowed_dataset_filter(grant, "quality.view", "dataset.import")
    if q_ids is None or q_ids:
        imp_qs = Import.objects.select_related("dataset").filter(
            dataset__workspace_id=workspace_id, dataset__deleted=False,
        )
        if q_ids is not None:
            imp_qs = imp_qs.filter(dataset_id__in=q_ids)
        for imp in imp_qs.order_by("-created_at")[:5]:
            files = (imp.report or {}).get("files", {})
            totals = {
                k: sum(int(v.get(k, 0)) for v in files.values() if isinstance(v, dict))
                for k in ("accepted", "held", "duplicate", "rejected")
            }
            quality_runs.append({
                "dataset": imp.dataset.name,
                "status": imp.status,
                "reason": imp.reason or "",
                "totals": totals,
                "reasons": (imp.report or {}).get("non_accepted_reasons", {}),
                "review_holds": (imp.report or {}).get("review", []),
            })

    recent_reports = []
    r_ids = _allowed_dataset_filter(grant, "report.read", "research.execute")
    if r_ids is None or r_ids:
        rel_qs = ReleaseDecision.objects.select_related("execution__snapshot__dataset").filter(
            workspace_id=workspace_id, execution__snapshot__dataset__deleted=False,
        )
        if r_ids is not None:
            rel_qs = rel_qs.filter(execution__snapshot__dataset_id__in=r_ids)
        for rel in rel_qs.order_by("-created_at")[:5]:
            p = rel.payload or {}
            approved = rel.status == "approved" and isinstance(p.get("count"), int) and p["count"] >= floor
            entry = {"dataset": rel.execution.snapshot.dataset.name, "status": "approved" if approved else "suppressed"}
            if approved:
                entry["count"] = p["count"]
            recent_reports.append(entry)

    matched = None
    exec_ids = _allowed_dataset_filter(grant, "research.execute")
    if exec_ids is None or exec_ids:
        snap_qs = Snapshot.objects.select_related("dataset").filter(
            workspace_id=workspace_id, status="published", dataset__deleted=False,
        )
        if exec_ids is not None:
            snap_qs = snap_qs.filter(dataset_id__in=exec_ids)
        snap = snap_qs.order_by("-published_at").first()
        if snap:
            try:
                term_rules = _terminology_for_snapshot(snap)
                matched = _concept_match_for_chat(snap, term_rules, question, floor)
            except IntakeError:
                matched = None

    context = {
        "privacy_policy": f"Counts below {floor} distinct patients and individual patient records are censored for privacy.",
        "quality_runs": quality_runs,
        "recent_reports": recent_reports,
        "matched_cohort": matched,
    }
    return JsonResponse(answer_workspace_question(question, context, language=language))
