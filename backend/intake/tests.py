"""C1 service tests. The scanner double never participates in the web runtime."""
from hashlib import sha256
import errno
import json
from pathlib import Path
import tempfile
import time
from unittest.mock import patch
from unittest import skipUnless
import os

from django.contrib.auth import get_user_model
from django.core import mail
from django.db import connection
from django.test import Client, TestCase, override_settings
from django.utils import timezone
import pyotp

from aegis.contracts import FILES, POLICY, IntakeError
from aegis.csv_profile import records
from aegis.inspection import digest

from .http import bind_workspace
from .management.commands.intake_check import database_ready
from .models import Dataset, Factor, Import, Membership, Workspace
from .worker import claim, run_one, sweep


ROWS = {
    "patients.csv": b"ID,BIRTHDATE\nFixture-A,1990-01-01\n",
    "conditions.csv": b"PATIENT,START,CODE\nFixture-A,2008-01-02,44054006\n",
    "medications.csv": b"PATIENT,START,CODE,DESCRIPTION\nFixture-A,2008-01-01,861007,Fixture\n",
    "observations.csv": b"PATIENT,DATE,CODE,VALUE,UNITS\nFixture-A,2008-01-02,4548-4,5.7001,%\n",
}


def inspect_fixture(directory):
    return {
        "status": "clear", "policy": POLICY, "scanner": "test-double",
        "digests": {name: digest(directory / name) for name in FILES},
        "records": {name: sum(1 for _ in records(directory / name, name)) for name in FILES},
    }


