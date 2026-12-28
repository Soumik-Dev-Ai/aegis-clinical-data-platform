"""Stream a sealed C1 candidate into protected snapshot tables and activate atomically."""
from contextlib import closing
from decimal import Decimal
import sqlite3

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from aegis.contracts import IntakeError
from aegis.inspection import digest
from aegis.terminology import load_pinned_terminology


def resolve_terminology(workspace, package_id=None):
    from django.db.models import Q
    from intake.models import TerminologyPackage
    from aegis.terminology import package_digest, validate_package

    now = timezone.now()
    if package_id is not None:
        pkg = TerminologyPackage.objects.filter(
            pk=package_id, workspace=workspace, status="approved", revoked_at__isnull=True,
        ).filter(Q(expires_at__isnull=True) | Q(expires_at__gt=now)).first()
        if not pkg or not pkg.approved_by_id or pkg.approved_by_id == pkg.proposed_by_id:
            raise IntakeError("terminology_unavailable")
        try:
            validated = validate_package(pkg.rules)
        except ValueError as exc:
            raise IntakeError("terminology_tampered") from exc
        if package_digest(validated) != pkg.digest:
            raise IntakeError("terminology_tampered")
        return validated, pkg.digest, True

    eligible = TerminologyPackage.objects.filter(
        workspace=workspace, status="approved", revoked_at__isnull=True,
    ).filter(Q(expires_at__isnull=True) | Q(expires_at__gt=now))
    if settings.AEGIS_TERMINOLOGY or settings.AEGIS_TERMINOLOGY_SHA256:
        _, pinned, _ = load_pinned_terminology(settings.AEGIS_TERMINOLOGY, settings.AEGIS_TERMINOLOGY_SHA256)
        eligible = eligible.filter(digest=pinned)
    latest = eligible.order_by("-approved_at", "-created_at").first()
    if latest and latest.approved_by_id and latest.approved_by_id != latest.proposed_by_id:
        try:
            validated = validate_package(latest.rules)
        except ValueError as exc:
            raise IntakeError("terminology_tampered") from exc
        if package_digest(validated) != latest.digest:
            raise IntakeError("terminology_tampered")
        return validated, latest.digest, True

    raise IntakeError("terminology_approval_required")


