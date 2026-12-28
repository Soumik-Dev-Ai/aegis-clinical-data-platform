"""Isolated local C1 regression checks. Run with the backend virtual environment."""
import os
from pathlib import Path
from secrets import token_urlsafe
from subprocess import run
import sys
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parent
env = {k: v for k, v in os.environ.items() if not k.startswith(("AEGIS_", "DJANGO_"))}
with TemporaryDirectory() as scratch:
    env.update(AEGIS_LOCAL="1", AEGIS_VOLUME_TEST="1", AEGIS_STORAGE=scratch,
               AEGIS_SECRET_KEY=token_urlsafe(48), AEGIS_LINKAGE_KEY=token_urlsafe(48))
    for command in (
        "-m ruff check .",
        "manage.py check",
        "manage.py makemigrations --check --dry-run",
        "manage.py test intake",
        "-m pytest -q -s",
    ):
        print(command, flush=True)
        run([sys.executable, *command.split()], cwd=root, env=env, check=True)
    env.pop("AEGIS_LOCAL")
    run([sys.executable, "manage.py", "check", "--deploy"], cwd=root, env=env, check=True)