class IntakeTests(TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        settings = override_settings(AEGIS_STORAGE=Path(self.folder.name))
        settings.enable()
        self.addCleanup(settings.disable)
        self.owner = get_user_model().objects.create_user(username="fixture-owner")
        self.workspace = Workspace.objects.create(name="Workspace", personal=True)
        self.grant = Membership.objects.create(user=self.owner, workspace=self.workspace, role=Membership.OWNER)
        self.client.force_login(self.owner)
        session = self.client.session
        session["mfa_user"] = self.owner.pk
        session["mfa_at"] = int(time.time())
        session.save()
        self.base = f"/api/v1/workspaces/{self.workspace.pk}"

    def post(self, path, payload):
        return self.client.post(path, json.dumps(payload), content_type="application/json")

    def create(self, *, files=ROWS):
        result = self.post(f"{self.base}/uploads", {
            "name": "Fixture", "source": "in-memory test fixture", "purpose": "verification",
            "synthetic": True, "profile": "coherent_csv",
            "files": {role: {"size": len(value), "sha256": sha256(value).hexdigest()}
                      for role, value in files.items()},
        })
        self.assertEqual(result.status_code, 201, result.content)
        return result.json()["id"]

    def fill(self, job_id):
        base = f"{self.base}/uploads/{job_id}"
        for role, value in ROWS.items():
            result = self.post(base + "/parts/authorize", {
                "role": role, "number": 1, "sha256": sha256(value).hexdigest(),
            })
            self.assertEqual(result.status_code, 200)
            token = result.json()["authorization"]
            bad = self.client.put(base + "/parts", b"!" * len(value),
                                  content_type="application/octet-stream", HTTP_UPLOAD_AUTHORIZATION=token)
            self.assertEqual(bad.status_code, 422)
            good = self.client.put(base + "/parts", value,
                                   content_type="application/octet-stream", HTTP_UPLOAD_AUTHORIZATION=token)
            self.assertEqual(good.status_code, 200)
        self.assertEqual(self.post(base + "/complete", {}).status_code, 202)
        self.assertEqual(self.post(base + "/complete", {}).status_code, 202)
        return base

    def test_full_intake_and_deletion(self):
        job_id = self.create()
        self.assertEqual(self.post(f"{self.base}/uploads/{job_id}/complete", {}).status_code, 409)
        base = self.fill(job_id)
        self.assertTrue(run_one(inspect_fixture))
        self.assertFalse(run_one(inspect_fixture))
        job = Import.objects.get(pk=job_id)
        self.assertEqual(job.status, "candidate")
        quality = self.client.get(f"{self.base}/runs/{job_id}/quality")
        self.assertEqual(quality.status_code, 200)
        self.assertEqual(quality.json()["quality"]["files"]["patients.csv"]["accepted"], 1)
        self.assertNotIn(b"Fixture-A", quality.content)
        self.assertEqual(len(self.client.get(base).json()["receipts"]), 4)
        decision = self.client.delete(f"{self.base}/datasets/{job.dataset_id}", '{"confirm":true}',
                                      content_type="application/json")
        self.assertEqual(decision.status_code, 202)
        self.assertEqual(self.client.get(base).status_code, 404)
        sweep()
        job.refresh_from_db()
        self.assertEqual(job.status, "deleted")
        self.assertFalse((Path(self.folder.name) / job.pk.hex).exists())

    def test_scan_failure_holds_and_scan_detection_blocks(self):
        for outcome, code in (("inspection_pending", "inspection_unavailable"), ("blocked", "threat_detected")):
            job_id = self.create()
            self.fill(job_id)
            def rejected(_):
                raise IntakeError(code, retryable=outcome == "inspection_pending")
            self.assertTrue(run_one(rejected))
            job = Import.objects.get(pk=job_id)
            self.assertEqual(job.status, outcome)
            self.assertEqual(job.candidate, "")

    def test_expiry_and_workspace_visibility(self):
        job_id = self.create()
        job = Import.objects.get(pk=job_id)
        Import.objects.filter(pk=job.pk).update(expires_at=timezone.now())
        self.assertEqual(self.post(f"{self.base}/uploads/{job_id}/complete", {}).status_code, 410)
        other = Workspace.objects.create(name="Other")
        self.assertEqual(self.client.get(f"/api/v1/workspaces/{other.pk}/uploads/{job_id}").status_code, 404)
        self.client.logout()
        self.assertEqual(self.client.get(f"{self.base}/uploads/{job_id}").status_code, 401)

    @patch("intake.transfers.PART_BYTES", 4)
    def test_out_of_order_parts_then_late_write(self):
        first = b"1234"
        last = b"567"
        job_id = self.create(files={"archive.zip": first + last})
        path = f"{self.base}/uploads/{job_id}"

        def send(number, content):
            proof = self.post(path + "/parts/authorize", {
                "role": "archive.zip", "number": number, "sha256": sha256(content).hexdigest(),
            }).json()["authorization"]
            response = self.client.put(path + "/parts", content, content_type="application/octet-stream",
                                       HTTP_UPLOAD_AUTHORIZATION=proof)
            self.assertEqual(response.status_code, 200)
            return proof

        send(2, last)
        self.assertEqual(self.post(path + "/complete", {}).json()["missing"]["archive.zip"], [1])
        self.assertEqual(self.client.get(path).json()["receipts"][0]["number"], 2)
        proof = send(1, first)
        self.assertEqual(self.post(path + "/complete", {}).status_code, 202)
        self.assertEqual(self.client.put(path + "/parts", first, content_type="application/octet-stream",
                                         HTTP_UPLOAD_AUTHORIZATION=proof).status_code, 409)
        def check_assembly(directory):
            self.assertEqual((directory / "archive.zip").read_bytes(), first + last)
            raise IntakeError("archive_format")
        self.assertTrue(run_one(check_assembly))
        self.assertEqual(Import.objects.get(pk=job_id).status, "blocked")

    def test_revocation_before_worker_approval(self):
        job_id = self.create()
        self.fill(job_id)
        def revoked(directory):
            self.grant.delete()
            return inspect_fixture(directory)
        self.assertTrue(run_one(revoked))
        job = Import.objects.get(pk=job_id)
        self.assertEqual((job.status, job.reason, job.candidate), ("cancelled", "grant_revoked", ""))

    def test_upload_reservation_is_idempotent(self):
        data = {
            "name": "Original", "source": "fixture", "purpose": "verification", "synthetic": True,
            "files": {role: {"size": len(value), "sha256": sha256(value).hexdigest()}
                      for role, value in ROWS.items()},
        }
        def reserve():
            return self.client.post(f"{self.base}/uploads", json.dumps(data),
                                    content_type="application/json", HTTP_IDEMPOTENCY_KEY="fixture-key")
        first = reserve()
        retry = reserve()
        self.assertEqual((first.status_code, retry.status_code), (201, 200))
        self.assertEqual(first.json()["id"], retry.json()["id"])
        data["purpose"] = "different"
        self.assertEqual(reserve().status_code, 409)

    def test_corrupt_assembled_manifest_blocks_before_scanner(self):
        files = dict(ROWS)
        files["patients.csv"] = files["patients.csv"].replace(b"1990", b"1991")
        job_id = self.create(files=files)
        self.fill(job_id)
        self.assertTrue(run_one(lambda _: self.fail("Scanner called on altered bytes")))
        self.assertEqual(Import.objects.get(pk=job_id).reason, "object_integrity")

    def test_csrf_and_owner_invariant(self):
        csrf_client = Client(enforce_csrf_checks=True)
        self.assertEqual(csrf_client.post("/api/v1/auth/logout").status_code, 403)
        last_owner = self.client.delete(f"{self.base}/members/{self.grant.pk}")
        self.assertEqual(last_owner.status_code, 409)

    def test_scanner_retry_preserves_receipts(self):
        job_id = self.create()
        base = self.fill(job_id)
        def unavailable(_):
            raise IntakeError("inspection_unavailable", retryable=True)
        self.assertTrue(run_one(unavailable))
        self.assertEqual(self.post(base + "/retry", {}).status_code, 202)
        self.assertEqual(len(self.client.get(base).json()["receipts"]), 4)
        self.assertTrue(run_one(inspect_fixture))
        job = Import.objects.get(pk=job_id)
        self.assertEqual((job.status, job.attempt), ("candidate", 2))

    def test_inspected_digest_must_match_reservation(self):
        job_id = self.create()
        self.fill(job_id)
        def changed(directory):
            with (directory / "patients.csv").open("ab") as target:
                target.write(b"\n")
            return inspect_fixture(directory)
        self.assertTrue(run_one(changed))
        self.assertEqual(Import.objects.get(pk=job_id).reason, "object_integrity")

    def test_frame_and_cache_headers(self):
        response = self.client.get("/api/v1/session")
        self.assertEqual(response["X-Frame-Options"], "DENY")
        self.assertIn("no-store", response["Cache-Control"])

    def test_lease_failure_and_cancel(self):
        job_id = self.create()
        base = self.fill(job_id)
        claimed = claim()
        self.assertIsNotNone(claimed)
        self.assertIsNone(claim())
        Import.objects.filter(pk=job_id).update(lease_until=timezone.now())
        sweep()
        self.assertEqual(Import.objects.get(pk=job_id).status, "inspection_pending")
        self.assertEqual(self.post(base + "/retry", {}).status_code, 202)
        self.assertEqual(self.post(base + "/cancel", {}).status_code, 200)
        sweep()
        self.assertFalse(run_one(inspect_fixture))
        self.assertFalse((Path(self.folder.name) / claimed.pk.hex).exists())

    def test_read_needs_mfa(self):
        self.client.force_login(self.owner)
        session = self.client.session
        session.pop("mfa_user", None)
        session.save()
        self.assertEqual(self.client.get(self.base + "/datasets").status_code, 403)

    @patch("intake.transfers.shutil.disk_usage")
    def test_storage_reservation_fails_before_writes(self, usage):
        usage.return_value.free = 1
        response = self.post(self.base + "/uploads", {
            "synthetic": True, "source": "test", "name": "test", "purpose": "capacity",
            "files": {"archive.zip": {"size": 80, "sha256": "a" * 64}},
        })
        self.assertEqual(response.status_code, 507)
        self.assertFalse(Import.objects.exists())

    def test_disk_full_during_write_leaves_no_receipt(self):
        job_id = self.create()
        base = f"{self.base}/uploads/{job_id}"
        role = "patients.csv"
        payload = ROWS[role]
        proof = self.post(base + "/parts/authorize", {
            "role": role, "number": 1, "sha256": sha256(payload).hexdigest(),
        }).json()["authorization"]
        with patch("intake.transfers.os.fsync", side_effect=OSError(errno.ENOSPC, "full")):
            response = self.client.put(base + "/parts", payload, content_type="application/octet-stream",
                                       HTTP_UPLOAD_AUTHORIZATION=proof)
        self.assertEqual(response.status_code, 507)
        self.assertEqual(self.client.get(base).json()["receipts"], [])
        self.assertFalse(any(path.is_file() for path in Path(self.folder.name).rglob("*")))
        self.fill(job_id)

    def test_capacity_loss_after_queue_preserves_verified_parts(self):
        job_id = self.create()
        base = self.fill(job_id)
        with patch("intake.worker.shutil.disk_usage") as usage:
            usage.return_value.free = 1
            self.assertTrue(run_one(lambda _: self.fail("Scanner ran without scratch space")))
        job = Import.objects.get(pk=job_id)
        self.assertEqual((job.status, job.reason, job.candidate),
                         ("inspection_pending", "storage_capacity", ""))
        self.assertIsNone(job.lease)
        self.assertEqual(len(self.client.get(base).json()["receipts"]), 4)
        self.assertEqual(self.post(base + "/retry", {}).status_code, 202)
        self.assertTrue(run_one(inspect_fixture))
        job.refresh_from_db()
        self.assertEqual((job.status, job.attempt), ("candidate", 2))

    def test_baseline_requires_independent_reviewer(self):
        self.workspace.personal = False
        self.workspace.save()
        job_id = self.create()
        self.fill(job_id)
        self.assertTrue(run_one(inspect_fixture))
        url = f"{self.base}/runs/{job_id}/baseline"
        self.assertEqual(self.post(url, {"confirm": True}).status_code, 403)
        reviewer = get_user_model().objects.create_user("review@example.test")
        Membership.objects.create(workspace=self.workspace, user=reviewer, role=Membership.VIEWER)
        self.client.force_login(reviewer)
        session = self.client.session
        session["mfa_user"] = reviewer.pk
        session["mfa_at"] = int(time.time())
        session.save()
        self.assertEqual(self.post(url, {"confirm": True}).status_code, 200)
        sweep()
        self.assertEqual(Import.objects.get(pk=job_id).status, "baseline")

    @skipUnless(os.environ.get("AEGIS_LIVE_SCAN"), "Requires the ClamAV test image and signatures")
    def test_end_to_end_with_real_scanner(self):
        job_id = self.create()
        self.fill(job_id)
        with override_settings(
            AEGIS_INSPECTION_IMAGE=os.environ["AEGIS_LIVE_SCAN"],
            AEGIS_SIGNATURES=Path(os.environ["AEGIS_SIGNATURES"]),
        ):
            self.assertTrue(run_one())
        job = Import.objects.get(pk=job_id)
        self.assertEqual(job.status, "candidate", job.reason)
        self.assertTrue(job.inspect_evidence["scanner"].startswith("ClamAV "))
        self.assertEqual(job.report["files"]["patients.csv"]["accepted"], 1)


class AccountTests(TestCase):
    def post(self, client, action, data):
        return client.post(f"/api/v1/auth/{action}", json.dumps(data), content_type="application/json")

    def test_email_proof_then_password_and_mfa(self):
        client = self.client
        email = "test@example.test"
        password = "Test-passphrase-2815-for-account"
        self.assertEqual(self.post(client, "signup", {"email": email}).status_code, 202)
        self.assertFalse(get_user_model().objects.filter(username=email).exists())
        token = mail.outbox[0].body.strip().splitlines()[-1]
        data = {"token": token, "password": password}
        self.assertEqual(self.post(client, "verify", data).status_code, 201)
        self.assertEqual(self.post(client, "verify", data).status_code, 409)
        self.assertEqual(self.post(client, "login", {"email": email, "password": password}).status_code, 200)
        self.assertEqual(client.post("/api/v1/workspaces", '{"name":"Org"}',
                                     content_type="application/json").status_code, 403)
        self.assertEqual(self.post(client, "mfa/setup", {"password": password}).status_code, 200)
        factor = Factor.objects.get(user__username=email)
        with patch("intake.accounts.time.time", return_value=1_800_000_000):
            code = pyotp.TOTP(factor.seed).generate_otp(60_000_000)
            confirmed = self.post(client, "mfa/confirm", {"code": code})
            self.assertEqual(confirmed.status_code, 200)
            recovery_codes = confirmed.json()["recovery_codes"]
            self.assertEqual(len(set(recovery_codes)), 10)
            self.assertEqual(self.post(client, "mfa/confirm", {"code": code}).status_code, 403)
        self.assertEqual(client.post("/api/v1/workspaces", '{"name":"Org"}',
                                     content_type="application/json").status_code, 201)
        self.assertEqual(self.post(client, "logout", {}).status_code, 200)
        self.assertIsNone(client.get("/api/v1/session").json()["user"])
        self.assertEqual(self.post(client, "login", {"email": email, "password": password}).status_code, 200)
        self.assertEqual(self.post(client, "mfa/recovery", {"code": recovery_codes[0]}).status_code, 200)
        self.assertEqual(self.post(client, "mfa/recovery", {"code": recovery_codes[0]}).status_code, 403)

    def test_recovery_revokes_session_preserving_mfa(self):
        email = "reset@example.test"
        user = get_user_model().objects.create_user(email, email, "Fixture-passphrase-3865")
        Factor.objects.create(user=user, seed=pyotp.random_base32(), active=True)
        self.client.force_login(user)
        recovery = Client()
        self.assertEqual(self.post(recovery, "recover", {"email": email}).status_code, 202)
        token = mail.outbox[0].body.strip().splitlines()[-1]
        data = {"email": email, "token": token, "password": "Changed-passphrase-8927"}
        self.assertEqual(self.post(recovery, "recover/confirm", data).status_code, 200)
        self.assertEqual(self.post(recovery, "recover/confirm", data).status_code, 422)
        self.assertIsNone(self.client.get("/api/v1/session").json()["user"])
        self.assertTrue(Factor.objects.get(user=user).active)

    def test_invitation_is_scoped_and_single_use(self):
        owner = get_user_model().objects.create_user("owner@example.test", "owner@example.test")
        reviewer = get_user_model().objects.create_user("review@example.test", "review@example.test")
        workspace = Workspace.objects.create(name="Organization")
        Membership.objects.create(workspace=workspace, user=owner, role=Membership.OWNER)
        self.client.force_login(owner)
        session = self.client.session
        session["mfa_user"] = owner.pk
        session.save()
        with self.captureOnCommitCallbacks(execute=True):
            invitation = self.client.post(f"/api/v1/workspaces/{workspace.pk}/invitations",
                json.dumps({"email": reviewer.email, "role": Membership.VIEWER}), content_type="application/json")
        self.assertEqual(invitation.status_code, 202)
        token = mail.outbox[0].body.strip().splitlines()[-1]
        route = "/api/v1/invitations/accept"
        def post(client):
            return client.post(route, json.dumps({"token": token}), content_type="application/json")
        self.assertEqual(post(self.client).status_code, 404)
        visitor = Client()
        visitor.force_login(reviewer)
        self.assertEqual(post(visitor).status_code, 403)
        session = visitor.session
        session["mfa_user"] = reviewer.pk
        session.save()
        self.assertEqual(post(visitor).status_code, 200)
        self.assertEqual(post(visitor).status_code, 410)
        self.assertEqual(Membership.objects.get(workspace=workspace, user=reviewer).role, Membership.VIEWER)

    def test_expired_invitation_cannot_be_redeemed(self):
        from django.core import signing
        from .models import Invitation
        from .accounts import INVITE_SALT

        owner = get_user_model().objects.create_user("test-owner")
        user = get_user_model().objects.create_user("reviewer", "test@example.test")
        workspace = Workspace.objects.create(name="Org")
        Membership.objects.create(workspace=workspace, user=owner, role=Membership.OWNER)
        invitation = Invitation.objects.create(workspace=workspace, inviter=owner, recipient=user.email,
                                               role=Membership.VIEWER, expires_at=timezone.now())
        token = signing.dumps(str(invitation.pk), salt=INVITE_SALT)
        self.client.force_login(user)
        session = self.client.session
        session["mfa_user"] = user.pk
        session.save()
        result = self.client.post("/api/v1/invitations/accept", {"token": token}, content_type="application/json")
        self.assertEqual(result.status_code, 410)
        self.assertFalse(Membership.objects.filter(workspace=workspace, user=user).exists())


@skipUnless(os.environ.get("AEGIS_TEST_RLS") == "1", "Requires a disposable PostgreSQL cluster")
class PostgreSQLPolicyTests(TestCase):
    def test_database_policies_on_reused_connection(self):
        sql_file = Path(__file__).resolve().parent.parent / "db" / "tenant_policies.sql"
        with connection.cursor() as cursor:
            cursor.execute("CREATE ROLE aegis_web NOLOGIN")
            cursor.execute("CREATE ROLE aegis_worker NOLOGIN")
            cursor.execute(sql_file.read_text().replace("\nBEGIN;\n", "\n").replace("\nCOMMIT;", ""))
        user = get_user_model().objects.create_user(username="policy-test")
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        from aegis.terminology import BUILTIN_DRAFT
        term_path = Path(temporary.name) / "terms.json"
        term_raw = json.dumps(BUILTIN_DRAFT).encode("utf-8")
        term_path.write_bytes(term_raw)
        storage = override_settings(
            AEGIS_STORAGE=Path(temporary.name),
            AEGIS_TERMINOLOGY=str(term_path),
            AEGIS_TERMINOLOGY_SHA256=sha256(term_raw).hexdigest(),
        )
        storage.enable()
        self.addCleanup(storage.disable)
        from .models import ResearchGrant
        first, second, denied = [Workspace.objects.create(name=name) for name in ("A", "B", "C")]
        memberships = {}
        for workspace in (first, second):
            memberships[workspace.pk] = Membership.objects.create(workspace=workspace, user=user, role=Membership.OWNER)
        for workspace in (first, second, denied):
            Dataset.objects.create(workspace=workspace, name="Policy fixture")
        self.client.force_login(user)
        session = self.client.session
        session["mfa_user"] = user.pk
        session.save()
        with connection.cursor() as cursor:
            cursor.execute("SET LOCAL ROLE aegis_web")
            try:
                self.assertTrue(database_ready("web"))
                self.assertFalse(Dataset.objects.exists())
                bind_workspace(first.pk, user.pk)
                self.assertEqual(list(Dataset.objects.values_list("workspace_id", flat=True)), [first.pk])
                bind_workspace(second.pk, user.pk)
                self.assertEqual(list(Dataset.objects.values_list("workspace_id", flat=True)), [second.pk])
                bind_workspace(denied.pk, user.pk)
                self.assertFalse(Dataset.objects.exists())
                manifest = {role: {"size": len(value), "sha256": sha256(value).hexdigest()}
                            for role, value in ROWS.items()}
                result = self.client.post(f"/api/v1/workspaces/{first.pk}/uploads", json.dumps({
                    "name": "Policy upload", "source": "fixture", "purpose": "verification",
                    "synthetic": True, "files": manifest, "profile": "coherent_csv",
                }), content_type="application/json")
                self.assertEqual(result.status_code, 201, result.content)
                forbidden = self.client.get(f"/api/v1/workspaces/{denied.pk}/datasets")
                self.assertEqual(forbidden.status_code, 404)
                path = f"/api/v1/workspaces/{first.pk}/uploads/{result.json()['id']}"
                for role, content in ROWS.items():
                    token = self.client.post(path + "/parts/authorize", json.dumps({
                        "role": role, "number": 1, "sha256": manifest[role]["sha256"],
                    }), content_type="application/json").json()["authorization"]
                    receipt = self.client.put(path + "/parts", content, content_type="application/octet-stream",
                                              HTTP_UPLOAD_AUTHORIZATION=token)
                    self.assertEqual(receipt.status_code, 200)
                self.assertEqual(self.client.post(path + "/complete", {}).status_code, 202)
                cursor.execute("SET LOCAL ROLE aegis_worker")
                self.assertTrue(database_ready("worker"))
                self.assertTrue(run_one(inspect_fixture))
                sweep()
                job_id = result.json()["id"]
                self.assertEqual(Import.objects.get(pk=job_id).status, "candidate")
                cursor.execute("SET LOCAL ROLE aegis_web")
                bind_workspace(first.pk, user.pk)
                pub = self.client.post(f"/api/v1/workspaces/{first.pk}/runs/{job_id}/publish",
                                       '{"profile":"ordinary"}', content_type="application/json")
                self.assertEqual(pub.status_code, 202, pub.content)
                cursor.execute("SET LOCAL ROLE aegis_worker")
                self.assertTrue(run_one(inspect_fixture))
                cursor.execute("SET LOCAL ROLE aegis_web")
                bind_workspace(first.pk, user.pk)
                # Org owner without ResearchGrant receives 403 before evaluation.
                denied_q = self.client.post(f"/api/v1/workspaces/{first.pk}/query/count", json.dumps({
                    "snapshot_id": pub.json()["id"],
                    "definition": {"diagnosis": {"code": "44054006", "system": "SNOMED_CT"}},
                }), content_type="application/json")
                self.assertEqual(denied_q.status_code, 403)
                ResearchGrant.objects.create(
                    workspace=first, membership=memberships[first.pk], user=user,
                    can_quality=True, can_research=True, can_export=True, granted_by=user,
                )
                self.assertTrue(ResearchGrant.objects.exists())
                query = self.client.post(f"/api/v1/workspaces/{first.pk}/query/count", json.dumps({
                    "snapshot_id": pub.json()["id"],
                    "definition": {"diagnosis": {"code": "44054006", "system": "SNOMED_CT"}},
                }), content_type="application/json")
                self.assertEqual(query.status_code, 202, query.content)
                cursor.execute("SET LOCAL ROLE aegis_worker")
                self.assertTrue(run_one(inspect_fixture))
                cursor.execute("SET LOCAL ROLE aegis_web")
                bind_workspace(first.pk, user.pk)
                endpoint = f"/api/v1/workspaces/{first.pk}/executions/{query.json()['id']}/result"
                self.assertEqual(self.client.get(endpoint).json()["status"], "suppressed")
                bind_workspace(denied.pk, user.pk)
                from .models import Snapshot
                self.assertFalse(Snapshot.objects.exists())
                self.assertFalse(ResearchGrant.objects.exists())
            finally:
                if not connection.needs_rollback:
                    cursor.execute("RESET ROLE")


class SummaryChatAndRoleTests(TestCase):
    def test_summary_chat_and_change_role_endpoints(self):
        User = get_user_model()
        owner = User.objects.create_user(username="o@test.local", email="o@test.local", password="StrongPassword123!")
        mgr = User.objects.create_user(username="m@test.local", email="m@test.local", password="StrongPassword123!")
        ws = Workspace.objects.create(name="Org Test", personal=False)
        owner_mem = Membership.objects.create(workspace=ws, user=owner, role=Membership.OWNER)
        m_mem = Membership.objects.create(workspace=ws, user=mgr, role=Membership.MANAGER)
        from .models import ResearchGrant as _RG
        _RG.objects.create(
            workspace=ws, membership=owner_mem, user=owner,
            can_quality=True, can_research=True, can_export=True, granted_by=owner,
        )
        ds = Dataset.objects.create(workspace=ws, name="Synthetic 1")
        from datetime import timedelta as _td
        from django.utils import timezone as _tz
        imp = Import.objects.create(
            dataset=ds, importer=owner, status="candidate",
            membership_generation=owner_mem.generation, membership_id_at_start=owner_mem.pk,
            manifest={}, declaration={"purpose": "test", "source": "synthea"},
            expires_at=_tz.now() + _td(hours=1),
            report={"files": {"patients.csv": {"accepted": 50, "rejected": 0, "duplicate": 0, "held": 0}},
                    "non_accepted_reasons": {}, "review": []},
        )
        self.client.force_login(owner)
        sess = self.client.session
        sess["mfa_user"] = owner.pk
        sess["mfa_at"] = time.time()
        sess.save()

        with patch("aegis.ai_summary._configured_slots", return_value=[]):
            r_sum = self.client.get(f"/api/v1/workspaces/{ws.pk}/runs/{imp.pk}/summary?language=Spanish")
            self.assertEqual(r_sum.status_code, 200)
            self.assertTrue(r_sum.json()["verified"])
            self.assertIn("50", r_sum.json()["summary"])

            r_chat = self.client.post(
                f"/api/v1/workspaces/{ws.pk}/chat",
                data=json.dumps({"message": "Why were records rejected or censored?", "language": "English"}),
                content_type="application/json",
            )
            self.assertEqual(r_chat.status_code, 200)
            self.assertTrue(r_chat.json()["verified"])
            self.assertIn("50", r_chat.json()["answer"])

        r_role = self.client.post(
            f"/api/v1/workspaces/{ws.pk}/members/{m_mem.pk}/role",
            data=json.dumps({"role": "reviewer"}),
            content_type="application/json",
        )
        self.assertEqual(r_role.status_code, 200)
        self.assertEqual(r_role.json()["role"], "reviewer")

        r_last = self.client.post(
            f"/api/v1/workspaces/{ws.pk}/members/{owner_mem.pk}/role",
            data=json.dumps({"role": Membership.MANAGER}),
            content_type="application/json",
        )
        self.assertEqual(r_last.status_code, 409)

    def test_simple_password_signup_and_login_without_smtp(self):
        with self.settings(SIMPLE_AUTH=True):
            email = "simple@test.local"
            pw = "Simple-Passphrase-2026!"
            r_up = self.client.post(
                "/api/v1/auth/signup",
                data=json.dumps({"name": "Simple User", "email": email, "password": pw}),
                content_type="application/json",
            )
            self.assertEqual(r_up.status_code, 201)
            self.assertEqual(r_up.json()["status"], "signed_in")
            self.assertEqual(len(mail.outbox), 0)
            self.assertEqual(self.client.get("/api/v1/workspaces").status_code, 200)
            self.client.post("/api/v1/auth/logout", data="{}", content_type="application/json")
            r_in = self.client.post(
                "/api/v1/auth/login",
                data=json.dumps({"email": email, "password": pw}),
                content_type="application/json",
            )
            self.assertEqual(r_in.status_code, 200)
            self.assertFalse(r_in.json()["mfa_required"])
            self.assertEqual(self.client.get("/api/v1/workspaces").status_code, 200)
            self.client.post("/api/v1/auth/logout", data="{}", content_type="application/json")
            r_user = self.client.post(
                "/api/v1/auth/login",
                data=json.dumps({"email": "Simple User", "password": pw}),
                content_type="application/json",
            )
            self.assertEqual(r_user.status_code, 200)
            self.assertFalse(r_user.json()["mfa_required"])