def publish_candidate(snapshot, candidate_path, term_rules, term_digest, term_approved):
    """Stream candidate.sqlite3 into PostgreSQL/SQLite snapshot tables and flip active_snapshot."""
    from intake.models import (
        Audit, Dataset, Membership, Snapshot, SnapshotEvent, SnapshotEvidenceGap, SnapshotPatient,
    )

    source_import = snapshot.source_import
    if (source_import.dataset.deleted or
            source_import.status not in ("candidate", "baseline") or
            not source_import.candidate or
            not candidate_path.is_file() or
            digest(candidate_path) != source_import.report.get("artifact_sha256")):
        raise IntakeError("candidate_unavailable")

    if not term_approved or source_import.report.get("terminology_digest") != term_digest:
        raise IntakeError("terminology_mismatch")
    patients_batch: list[SnapshotPatient] = []
    events_batch: list[SnapshotEvent] = []
    gaps_batch: list[SnapshotEvidenceGap] = []

    with closing(sqlite3.connect(candidate_path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        if db.execute("SELECT 1 FROM ledger WHERE outcome='held' LIMIT 1").fetchone():
            raise IntakeError("unresolved_records")

        for person, death_day in db.execute("SELECT person, death_day FROM patient"):
            patients_batch.append(SnapshotPatient(
                snapshot=snapshot, workspace_id=snapshot.workspace_id,
                person=bytes(person), death_day=death_day,
            ))
            if len(patients_batch) >= 5000:
                SnapshotPatient.objects.bulk_create(patients_batch)
                patients_batch.clear()
        if patients_batch:
            SnapshotPatient.objects.bulk_create(patients_batch)

        for role, ordinal, person, start_day, stop_day, code, value, units, age in db.execute(
            "SELECT role, ordinal, person, start_day, stop_day, code, value, units, age FROM event"
        ):
            val_text = "" if value is None else str(value)
            val_num = None
            if role == "observations.csv" and val_text and units:
                try:
                    val_num = Decimal(val_text)
                except Exception:
                    val_num = None
            events_batch.append(SnapshotEvent(
                snapshot=snapshot, workspace_id=snapshot.workspace_id,
                role=role, ordinal=ordinal, person=bytes(person),
                start_day=start_day, stop_day=stop_day, code=code,
                value_text=val_text, value_num=val_num, units=units or "", age=age,
            ))
            if len(events_batch) >= 5000:
                SnapshotEvent.objects.bulk_create(events_batch)
                events_batch.clear()
        if events_batch:
            SnapshotEvent.objects.bulk_create(events_batch)

        for role, ordinal, person, code, reason in db.execute(
            "SELECT role, ordinal, person, code, reason FROM evidence_gap"
        ):
            gaps_batch.append(SnapshotEvidenceGap(
                snapshot=snapshot, workspace_id=snapshot.workspace_id,
                role=role, ordinal=ordinal,
                person=bytes(person) if person is not None else None,
                code=code or "", reason=reason,
            ))
            if len(gaps_batch) >= 5000:
                SnapshotEvidenceGap.objects.bulk_create(gaps_batch)
                gaps_batch.clear()
        if gaps_batch:
            SnapshotEvidenceGap.objects.bulk_create(gaps_batch)

    coverage = source_import.report["source_metrics"]["medications.csv"]["coverage"]
    gap_roles = set(
        SnapshotEvidenceGap.objects.filter(snapshot=snapshot).values_list("role", flat=True).distinct()
    )
    capabilities = {
        "profile": snapshot.profile,
        "dictionary_digest": term_digest,
        "dictionary_version": term_rules.get("version", ""),
        "dictionary_approved": term_approved,
        "certification": False,
        "certification_reason": "a1_certification_unavailable",
        "domains": {
            "diagnosis": "conditions.csv" not in gap_roles,
            "exposure": (
                coverage["unknown_rows"] == 0 and coverage.get("conflicting_rows", 0) == 0
                and "medications.csv" not in gap_roles
            ),
            "observation": "observations.csv" not in gap_roles,
            "age": "patients.csv" not in gap_roles,
        },
    }

    with transaction.atomic():
        dataset = Dataset.objects.select_for_update().get(pk=snapshot.dataset_id)
        current = Snapshot.objects.select_for_update().get(pk=snapshot.pk)
        if current.status != "staging":
            return current
        if dataset.deleted or not Membership.objects.filter(
            pk=current.membership_id, generation=current.membership_generation,
            workspace_id=current.workspace_id, workspace__active=True,
            user_id=current.requested_by_id, user__is_active=True,
            role__in=(Membership.OWNER, Membership.MANAGER),
        ).exists():
            current.status, current.reason = "failed", "grant_revoked"
            current.save(update_fields=("status", "reason"))
            return current
        if dataset.active_snapshot_id != current.expected_previous_id:
            current.status, current.reason = "failed", "stale_pointer"
            current.save(update_fields=("status", "reason"))
            return current

        current.previous_id = dataset.active_snapshot_id
        current.status = "published"
        current.coverage = coverage
        current.capabilities = capabilities
        current.published_by_id = current.requested_by_id
        current.published_at = timezone.now()
        current.save(update_fields=(
            "previous_id", "status", "coverage", "capabilities", "published_by_id", "published_at",
        ))
        dataset.active_snapshot = current
        dataset.save(update_fields=("active_snapshot",))
        Audit.objects.create(
            workspace_id=current.workspace_id, actor_id=current.requested_by_id,
            object_id=current.pk, action="snapshot_published",
        )
        return current
