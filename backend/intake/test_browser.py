"""Opt-in browser path. Serve the real split bundle against a temporary Django DB."""
import os
from pathlib import Path
import subprocess
import tempfile
import time
from unittest import skipUnless

from django.core import mail
from django.db import close_old_connections
from django.test import LiveServerTestCase, override_settings
import pyotp

from .models import Factor, Membership, Report, ResearchExecution
from .test_c2 import _build_csvs, fixture_package
from .tests import inspect_fixture
from .worker import run_one

FRONT = Path(__file__).resolve().parents[2] / "frontend"
DIST = FRONT / "dist"


@skipUnless(os.environ.get("AEGIS_BROWSER_TEST") == "1", "Requires production build, Node and browser")
@override_settings(ALLOWED_HOSTS=["127.0.0.1"])
class BrowserIntegration(LiveServerTestCase):
    host = "127.0.0.1"

    def test_real_client(self):
        from hashlib import sha256
        import json
        from aegis.terminology import BUILTIN_DRAFT

        with tempfile.TemporaryDirectory() as folder:
            term_path = Path(folder) / "terms.json"
            term_raw = json.dumps(BUILTIN_DRAFT).encode("utf-8")
            term_path.write_bytes(term_raw)
            with self.settings(
                AEGIS_STORAGE=Path(folder) / "private",
                AEGIS_TERMINOLOGY=str(term_path),
                AEGIS_TERMINOLOGY_SHA256=sha256(term_raw).hexdigest(),
            ):
                self._run_real_client(folder, _build_csvs)

    def _run_real_client(self, folder, _build_csvs):
        self.assertTrue((DIST / "index.html").is_file())
        email = "browser@example.test"
        password = "Temporary-Integration-127"
        ids = range(1, 16)
        files = _build_csvs(
            [f"P{i:02d},1980-01-01," for i in ids],
            [f"P{i:02d},2010-01-01,44054006" for i in ids],
            [f"P{i:02d},2010-01-01,861007,Metformin" for i in ids],
            [f"P{i:02d},2010-01-05,4548-4,7.0,%" for i in ids],
        )
        for name, data in files.items():
            (Path(folder) / name).write_bytes(data)
        env = dict(os.environ, TEST_URL=self.live_server_url, TEST_EMAIL=email, TEST_PASSWORD=password,
                   TEST_FOLDER=folder)
        with subprocess.Popen(["node", "scripts/core-live.mjs"], cwd=FRONT, env=env) as browser:
            prepared = False
            deadline = time.monotonic() + 165
            try:
                while browser.poll() is None and time.monotonic() < deadline:
                    close_old_connections()
                    # Pass test-only challenges through the private temporary directory.
                    email_code = Path(folder) / "email-code"
                    factor_code = Path(folder) / "factor-code"
                    if mail.outbox and not email_code.exists():
                        email_code.write_text(mail.outbox[0].body.strip().splitlines()[-1], encoding="ascii")
                    if not factor_code.exists():
                        seed = Factor.objects.values_list("seed", flat=True).first()
                        if seed:
                            factor_code.write_text(pyotp.TOTP(seed).now(), encoding="ascii")
                    if not prepared and (grant := Membership.objects.filter(user__email=email).first()):
                        from django.contrib.auth import get_user_model
                        reviewer = get_user_model().objects.create_user("browser-reviewer")
                        fixture_package(grant.workspace, grant.user, reviewer)
                        prepared = True
                    run_one(inspect_fixture)
                    time.sleep(0.25)
                self.assertEqual(browser.poll(), 0)
                self.assertEqual(Report.objects.count(), 1)
                self.assertEqual(ResearchExecution.objects.filter(revision__question__isnull=False).count(), 1)
            finally:
                if browser.poll() is None:
                    browser.kill()
