"""One-command folder research CLI using the same intake, publication, and disclosure services."""
import argparse
from datetime import timedelta
from hashlib import sha256
import json
import os
from pathlib import Path
from uuid import uuid4

from django.core.exceptions import ImproperlyConfigured

CHALLENGE_TEMPLATE = {
    "population": "distinct_patients",
    "diagnosis": {"system": "SNOMED_CT", "code": "44054006", "timing": "any"},
    "exposure": {"ingredient": "metformin", "occurrence": "first_recorded"},
    "age": {"at": "exposure", "min_years": 18},
    "observation": {
        "system": "LOINC", "code": "4548-4", "unit": "%",
        "operator": ">", "value": "5.7",
        "relative_to": "exposure", "min_days": 1, "max_days": None, "min_events": 1,
    },
}


def _preflight(use_configured_inspector: bool) -> None:
    from django.conf import settings
    from intake.management.commands.intake_check import (
        database_ready, image_ready, signatures_ready, storage_ready,
    )

    if not database_ready("worker"):
        raise RuntimeError("database_or_migrations_unavailable")
    if not storage_ready(Path(settings.AEGIS_STORAGE)):
        raise RuntimeError("storage_unavailable")
    if use_configured_inspector:
        if not image_ready(settings.AEGIS_INSPECTION_IMAGE):
            raise RuntimeError("inspection_image_unavailable")
        if not signatures_ready(Path(settings.AEGIS_SIGNATURES)):
            raise RuntimeError("signatures_unavailable")


