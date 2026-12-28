"""Exercise actual loopback HTTP, cookies and CSRF against a temporary database."""
from pathlib import Path
import tempfile
from unittest.mock import patch
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.test import LiveServerTestCase
import pyotp

from aegis.contracts import IntakeError
from aegis.intake_client import LocalAPI, authenticate, select_input, transfer
from .models import Factor, Import, Membership, Workspace
from .tests import ROWS, inspect_fixture
from .worker import run_one


class LocalClientTests(LiveServerTestCase):
    host = "127.0.0.1"

    def test_user_selected_folder_over_http(self):
        with tempfile.TemporaryDirectory() as directory, self.settings(AEGIS_STORAGE=Path(directory) / "data"):
            source = Path(directory) / "folder with spaces"
            source.mkdir()
            for role, content in ROWS.items():
                (source / role).write_bytes(content)
            password = "Local-example-39174"
            email = "tester@example.test"
            user = get_user_model().objects.create_user(email, email, password)
            seed = pyotp.random_base32()
            Factor.objects.create(user=user, seed=seed, active=True)
            workspace = Workspace.objects.create(personal=True, name="Client")
            Membership.objects.create(workspace=workspace, user=user, role=Membership.OWNER)
            client = LocalAPI(self.server_thread.port)
            with patch("aegis.intake_client.getpass", side_effect=[password, pyotp.TOTP(seed).now()]):
                authenticate(client, email, False)
            base = f"/workspaces/{workspace.pk}"
            files, manifest = select_input(source)
            data = {"name": "Fixture", "synthetic": True, "source": "test", "purpose": "client",
                    "files": manifest, "profile": "coherent_csv"}
            key = str(uuid4())
            with patch("aegis.intake_client.print"):
                job_id, state = transfer(client, base, data, files, key)
                self.assertEqual(state["status"], "queued")
                self.assertTrue(run_one(inspect_fixture))
                repeated, state = transfer(client, base, data, files, key)
            self.assertEqual(job_id, repeated)
            self.assertEqual(state["status"], "candidate")
            self.assertEqual(Import.objects.count(), 1)
            client.call("POST", "/auth/logout", {})
            with self.assertRaises(IntakeError):
                client.call("GET", base + "/datasets")
