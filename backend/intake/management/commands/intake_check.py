"""Readiness checks for the C1 operator. Emits only fixed diagnostic categories."""
from datetime import datetime, timezone
from pathlib import Path
import shutil
import subprocess
import tempfile

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, connection
from django.db.migrations.executor import MigrationExecutor

from aegis.contracts import IntakeError, MIB
from aegis.quality import load_bindings
from aegis.inspection import supported_scanner


def database_ready(role):
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
        if connection.vendor == "postgresql":
            cursor.execute(
                """SELECT NOT rolsuper AND NOT rolbypassrls AND pg_has_role(current_user, %s, 'member')
                          AND NOT pg_has_role(current_user, %s, 'member')
                   FROM pg_roles WHERE rolname = current_user""",
                ["aegis_" + role, "aegis_worker" if role == "web" else "aegis_web"],
            )
            if cursor.fetchone() != (True,):
                return False
            for table in (
                "intake_dataset", "intake_import", "intake_part", "intake_audit",
                "intake_terminologypackage", "intake_snapshot", "intake_snapshotpatient",
                "intake_snapshotevent", "intake_snapshotevidencegap", "intake_question",
                "intake_questionrevision", "intake_researchexecution", "intake_releasedecision",
                "intake_report", "intake_downloadticket", "intake_researchgrant",
            ):
                cursor.execute("SELECT row_security_active(%s::regclass)", [table])
                if cursor.fetchone() != (True,):
                    return False
        executor = MigrationExecutor(connection)
        return not executor.migration_plan(executor.loader.graph.leaf_nodes())


def storage_ready(root):
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.TemporaryFile(dir=root) as handle:
        handle.write(b"ready")
        handle.flush()
    return shutil.disk_usage(root).free >= 4096 * MIB


def signatures_ready(root):
    checked = (root / "update.ok").stat().st_mtime
    return (0 <= datetime.now(timezone.utc).timestamp() - checked <= 86400
            and all(any((root / f"{stem}.{extension}").is_file() for extension in ("cvd", "cld"))
                    for stem in ("main", "daily", "bytecode")))


def image_ready(image):
    if not image or image.startswith("-"):
        return False
    result = subprocess.run(
        ["docker", "run", "--rm", "--pull=never", "--network=none", "--read-only",
         "--cap-drop=ALL", "--user=65532:65532", "--security-opt=no-new-privileges",
         "--entrypoint", "clamscan", image, "--version"],
        capture_output=True, text=True, timeout=20, check=False,
    )
    return result.returncode == 0 and supported_scanner(result.stdout.strip())


class Command(BaseCommand):
    help = "Check the local configuration or restricted service role without processing any input."

    def add_arguments(self, parser):
        parser.add_argument("--role", choices=["web", "worker"], required=True)

    def handle(self, *args, **options):
        role = options["role"]
        checks = {
            "database_and_migrations": lambda: database_ready(role),
            "private_storage_and_free_space": lambda: storage_ready(Path(settings.AEGIS_STORAGE)),
        }
        if role == "worker":
            checks.update({
                "inspection_image": lambda: image_ready(settings.AEGIS_INSPECTION_IMAGE),
                "signature_files_and_update": lambda: signatures_ready(settings.AEGIS_SIGNATURES),
                "pinned_bindings": lambda: load_bindings(
                    settings.AEGIS_BINDINGS, settings.AEGIS_BINDINGS_SHA256,
                ) is not None,
            })
        elif not settings.LOCAL and not getattr(settings, "SIMPLE_AUTH", False) and settings.EMAIL_HOST:
            checks["mail_configuration"] = lambda: bool(settings.EMAIL_HOST and settings.DEFAULT_FROM_EMAIL)
        failed = False
        for name, probe in checks.items():
            try:
                ready = probe()
            except (OSError, DatabaseError, IntakeError, subprocess.SubprocessError):
                ready = False
            failed |= not ready
            self.stdout.write(f"{name} {'ok' if ready else 'unavailable'}")
        if failed:
            raise CommandError("Intake readiness check failed.")