def run_folder(
    data_dir: Path,
    *,
    question_def: dict | None = None,
    profile: str = "ordinary",
    source_profile: str = "coherent_csv",
    inspector=None,
) -> tuple[int, dict]:
    """Execute intake -> candidate -> snapshot -> evaluation -> disclosure for a folder or ZIP."""
    from django.conf import settings
    from django.contrib.auth import get_user_model
    from django.db import connection
    from django.utils import timezone

    from aegis.contracts import PART_BYTES, IntakeError
    from aegis.disclosure import commit_release
    from aegis.intake_client import select_input
    from aegis.publish import resolve_terminology
    from aegis.research import DefinitionError, validate_definition
    from intake.models import (
        Dataset, Import, Membership, Part, QuestionRevision, ResearchExecution, ResearchGrant,
        Snapshot, Workspace,
    )
    from intake.study import _execution_sync
    from intake.transfers import area
    from intake.worker import configured_inspector, run_one

    if not settings.LOCAL or connection.vendor == "postgresql":
        return 2, {"status": "unavailable", "reason": "hosted_cli_unavailable"}
    if profile == "challenge":
        return 2, {"status": "unavailable", "reason": "certification_unavailable"}
    if profile != "ordinary":
        return 1, {"status": "error", "reason": "unsupported_profile"}

    try:
        defn, semantic_hash, summary = validate_definition(question_def or CHALLENGE_TEMPLATE)
    except DefinitionError as exc:
        return 1, {"status": "invalid", "reason": exc.reason, "field": exc.field}

    try:
        _preflight(inspector is None)
    except Exception as exc:
        return 1, {"status": "unavailable", "reason": str(exc)}

    try:
        files, manifest = select_input(data_dir)
    except (IntakeError, OSError) as exc:
        reason = exc.reason if isinstance(exc, IntakeError) else "invalid_input"
        return 1, {"status": "invalid", "reason": reason}

    manifest_hash = sha256(json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    User = get_user_model()
    actor, _ = User.objects.get_or_create(username="aegis-cli@localhost", defaults={"email": "aegis-cli@localhost"})
    workspace = Workspace.objects.filter(name="CLI Workspace", personal=True, active=True).first()
    if not workspace:
        workspace = Workspace.objects.create(name="CLI Workspace", personal=True)
    grant, _ = Membership.objects.get_or_create(
        workspace=workspace, user=actor, defaults={"role": Membership.OWNER},
    )
    ResearchGrant.objects.get_or_create(
        workspace=workspace, membership=grant, user=actor, dataset=None,
        defaults={"can_quality": True, "can_research": True, "can_export": True, "granted_by": actor},
    )

    try:
        term_rules, term_digest, _ = resolve_terminology(workspace, None)
    except IntakeError as exc:
        return 1, {"status": "unavailable", "reason": exc.reason}

    # Reuse already-published snapshot when identical manifest, profile, and dictionary match.
    existing = Snapshot.objects.filter(
        workspace=workspace, status="published", profile=profile,
        dictionary_digest=term_digest, source_import__request_digest=manifest_hash,
        source_import__declaration__profile=source_profile,
        dataset__deleted=False,
    ).order_by("-published_at").first()

    if existing:
        snap = existing
    else:
        dataset = Dataset.objects.create(workspace=workspace, name="CLI Dataset")
        job = Import.objects.create(
            dataset=dataset, importer=actor, membership_id_at_start=grant.pk,
            membership_generation=grant.generation, manifest=manifest,
            declaration={"synthetic": True, "source": "cli", "purpose": "cli", "profile": source_profile},
            status="uploading", expires_at=timezone.now() + timedelta(hours=24),
            request_digest=manifest_hash,
        )
        parts_dir = area(job.pk) / "parts"
        parts_dir.mkdir(parents=True, mode=0o700, exist_ok=True)
        for role, path in files.items():
            with path.open("rb") as stream:
                number = 0
                while block := stream.read(PART_BYTES):
                    number += 1
                    blob = uuid4()
                    (parts_dir / blob.hex).write_bytes(block)
                    Part.objects.create(
                        upload=job, role=role, number=number,
                        digest=sha256(block).hexdigest(), length=len(block), blob=blob,
                    )
        job.status = "queued"
        job.save(update_fields=("status",))

        active_inspector = inspector or configured_inspector
        while run_one(active_inspector):
            pass
        job.refresh_from_db()
        if job.status not in ("candidate", "baseline"):
            return 2, {"status": job.status, "reason": job.reason, "import_id": str(job.pk)}

        snap = Snapshot.objects.create(
            workspace=workspace, dataset=dataset, source_import=job,
            expected_previous_id=dataset.active_snapshot_id,
            profile=profile, status="staging",
            artifact_sha256=job.report.get("artifact_sha256", ""),
            ruleset=job.report.get("ruleset", ""),
            bindings_digest=job.report.get("bindings", ""),
            dictionary_digest=term_digest,
            requested_by=actor, membership_id=grant.pk, membership_generation=grant.generation,
        )
        while run_one(active_inspector):
            pass
        snap.refresh_from_db()
        if snap.status != "published":
            return 2, {"status": snap.status, "reason": snap.reason, "snapshot_id": str(snap.pk)}

    rev = QuestionRevision.objects.create(
        workspace=workspace, question=None, revision_number=1,
        semantic_hash=semantic_hash, definition=defn, summary=summary, created_by=actor,
    )
    ex = ResearchExecution.objects.create(
        workspace=workspace, snapshot=snap, revision=rev, actor=actor,
        membership_id=grant.pk, membership_generation=grant.generation,
        profile=profile, status="running",
    )
    ex = _execution_sync(ex, snap, defn, term_rules)
    if ex.status == "evidence_unavailable":
        return 2, {"status": "evidence_unavailable", "reason": ex.reason, "snapshot_id": str(snap.pk)}
    if ex.status != "completed":
        return 2, {"status": ex.status, "reason": ex.reason, "execution_id": str(ex.pk)}

    decision = commit_release(workspace.pk, ex, actor.pk)
    out = dict(decision.payload)
    out["summary"] = summary
    out["ruleset"] = snap.ruleset
    out["dictionary_digest"] = snap.dictionary_digest
    out["bindings"] = settings.AEGIS_BINDINGS_SHA256 or "builtin-v1"
    return 0, out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python -m aegis", description="Aegis clinical research CLI")
    sub = parser.add_subparsers(dest="command", required=True)
    run_cmd = sub.add_parser("run", help="Process a selected four-file directory or ZIP")
    run_cmd.add_argument("--data-dir", type=Path, required=True)
    run_cmd.add_argument("--question", type=Path, help="Optional JSON file with typed question definition")
    run_cmd.add_argument("--profile", default="ordinary", choices=["ordinary", "challenge"])
    run_cmd.add_argument("--source-profile", default="coherent_csv", choices=["coherent_csv", "explicit_systems"])
    args = run_cmd.parse_args(argv)

    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "aegis.settings")
    try:
        import django
        django.setup()
    except ImproperlyConfigured as exc:
        print(json.dumps({"status": "error", "reason": str(exc)}))
        return 1

    question_def = None
    if args.question:
        try:
            question_def = json.loads(args.question.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            print(json.dumps({"status": "invalid", "reason": f"invalid_question_file: {exc}"}))
            return 1

    code, payload = run_folder(
        args.data_dir, question_def=question_def,
        profile=args.profile, source_profile=args.source_profile,
    )
    print(json.dumps(payload, indent=2))
    return code
