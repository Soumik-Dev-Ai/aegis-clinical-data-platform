"""C2 integration tests: publication, clinical boundaries, dual verification, disclosure, CLI, and scale."""
from datetime import timedelta
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import time
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import Client, TestCase, override_settings
from django.utils import timezone

from aegis.cli import CHALLENGE_TEMPLATE, run_folder
from aegis.research import evaluate_primary_sql, evaluate_reference_python
from aegis.terminology import BUILTIN_DRAFT, package_digest
from .models import (
    Dataset, DownloadTicket, Import, Membership, ReleaseDecision, ResearchExecution,
    ResearchGrant, Snapshot, TerminologyPackage, Workspace,
)
from .tests import inspect_fixture
from .worker import run_one, sweep


def _build_csvs(patients, conditions, medications, observations):
    return {
        "patients.csv": ("ID,BIRTHDATE,DEATHDATE\n" + "\n".join(patients) + "\n").encode(),
        "conditions.csv": ("PATIENT,START,CODE\n" + "\n".join(conditions) + "\n").encode(),
        "medications.csv": ("PATIENT,START,CODE,DESCRIPTION\n" + "\n".join(medications) + "\n").encode(),
        "observations.csv": ("PATIENT,DATE,CODE,VALUE,UNITS\n" + "\n".join(observations) + "\n").encode(),
    }


def fixture_package(workspace, owner, reviewer):
    # Isolated test DB only. Simulate the independent approval record as well as a file pin.
    return TerminologyPackage.objects.create(
        workspace=workspace, proposed_by=owner, approved_by=reviewer, approved_at=timezone.now(),
        status="approved", version=BUILTIN_DRAFT["version"], name="fixture",
        rules=BUILTIN_DRAFT, digest=package_digest(BUILTIN_DRAFT),
    )


class ResearchIntegrationTests(TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        term_file = Path(self.folder.name) / "approved_terms.json"
        term_bytes = json.dumps(BUILTIN_DRAFT).encode("utf-8")
        term_file.write_bytes(term_bytes)
        self.term_file = str(term_file)
        self.term_sha = sha256(term_bytes).hexdigest()
        storage = override_settings(
            AEGIS_STORAGE=Path(self.folder.name),
            AEGIS_TERMINOLOGY=self.term_file,
            AEGIS_TERMINOLOGY_SHA256=self.term_sha,
        )
        storage.enable()
        self.addCleanup(storage.disable)
        self.owner = get_user_model().objects.create_user("c2-owner", "owner@example.test", "StrongPass-12345")
        self.reviewer = get_user_model().objects.create_user("c2-reviewer", "rev@example.test", "StrongPass-12345")
        self.workspace = Workspace.objects.create(name="C2 Org", personal=False)
        self.fixture = fixture_package(self.workspace, self.owner, self.reviewer)
        self.grant = Membership.objects.create(user=self.owner, workspace=self.workspace, role=Membership.OWNER)
        self.rev_grant = Membership.objects.create(
            user=self.reviewer, workspace=self.workspace, role=Membership.VIEWER,
        )
        self.research_grant = ResearchGrant.objects.create(
            workspace=self.workspace, membership=self.grant, user=self.owner, dataset=None,
            can_quality=True, can_research=True, can_export=True, granted_by=self.owner,
        )
        self._login(self.owner)
        self.base = f"/api/v1/workspaces/{self.workspace.pk}"

    def _login(self, user):
        self.client.force_login(user)
        session = self.client.session
        session["mfa_user"] = user.pk
        session["mfa_at"] = int(time.time())
        session.save()

    def test_pin_is_not_approval(self):
        from aegis.contracts import IntakeError
        from aegis.publish import resolve_terminology
        self.assertTrue(resolve_terminology(self.workspace)[2])
        self.fixture.approved_by = self.owner
        self.fixture.save()
        with self.assertRaises(IntakeError):
            resolve_terminology(self.workspace)
        self.fixture.approved_by = self.reviewer
        self.fixture.revoked_at = timezone.now()
        self.fixture.save()
        with self.assertRaises(IntakeError):
            resolve_terminology(self.workspace)
        with self.assertRaises(IntakeError):
            resolve_terminology(Workspace.objects.create(name="Other workspace", personal=False))

    def _post(self, path, payload, **headers):
        return self.client.post(path, json.dumps(payload), content_type="application/json", **headers)

    def _ingest_and_publish(self, files, *, name="Study", expected_previous=None, term_id=None):
        res = self._post(f"{self.base}/uploads", {
            "name": name, "source": "synthetic fixture", "purpose": "c2 test",
            "synthetic": True, "profile": "coherent_csv",
            "files": {r: {"size": len(b), "sha256": sha256(b).hexdigest()} for r, b in files.items()},
        })
        self.assertEqual(res.status_code, 201, res.content)
        job_id = res.json()["id"]
        upath = f"{self.base}/uploads/{job_id}"
        for role, content in files.items():
            tok = self._post(upath + "/parts/authorize", {
                "role": role, "number": 1, "sha256": sha256(content).hexdigest(),
            }).json()["authorization"]
            self.assertEqual(self.client.put(
                upath + "/parts", content, content_type="application/octet-stream",
                HTTP_UPLOAD_AUTHORIZATION=tok,
            ).status_code, 200)
        self.assertEqual(self._post(upath + "/complete", {}).status_code, 202)
        self.assertTrue(run_one(inspect_fixture))
        pub_body = {"profile": "ordinary"}
        if expected_previous:
            pub_body["expected_previous"] = str(expected_previous)
        if term_id:
            pub_body["terminology_id"] = str(term_id)
        pub = self._post(f"{self.base}/runs/{job_id}/publish", pub_body)
        self.assertEqual(pub.status_code, 202, pub.content)
        snap_id = pub.json()["id"]
        self.assertTrue(run_one(inspect_fixture))
        return job_id, Snapshot.objects.get(pk=snap_id)

    def test_clinical_boundaries_r01_to_r13_and_dual_agreement(self):
        # Construct 14 distinct synthetic patients exercising every boundary (10+ qualify -> approved).
        patients = []
        conditions = []
        medications = []
        observations = []

        # P01..P10: qualify cleanly (including R01 exact 18th birthday, R03 diag after exposure,
        # R05 5.700000000000000001, R07 offset timestamp written day, R09 repeated events,
        # R10 combination drug 861819, R13 Feb 29 leap-day -> Mar 1).
        for i in range(1, 11):
            pid = f"Q{i:02d}"
            if i == 1:  # R01: exact 18th birthday
                patients.append(f"{pid},1990-05-10,")
                medications.append(f"{pid},2008-05-10,861007,Metformin")
                observations.append(f"{pid},2008-05-11,4548-4,5.71,%")
                conditions.append(f"{pid},2008-05-01,44054006")
            elif i == 2:  # R03 diagnosis after exposure + R05 exact 18-digit decimal > 5.7
                patients.append(f"{pid},1980-01-01,")
                medications.append(f"{pid},2010-01-01,861010,Metformin")
                observations.append(f"{pid},2010-01-02,4548-4,5.700000000000000001,%")
                conditions.append(f"{pid},2015-01-01,44054006")
            elif i == 3:  # R07 offset timestamp crosses UTC midnight (stays May 12 written date)
                patients.append(f"{pid},1985-01-01,")
                medications.append(f"{pid},2010-05-11,861004,Metformin")
                observations.append(f"{pid},2010-05-12T23:45:00-05:00,4548-4,6.1,%")
                conditions.append(f"{pid},2009-01-01,44054006")
            elif i == 4:  # R09 + R10 combination drug + repeated events -> count once
                patients.append(f"{pid},1980-01-01,")
                medications.append(f"{pid},2010-01-01,861819,Metformin/Sitagliptin")
                medications.append(f"{pid},2011-01-01,861007,Metformin")
                observations.append(f"{pid},2010-01-05,4548-4,7.0,%")
                observations.append(f"{pid},2010-02-05,4548-4,8.0,%")
                conditions.append(f"{pid},2009-01-01,44054006")
                conditions.append(f"{pid},2012-01-01,44054006")
            elif i == 5:  # R13 Feb 29 leap-day birth -> Mar 1 in 2009 (non-leap)
                patients.append(f"{pid},1991-02-29," if False else f"{pid},1992-02-29,")
                # 1992-02-29 + 18 years in 2010 (non-leap) -> 2010-03-01 is age 18
                medications.append(f"{pid},2010-03-01,860975,Metformin ER")
                observations.append(f"{pid},2010-03-02,4548-4,5.8,%")
                conditions.append(f"{pid},2010-01-01,44054006")
            else:
                patients.append(f"{pid},1980-01-01,")
                medications.append(f"{pid},2010-01-01,860981,Metformin")
                observations.append(f"{pid},2010-01-10,4548-4,6.5,%")
                conditions.append(f"{pid},2010-01-01,44054006")

        # Non-qualifying boundary patients:
        # E1 (R02): first metformin at 17, refill at 19 -> MUST EXCLUDE
        patients.append("E1,1990-01-01,")
        conditions.append("E1,2005-01-01,44054006")
        medications.append("E1,2007-06-01,861007,Metformin")
        medications.append("E1,2009-06-01,861007,Metformin")
        observations.append("E1,2009-07-01,4548-4,8.0,%")

        # E2 (R06): same-day later clock time only -> MUST EXCLUDE for min_days=1
        patients.append("E2,1980-01-01,")
        conditions.append("E2,2009-01-01,44054006")
        medications.append("E2,2010-05-10T08:00:00,861007,Metformin")
        observations.append("E2,2010-05-10T19:00:00,4548-4,7.5,%")

        # E3 (R08): high lab before exposure + low lab after exposure -> MUST EXCLUDE
        patients.append("E3,1980-01-01,")
        conditions.append("E3,2009-01-01,44054006")
        medications.append("E3,2010-05-10,861007,Metformin")
        observations.append("E3,2010-05-01,4548-4,8.5,%")
        observations.append("E3,2010-05-20,4548-4,5.70,%")

        # E4 (R13): Feb 29 1992 birth, exposed 2010-02-28 (age 17) -> MUST EXCLUDE
        patients.append("E4,1992-02-29,")
        conditions.append("E4,2009-01-01,44054006")
        medications.append("E4,2010-02-28,861007,Metformin")
        observations.append("E4,2010-03-05,4548-4,7.2,%")

        # E5 (R04): wrong diagnosis code + Lisinopril negative control (314076)
        patients.append("E5,1980-01-01,")
        conditions.append("E5,2009-01-01,99999999")
        medications.append("E5,2010-01-01,314076,Lisinopril")
        observations.append("E5,2010-01-05,4548-4,7.2,%")

        files = _build_csvs(patients, conditions, medications, observations)
        _, snap = self._ingest_and_publish(files)
        self.assertEqual(snap.status, "published")

        # Challenge certification profile is refused (422 certification_unavailable).
        refused = self._post(f"{self.base}/query/count", {
            "snapshot_id": str(snap.pk), "profile": "challenge", "definition": CHALLENGE_TEMPLATE,
        })
        self.assertEqual(refused.status_code, 422)
        self.assertEqual(refused.json()["error"], "certification_unavailable")

        # Uncalibrated (<30 runs) queues via DEC-R29 (202), worker evaluates, result commits release (10).
        queued = self._post(f"{self.base}/query/count", {
            "snapshot_id": str(snap.pk), "definition": CHALLENGE_TEMPLATE,
        }, HTTP_IDEMPOTENCY_KEY="query-challenge-001")
        self.assertEqual(queued.status_code, 202)
        exec_id = queued.json()["id"]

        # Replay with same Idempotency-Key returns same execution; changed body conflicts.
        replay = self._post(f"{self.base}/query/count", {
            "snapshot_id": str(snap.pk), "definition": CHALLENGE_TEMPLATE,
        }, HTTP_IDEMPOTENCY_KEY="query-challenge-001")
        self.assertEqual(replay.json()["id"], exec_id)
        conflict = self._post(f"{self.base}/query/count", {
            "snapshot_id": str(snap.pk),
            "definition": {"diagnosis": {"system": "SNOMED_CT", "code": "44054006"}},
        }, HTTP_IDEMPOTENCY_KEY="query-challenge-001")
        self.assertEqual(conflict.status_code, 409)

        self.assertTrue(run_one(inspect_fixture))
        result = self.client.get(f"{self.base}/executions/{exec_id}/result")
        self.assertEqual(result.status_code, 200, result.content)
        self.assertEqual(result.json()["status"], "approved")
        self.assertEqual(result.json()["count"], 10)
        self.assertEqual(result.json()["verification_status"], "ordinary_dual_checked")

        # R12 window check: min_days=1, max_days=30 excludes Q06..Q10? All Q1..Q10 are <= 9 days -> 10,
        # whereas min_days=1, max_days=2 includes only Q1, Q2, Q3, Q5 (4 people -> suppressed).
        q_win = self._post(f"{self.base}/query/count", {
            "snapshot_id": str(snap.pk),
            "definition": {
                **CHALLENGE_TEMPLATE,
                "observation": {**CHALLENGE_TEMPLATE["observation"], "max_days": 2},
            },
        })
        self.assertEqual(q_win.status_code, 202)
        self.assertTrue(run_one(inspect_fixture))
        res_win = self.client.get(f"{self.base}/executions/{q_win.json()['id']}/result")
        self.assertEqual(res_win.status_code, 200)
        self.assertEqual(res_win.json(), {
            "status": "suppressed",
            "message": "Result withheld under the applicable privacy policy.",
        })

        # Verify SQL vs Python evaluators directly for a diagnosis-only query (14 patients with 44054006).
        diag_def = {"population": "distinct_patients", "diagnosis": {"system": "SNOMED_CT", "code": "44054006", "timing": "any"}}
        self.assertEqual(len(evaluate_primary_sql(snap, diag_def, BUILTIN_DRAFT)), 14)
        self.assertEqual(
            evaluate_primary_sql(snap, diag_def, BUILTIN_DRAFT),
            evaluate_reference_python(snap, diag_def, BUILTIN_DRAFT),
        )

    def test_missing_evidence_r11_g13_g15_and_disagreement_r14(self):
        # 1 missing START on P1 metformin out of 25 rows (4% < 5% quality threshold -> candidate).
        patients = ["P1,1980-01-01,"] + [f"B{i:02d},1980-01-01," for i in range(1, 25)]
        conditions = ["P1,2009-01-01,44054006"] + [f"B{i:02d},2009-01-01,44054006" for i in range(1, 25)]
        meds = ["P1,,861007,Metformin", "P1,2010-01-01,861007,Metformin"] + [
            f"B{i:02d},2010-01-01,861007,Metformin" for i in range(1, 24)
        ]
        obs = ["P1,2010-01-05,4548-4,7.0,%"]
        files_clean = _build_csvs(patients, conditions, meds, obs)
        _, snap = self._ingest_and_publish(files_clean)

        # Challenge question MUST fail with 422 exposure_evidence_unavailable (cannot promote refill!).
        q = self._post(f"{self.base}/query/count", {
            "snapshot_id": str(snap.pk), "definition": CHALLENGE_TEMPLATE,
        })
        self.assertEqual(q.status_code, 202)
        self.assertTrue(run_one(inspect_fixture))
        res = self.client.get(f"{self.base}/executions/{q.json()['id']}/result")
        self.assertEqual(res.status_code, 422)
        self.assertEqual(res.json()["error"], "exposure_evidence_unavailable")

        # G13: Unrelated diagnosis-only question on the same ordinary snapshot SUCCEEDS (25 -> approved)!
        q_diag = self._post(f"{self.base}/query/count", {
            "snapshot_id": str(snap.pk),
            "definition": {"diagnosis": {"system": "SNOMED_CT", "code": "44054006"}},
        })
        self.assertTrue(run_one(inspect_fixture))
        res_diag = self.client.get(f"{self.base}/executions/{q_diag.json()['id']}/result")
        self.assertEqual(res_diag.status_code, 200)
        self.assertEqual(res_diag.json()["status"], "approved")
        self.assertEqual(res_diag.json()["count"], 25)

        # R14: Equal-count disagreement between SQL and Python blocks release (409 verification_failed).
        equal_wrong = {f"fake-person-{i:02d}".encode() for i in range(25)}
        with patch("intake.worker.evaluate_reference_python", return_value=equal_wrong):
            q_bad = self._post(f"{self.base}/query/count", {
                "snapshot_id": str(snap.pk),
                "definition": {"diagnosis": {"system": "SNOMED_CT", "code": "44054006"}},
            })
            self.assertTrue(run_one(inspect_fixture))
            res_bad = self.client.get(f"{self.base}/executions/{q_bad.json()['id']}/result")
            self.assertEqual(res_bad.status_code, 409)
            self.assertEqual(res_bad.json()["error"], "verification_failed")

        # R16 precedence: forbidden viewer without grant gets 403 before revealing readiness.
        self._login(self.reviewer)
        forbidden = self._post(f"{self.base}/query/count", {
            "snapshot_id": str(snap.pk), "definition": CHALLENGE_TEMPLATE,
        })
        self.assertEqual(forbidden.status_code, 403)
        self._login(self.owner)

        # R16 true zero on complete domain (valid criteria with zero matching labs) returns 200 suppressed.
        q_zero = self._post(f"{self.base}/query/count", {
            "snapshot_id": str(snap.pk),
            "definition": {
                "diagnosis": {"system": "SNOMED_CT", "code": "44054006"},
                "observation": {
                    "system": "LOINC", "code": "4548-4", "unit": "%",
                    "operator": ">", "value": "99.0", "relative_to": "any",
                },
            },
        })
        self.assertEqual(q_zero.status_code, 202)
        self.assertTrue(run_one(inspect_fixture))
        res_zero = self.client.get(f"{self.base}/executions/{q_zero.json()['id']}/result")
        self.assertEqual(res_zero.status_code, 200)
        self.assertEqual(res_zero.json()["status"], "suppressed")

    def test_terminology_governance_reports_tickets_floor_g17_and_calibration_g16(self):
        self.fixture.delete()
        # Owner proposes terminology package; owner cannot self-approve; reviewer approves.
        prop = self._post(f"{self.base}/terminology", {"name": "Approved v1", "rules": BUILTIN_DRAFT})
        self.assertEqual(prop.status_code, 201)
        pkg_id = prop.json()["id"]
        self.assertEqual(
            self._post(f"{self.base}/terminology/{pkg_id}/approve", {"confirm": True}).status_code, 403,
        )
        self._login(self.reviewer)
        self.assertEqual(
            self._post(f"{self.base}/terminology/{pkg_id}/approve", {"confirm": True}).status_code, 200,
        )
        self._login(self.owner)
        self.assertEqual(TerminologyPackage.objects.get(pk=pkg_id).status, "approved")

        # 15 qualifying patients
        patients = [f"P{i:02d},1980-01-01," for i in range(1, 16)]
        conditions = [f"P{i:02d},2010-01-01,44054006" for i in range(1, 16)]
        meds = [f"P{i:02d},2010-01-01,861007,Metformin" for i in range(1, 16)]
        obs = [f"P{i:02d},2010-01-05,4548-4,7.0,%" for i in range(1, 16)]
        job_id, snap = self._ingest_and_publish(_build_csvs(patients, conditions, meds, obs), term_id=pkg_id)

        # Stale expected_previous returns 409 without displacing active_snapshot.
        stale = self._post(f"{self.base}/runs/{job_id}/publish", {
            "profile": "ordinary", "expected_previous": "00000000-0000-0000-0000-000000000000",
        })
        self.assertEqual(stale.status_code, 409)
        self.assertEqual(Dataset.objects.get(pk=snap.dataset_id).active_snapshot_id, snap.pk)

        # Concepts catalog returns entries without patient counts, plus role & match_reason.
        cat = self.client.get(f"{self.base}/snapshots/{snap.pk}/concepts?domain=medication&q=met")
        self.assertEqual(cat.status_code, 200)
        self.assertTrue(len(cat.json()["items"]) >= 1)
        self.assertEqual(cat.json()["items"][0]["role"], "exposure")
        self.assertIn("match_reason", cat.json()["items"][0])

        # Validate endpoint returns canonical definition, hash, summary, and structured preview.
        val = self._post(f"{self.base}/research/validate", {"definition": CHALLENGE_TEMPLATE})
        self.assertEqual(val.status_code, 200)
        self.assertEqual(val.json()["preview"]["population"], "distinct_patients")
        self.assertTrue(val.json()["preview"]["has_exposure"])

        # Save question + create revision, execute, report, ticketed download.
        saved = self._post(f"{self.base}/research", {"name": "Challenge", "definition": CHALLENGE_TEMPLATE})
        self.assertEqual(saved.status_code, 201)
        rev_id = saved.json()["revision_id"]
        ex_res = self._post(f"{self.base}/research/{rev_id}/execute", {"snapshot_id": str(snap.pk)})
        self.assertEqual(ex_res.status_code, 202)
        exec_id = ex_res.json()["id"]
        self.assertTrue(run_one(inspect_fixture))

        # Unified runs lists both import and execution.
        runs_res = self.client.get(f"{self.base}/runs")
        self.assertEqual(runs_res.status_code, 200)
        self.assertEqual({item["type"] for item in runs_res.json()["items"]}, {"import", "execution"})

        rep_res = self._post(f"{self.base}/reports", {"execution_id": exec_id})
        self.assertEqual(rep_res.status_code, 201)
        self.assertEqual(rep_res.json()["release"]["count"], 15)
        rep_id = rep_res.json()["report_id"]

        # Issue format-bound csv ticket, verify cross-format redemption closes ticket (410).
        t_fmt = self._post(f"{self.base}/reports/{rep_id}/tickets", {"format": "csv"})
        self.assertEqual(t_fmt.status_code, 201)
        self.assertEqual(
            self._post(f"{self.base}/downloads", {"ticket": t_fmt.json()["ticket"], "format": "json"}).status_code,
            410,
        )

        # Issue and redeem single-use download ticket.
        t1 = self._post(f"{self.base}/reports/{rep_id}/tickets", {})
        self.assertEqual(t1.status_code, 201)
        other = Client()
        other.force_login(self.owner)
        session = other.session
        session["mfa_user"] = self.owner.pk
        session.save()
        stale = other.post(f"{self.base}/downloads", {"ticket": t1.json()["ticket"]},
                           content_type="application/json")
        self.assertEqual(stale.status_code, 410)
        dl1 = self._post(f"{self.base}/downloads", {"ticket": t1.json()["ticket"], "format": "csv"})
        self.assertEqual(dl1.status_code, 200)
        self.assertIn(b"15", dl1.content)
        # Second redemption fails (410).
        self.assertEqual(
            self._post(f"{self.base}/downloads", {"ticket": t1.json()["ticket"]}).status_code, 410,
        )

        # G17: Issue ticket at floor 10, raise workspace disclosure floor to 20 -> redeem & new ticket withhold 15!
        t2 = self._post(f"{self.base}/reports/{rep_id}/tickets", {}).json()["ticket"]
        self.workspace.disclosure_floor = 20
        self.workspace.save(update_fields=("disclosure_floor",))
        dl2 = self._post(f"{self.base}/downloads", {"ticket": t2})
        self.assertEqual(dl2.status_code, 200)
        self.assertEqual(dl2.json()["status"], "suppressed")
        new_after_raise = self._post(f"{self.base}/reports/{rep_id}/tickets", {})
        self.assertEqual(new_after_raise.status_code, 200)
        self.assertEqual(new_after_raise.json()["status"], "suppressed")
        self.assertEqual(self.client.get(f"{self.base}/reports/{rep_id}").json()["status"], "suppressed")

        # Expired ticket fails (410).
        t3 = DownloadTicket.objects.create(
            workspace=self.workspace, report_id=rep_id, user=self.owner,
            membership_generation=self.grant.generation,
            expires_at=timezone.now(),
        )
        self.assertEqual(self._post(f"{self.base}/downloads", {"ticket": str(t3.pk)}).status_code, 410)

        # G16 (DEC-R29): 30 fast historical executions admit synchronous interactive /query/count (200).
        self.workspace.disclosure_floor = 10
        self.workspace.save(update_fields=("disclosure_floor",))
        now = timezone.now()
        ResearchExecution.objects.bulk_create([
            ResearchExecution(
                workspace=self.workspace, snapshot=snap, revision_id=rev_id, actor=self.owner,
                membership_id=self.grant.pk, membership_generation=self.grant.generation,
                status="completed", elapsed_ms=10, completed_at=now,
            )
            for _ in range(30)
        ])
        sync_res = self._post(f"{self.base}/query/count", {
            "snapshot_id": str(snap.pk), "revision_id": rev_id,
        })
        self.assertEqual(sync_res.status_code, 200)
        self.assertEqual(sync_res.json()["count"], 15)

        result_url = f"{self.base}/executions/{exec_id}/result"
        self.assertEqual(self.client.get(result_url).status_code, 200)
        self.assertEqual(self._post(f"{self.base}/snapshots/{snap.pk}/withdraw", {"confirm": True}).status_code, 200)
        self.assertEqual(self.client.get(result_url).status_code, 409)

        # Sweep cleans expired executions/tickets cleanly.
        sweep()

    def test_one_command_folder_cli_and_reuse(self):
        fixture_package(Workspace.objects.create(name="CLI Workspace", personal=True), self.owner, self.reviewer)
        from django.db import connection

        if connection.vendor == "postgresql":
            # Hosted CLI must fail closed on PostgreSQL.
            with patch("aegis.intake_client.select_input") as read:
                code, payload = run_folder(Path(self.folder.name), inspector=inspect_fixture)
                self.assertEqual((code, payload["reason"]), (2, "hosted_cli_unavailable"))
                read.assert_not_called()
            return

        with override_settings(LOCAL=False):
            code_hosted, payload_hosted = run_folder(Path(self.folder.name), inspector=inspect_fixture)
            self.assertEqual((code_hosted, payload_hosted["reason"]), (2, "hosted_cli_unavailable"))
        with tempfile.TemporaryDirectory() as src_dir:
            folder = Path(src_dir) / "folder with spaces"
            folder.mkdir()
            patients = [f"C{i:02d},1980-01-01," for i in range(1, 13)]
            conditions = [f"C{i:02d},2010-01-01,44054006" for i in range(1, 13)]
            meds = [f"C{i:02d},2010-01-01,861007,Metformin" for i in range(1, 13)]
            obs = [f"C{i:02d},2010-01-05,4548-4,6.5,%" for i in range(1, 13)]
            for role, content in _build_csvs(patients, conditions, meds, obs).items():
                (folder / role).write_bytes(content)

            with patch("intake.management.commands.intake_check.storage_ready", return_value=True):
                code, payload = run_folder(folder, inspector=inspect_fixture)
                self.assertEqual(code, 0, payload)
                self.assertEqual(payload["status"], "approved")
                self.assertEqual(payload["count"], 12)

                # Repeat reuses published snapshot without creating a second Import.
                before_imports = Import.objects.count()
                code2, payload2 = run_folder(folder, inspector=inspect_fixture)
                self.assertEqual(code2, 0, payload2)
                self.assertEqual(payload2["count"], 12)
                self.assertEqual(Import.objects.count(), before_imports)

                # Challenge profile returns exit code 2 unavailable.
                code3, payload3 = run_folder(folder, profile="challenge", inspector=inspect_fixture)
                self.assertEqual(code3, 2)
                self.assertEqual(payload3["reason"], "certification_unavailable")

    def test_c2_scale_and_batching_over_sqlite_param_limit(self):
        # 1,200 patients (> SQLite's historical 999 bind-parameter threshold) & 4,800 events.
        patients = [f"S{i:04d},1980-01-01," for i in range(1200)]
        conditions = [f"S{i:04d},2010-01-01,44054006" for i in range(1200)]
        meds = [f"S{i:04d},2010-01-01,861007,Metformin" for i in range(1200)]
        obs = [f"S{i:04d},2010-01-05,4548-4,6.2,%" for i in range(1200)]
        _, snap = self._ingest_and_publish(_build_csvs(patients, conditions, meds, obs), name="Scale")
        t0 = time.monotonic()
        primary = evaluate_primary_sql(snap, CHALLENGE_TEMPLATE, BUILTIN_DRAFT)
        sql_ms = (time.monotonic() - t0) * 1000
        t1 = time.monotonic()
        ref = evaluate_reference_python(snap, CHALLENGE_TEMPLATE, BUILTIN_DRAFT)
        ref_ms = (time.monotonic() - t1) * 1000
        self.assertEqual(len(primary), 1200)
        self.assertEqual(primary, ref)
        self.assertLess(sql_ms, 5000)
        self.assertLess(ref_ms, 5000)

    def test_stage1_permission_matrix_grant_scoping_and_revocation_1_03_to_1_05(self):
        # Org owner without any ResearchGrant loses quality/research/export capabilities and routes.
        self.research_grant.delete()
        ws_list = self.client.get("/api/v1/workspaces").json()["items"]
        org_entry = next(item for item in ws_list if item["workspace_id"] == str(self.workspace.pk))
        self.assertNotIn("research.execute", org_entry["capabilities"])
        self.assertNotIn("quality.view", org_entry["capabilities"])
        self.assertNotIn("report.export", org_entry["capabilities"])

        patients = [f"G{i:02d},1980-01-01," for i in range(1, 13)]
        conditions = [f"G{i:02d},2010-01-01,44054006" for i in range(1, 13)]
        meds = [f"G{i:02d},2010-01-01,861007,Metformin" for i in range(1, 13)]
        obs = [f"G{i:02d},2010-01-05,4548-4,7.0,%" for i in range(1, 13)]
        files = _build_csvs(patients, conditions, meds, obs)
        job_a, snap_a = self._ingest_and_publish(files, name="Study A")
        job_b, snap_b = self._ingest_and_publish(files, name="Study B")

        self.assertEqual(self.client.get(f"{self.base}/runs/{job_a}/quality").status_code, 403)
        self.assertEqual(
            self._post(f"{self.base}/query/count", {
                "snapshot_id": str(snap_a.pk), "definition": CHALLENGE_TEMPLATE,
            }).status_code,
            403,
        )

        # Grant dataset-A-only quality to a second org owner (lacks research.execute) -> 200 on A quality, 403 on B quality & research.
        co_owner = get_user_model().objects.create_user("c2-coowner", "co@example.test", "StrongPass-12345")
        co_membership = Membership.objects.create(user=co_owner, workspace=self.workspace, role=Membership.OWNER)
        self._post(f"{self.base}/grants", {
            "membership_id": str(co_membership.pk),
            "dataset_id": str(snap_a.dataset_id),
            "can_quality": True, "can_research": False, "can_export": False,
        })
        self._login(co_owner)
        self.assertEqual(self.client.get(f"{self.base}/runs/{job_a}/quality").status_code, 200)
        self.assertEqual(self.client.get(f"{self.base}/runs/{job_b}/quality").status_code, 403)
        self.assertEqual(
            self._post(f"{self.base}/query/count", {
                "snapshot_id": str(snap_a.pk), "definition": CHALLENGE_TEMPLATE,
            }).status_code,
            403,
        )

        # Grant dataset-A-only research/export to reviewer; reviewer gets A, 403 on B; viewer lacks import/upload.
        self._login(self.owner)
        grant_res = self._post(f"{self.base}/grants", {
            "membership_id": str(self.rev_grant.pk),
            "dataset_id": str(snap_a.dataset_id),
            "can_quality": True, "can_research": True, "can_export": True,
        })
        self.assertEqual(grant_res.status_code, 201, grant_res.content)
        grant_id = grant_res.json()["id"]

        self._login(self.reviewer)
        self.assertEqual(self._post(f"{self.base}/uploads", {}).status_code, 403)
        q_a = self._post(f"{self.base}/query/count", {
            "snapshot_id": str(snap_a.pk), "definition": CHALLENGE_TEMPLATE,
        })
        self.assertEqual(q_a.status_code, 202)
        self.assertEqual(
            self._post(f"{self.base}/query/count", {
                "snapshot_id": str(snap_b.pk), "definition": CHALLENGE_TEMPLATE,
            }).status_code,
            403,
        )

        # Queue a second execution for reviewer, then revoke reviewer membership -> worker cancels execution!
        ex_queued = self._post(f"{self.base}/query/count", {
            "snapshot_id": str(snap_a.pk),
            "definition": {"diagnosis": {"system": "SNOMED_CT", "code": "44054006"}},
        })
        self.assertEqual(ex_queued.status_code, 202)
        self.assertTrue(run_one(inspect_fixture))  # completes q_a
        rep_a = self._post(f"{self.base}/reports", {"execution_id": q_a.json()["id"]})
        self.assertEqual(rep_a.status_code, 201)
        ticket_a = self._post(f"{self.base}/reports/{rep_a.json()['report_id']}/tickets", {}).json()["ticket"]

        self._login(self.owner)
        self.assertEqual(self._post(f"{self.base}/grants/{grant_id}/revoke", {"confirm": True}).status_code, 200)
        # Revoking grant immediately cancels queued execution; also test worker-boundary check directly.
        self.assertEqual(ResearchExecution.objects.get(pk=ex_queued.json()["id"]).status, "cancelled")
        self.assertEqual(self.client.delete(f"{self.base}/members/{self.rev_grant.pk}").status_code, 200)

        # Worker must also cancel a queued execution if grant was revoked directly before claim.
        new_rev = Membership.objects.create(user=self.reviewer, workspace=self.workspace, role=Membership.VIEWER)
        race_grant = ResearchGrant.objects.create(
            workspace=self.workspace, membership=new_rev, user=self.reviewer,
            can_quality=True, can_research=True, can_export=True, granted_by=self.owner,
        )
        self._login(self.reviewer)
        ex_race = self._post(f"{self.base}/query/count", {
            "snapshot_id": str(snap_a.pk),
            "definition": {"diagnosis": {"system": "SNOMED_CT", "code": "44054006"}},
        })
        self.assertEqual(ex_race.status_code, 202)
        ResearchGrant.objects.filter(pk=race_grant.pk).update(revoked=True)
        self.assertTrue(run_one(inspect_fixture))
        self.assertEqual(ResearchExecution.objects.get(pk=ex_race.json()["id"]).status, "cancelled")

        # Re-granting reviewer with new membership generation does NOT revive old ticket!
        ResearchGrant.objects.create(
            workspace=self.workspace, membership=new_rev, user=self.reviewer,
            can_quality=True, can_research=True, can_export=True, granted_by=self.owner,
        )
        self.assertEqual(self.client.post(f"{self.base}/downloads", json.dumps({"ticket": ticket_a}),
                                          content_type="application/json").status_code, 410)

    def test_stage1_terminology_governance_and_disclosure_history_1_06_to_1_11(self):
        self.fixture.delete()
        patients = [f"H{i:02d},1980-01-01," for i in range(1, 13)]
        conditions = [f"H{i:02d},2010-01-01,44054006" for i in range(1, 13)]
        meds = [f"H{i:02d},2010-01-01,861007,Metformin" for i in range(1, 13)]
        obs = [f"H{i:02d},2010-01-05,4548-4,7.0,%" for i in range(1, 13)]
        files = _build_csvs(patients, conditions, meds, obs)

        # Without pinned AEGIS_TERMINOLOGY or approved package -> publish refuses 422 terminology_approval_required.
        with override_settings(AEGIS_TERMINOLOGY="", AEGIS_TERMINOLOGY_SHA256=""):
            res = self._post(f"{self.base}/uploads", {
                "name": "Unapproved Check", "source": "synthetic fixture", "purpose": "c2 test",
                "synthetic": True, "profile": "coherent_csv",
                "files": {r: {"size": len(b), "sha256": sha256(b).hexdigest()} for r, b in files.items()},
            })
            job_id = res.json()["id"]
            upath = f"{self.base}/uploads/{job_id}"
            for role, content in files.items():
                tok = self._post(upath + "/parts/authorize", {
                    "role": role, "number": 1, "sha256": sha256(content).hexdigest(),
                }).json()["authorization"]
                self.client.put(upath + "/parts", content, content_type="application/octet-stream",
                                HTTP_UPLOAD_AUTHORIZATION=tok)
            self._post(upath + "/complete", {})
            run_one(inspect_fixture)
            unapproved = self._post(f"{self.base}/runs/{job_id}/publish", {"profile": "ordinary"})
            self.assertEqual(unapproved.status_code, 422)
            self.assertEqual(unapproved.json()["error"], "terminology_approval_required")

            # Approved package that is then revoked or expired also fails closed!
            prop = self._post(f"{self.base}/terminology", {"name": "Revocable v1", "rules": BUILTIN_DRAFT})
            pkg_id = prop.json()["id"]
            self._login(self.reviewer)
            self.assertEqual(
                self._post(f"{self.base}/terminology/{pkg_id}/approve", {"confirm": True}).status_code, 200,
            )
            self.assertEqual(
                self._post(f"{self.base}/terminology/{pkg_id}/revoke", {"confirm": True}).status_code, 200,
            )
            self._login(self.owner)
            revoked_pub = self._post(f"{self.base}/runs/{job_id}/publish", {
                "profile": "ordinary", "terminology_id": pkg_id,
            })
            self.assertEqual(revoked_pub.status_code, 422)

            # Expired approved package fails closed.
            prop2 = self._post(f"{self.base}/terminology", {
                "name": "Expiring v2", "rules": {**BUILTIN_DRAFT, "version": "challenge-terms-v2-exp"},
            })
            self.assertEqual(prop2.status_code, 201, prop2.content)
            pkg2_id = prop2.json()["id"]
            self._login(self.reviewer)
            self.assertEqual(
                self._post(f"{self.base}/terminology/{pkg2_id}/approve", {"confirm": True}).status_code, 200,
            )
            TerminologyPackage.objects.filter(pk=pkg2_id).update(expires_at=timezone.now() - timedelta(minutes=1))
            self._login(self.owner)
            expired_pub = self._post(f"{self.base}/runs/{job_id}/publish", {
                "profile": "ordinary", "terminology_id": pkg2_id,
            })
            self.assertEqual(expired_pub.status_code, 422)

        # R15 & 1.10/1.11: Two copies with identical source manifest link disclosure history across datasets,
        # and corrupted/missing prior release history fails closed (503 disclosure_history_unavailable).
        # Use a new, independently approved release. Never resurrect the revoked version.
        fresh = {**BUILTIN_DRAFT, "version": "test-release-3"}
        TerminologyPackage.objects.create(
            workspace=self.workspace, proposed_by=self.owner, approved_by=self.reviewer,
            status="approved", approved_at=timezone.now(), name="renewed", version=fresh["version"],
            rules=fresh, digest=package_digest(fresh),
        )
        unpinned = override_settings(AEGIS_TERMINOLOGY="", AEGIS_TERMINOLOGY_SHA256="")
        unpinned.enable()
        self.addCleanup(unpinned.disable)
        _, snap1 = self._ingest_and_publish(files, name="Copy 1")
        _, snap2 = self._ingest_and_publish(files, name="Copy 2")
        self.assertEqual(snap1.status, "published")
        self.assertEqual(snap2.status, "published")

        q1 = self._post(f"{self.base}/query/count", {
            "snapshot_id": str(snap1.pk),
            "definition": {"diagnosis": {"system": "SNOMED_CT", "code": "44054006"}},
        })
        self.assertTrue(run_one(inspect_fixture))
        r1 = self.client.get(f"{self.base}/executions/{q1.json()['id']}/result")
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(r1.json()["count"], 12)
        self.assertEqual(Dataset.objects.get(pk=snap1.dataset_id).history_generation, 2)

        # Second dataset with identical source checks prior ReleaseDecision via matching source_digest;
        # querying exact same 12 patients is approved, deleting history fails closed (503).
        q2 = self._post(f"{self.base}/query/count", {
            "snapshot_id": str(snap2.pk),
            "definition": {"exposure": {"ingredient": "metformin", "occurrence": "first_recorded"}},
        })
        self.assertTrue(run_one(inspect_fixture))
        r2 = self.client.get(f"{self.base}/executions/{q2.json()['id']}/result")
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(r2.json()["status"], "approved")
        d1 = ReleaseDecision.objects.get(execution_id=q1.json()["id"]).source_digest
        d2 = ReleaseDecision.objects.get(execution_id=q2.json()["id"]).source_digest
        self.assertEqual(d1, d2)

        ReleaseDecision.objects.filter(source_digest=d2).delete()
        q3 = self._post(f"{self.base}/query/count", {
            "snapshot_id": str(snap2.pk),
            "definition": CHALLENGE_TEMPLATE,
        })
        self.assertTrue(run_one(inspect_fixture))
        r3 = self.client.get(f"{self.base}/executions/{q3.json()['id']}/result")
        self.assertEqual(r3.status_code, 503)
        self.assertEqual(r3.json()["error"], "disclosure_history_unavailable")

    def test_independent_raw_csv_verification_1_09(self):
        """Independently parse raw CSVs without pipeline helpers and verify R01-R16 member sets."""
        import calendar
        import csv
        from datetime import date
        from decimal import Decimal
        import hmac
        from django.conf import settings
        from aegis.research import validate_definition

        patients = [
            "Q01,1990-05-10,",  # R01: exact 18th birthday
            "Q02,1980-01-01,",  # R03 + R05: diag after exp, 5.700000000000000001
            "Q03,1985-01-01,",  # R07: written date across UTC midnight
            "Q04,1980-01-01,",  # R09 + R10: combo drug + duplicates -> 1 person
            "Q05,1992-02-29,",  # R13: leap birth turns 18 on 2010-03-01
            "Q06,1980-01-01,",  # R12: day 1 exact
            "Q07,1980-01-01,",  # R12: day 90 exact
            "E1,1990-01-01,",   # R02: first exp at 17, refill at 19
            "E2,1980-01-01,",   # R06/R12: same-day day 0
            "E3,1980-01-01,",   # R12: day 91 out of window
            "E4,1980-01-01,",   # R08: high pre-exp lab + 5.70 post-exp
            "E5,1992-02-29,",   # R13: exposed 2010-02-28 (age 17)
            "E6,1980-01-01,",   # R04: wrong diag + lisinopril
        ]
        conditions = [
            "Q01,2008-05-01,44054006",
            "Q02,2015-01-01,44054006",
            "Q03,2009-01-01,44054006",
            "Q04,2009-01-01,44054006",
            "Q04,2012-01-01,44054006",
            "Q05,2010-01-01,44054006",
            "Q06,2010-01-01,44054006",
            "Q07,2010-01-01,44054006",
            "E1,2005-01-01,44054006",
            "E2,2009-01-01,44054006",
            "E3,2010-01-01,44054006",
            "E4,2009-01-01,44054006",
            "E5,2009-01-01,44054006",
            "E6,2009-01-01,99999999",
        ]
        medications = [
            "Q01,2008-05-10,861007,Metformin",
            "Q02,2010-01-01,861010,Metformin",
            "Q03,2010-05-11,861004,Metformin",
            "Q04,2010-01-01,861819,Metformin/Sitagliptin",
            "Q04,2011-01-01,861007,Metformin",
            "Q05,2010-03-01,860975,Metformin ER",
            "Q06,2010-01-01,860981,Metformin",
            "Q07,2010-01-01,860981,Metformin",
            "E1,2007-06-01,861007,Metformin",
            "E1,2009-06-01,861007,Metformin",
            "E2,2010-05-10T08:00:00,861007,Metformin",
            "E3,2010-01-01,861007,Metformin",
            "E4,2010-05-10,861007,Metformin",
            "E5,2010-02-28,861007,Metformin",
            "E6,2010-01-01,314076,Lisinopril",
        ]
        observations = [
            "Q01,2008-05-11,4548-4,5.71,%",
            "Q02,2010-01-02,4548-4,5.700000000000000001,%",
            "Q03,2010-05-12T23:45:00-05:00,4548-4,6.1,%",
            "Q04,2010-01-05,4548-4,7.0,%",
            "Q04,2010-02-05,4548-4,8.0,%",
            "Q05,2010-03-02,4548-4,5.8,%",
            "Q06,2010-01-02,4548-4,6.0,%",   # day 1
            "Q07,2010-04-01,4548-4,6.0,%",   # day 90
            "E1,2009-07-01,4548-4,8.0,%",
            "E2,2010-05-10T19:00:00,4548-4,7.5,%",
            "E3,2010-04-02,4548-4,8.0,%",    # day 91
            "E4,2010-05-01,4548-4,8.5,%",
            "E4,2010-05-20,4548-4,5.70,%",
            "E5,2010-03-05,4548-4,7.2,%",
            "E6,2010-01-05,4548-4,7.2,%",
        ]
        files = _build_csvs(patients, conditions, medications, observations)

        # Independent oracle directly over raw CSV text without pipeline helpers.
        met_codes = {"861007", "861010", "861004", "860975", "860981", "861819"}
        births = {r["ID"]: date.fromisoformat(r["BIRTHDATE"][:10])
                  for r in csv.DictReader(files["patients.csv"].decode().splitlines())}
        diag_ids = {r["PATIENT"] for r in csv.DictReader(files["conditions.csv"].decode().splitlines())
                    if r["CODE"] == "44054006"}
        first_met = {}
        for r in csv.DictReader(files["medications.csv"].decode().splitlines()):
            if r["CODE"] in met_codes:
                d = date.fromisoformat(r["START"][:10])
                if r["PATIENT"] not in first_met or d < first_met[r["PATIENT"]]:
                    first_met[r["PATIENT"]] = d
        obs_by_pat = {}
        for r in csv.DictReader(files["observations.csv"].decode().splitlines()):
            if r["CODE"] == "4548-4" and r["UNITS"] == "%":
                obs_by_pat.setdefault(r["PATIENT"], []).append((date.fromisoformat(r["DATE"][:10]), Decimal(r["VALUE"])))

        def turn_18(b: date) -> date:
            y = b.year + 18
            if b.month == 2 and b.day == 29 and not calendar.isleap(y):
                return date(y, 3, 1)
            return date(y, b.month, b.day)

        expected_raw = set()
        for pid, bday in births.items():
            exp_date = first_met.get(pid)
            if pid not in diag_ids or not exp_date or exp_date < turn_18(bday):
                continue
            if any(Decimal("5.7") < val and 1 <= (od - exp_date).days <= 90 for od, val in obs_by_pat.get(pid, ())):
                expected_raw.add(pid)
        self.assertEqual(expected_raw, {f"Q{i:02d}" for i in range(1, 8)})

        _, snap = self._ingest_and_publish(files, name="Oracle Suite")
        scope = (str(snap.workspace_id), str(snap.dataset_id))
        seed = hmac.digest(settings.LINKAGE_KEY.encode(), json.dumps(["person-v1", *scope]).encode(), "sha256")
        expected_pseudonyms = {hmac.digest(seed, pid.encode(), "sha256") for pid in expected_raw}

        defn, _, _ = validate_definition({
            "population": "distinct_patients",
            "diagnosis": {"system": "SNOMED_CT", "code": "44054006", "timing": "any"},
            "exposure": {"ingredient": "metformin", "occurrence": "first_recorded"},
            "age": {"at": "exposure", "min_years": 18},
            "observation": {
                "system": "LOINC", "code": "4548-4", "unit": "%",
                "operator": ">", "value": "5.7", "relative_to": "exposure",
                "min_days": 1, "max_days": 90, "min_events": 1,
            },
        })
        self.assertEqual(evaluate_primary_sql(snap, defn, BUILTIN_DRAFT), expected_pseudonyms)
        self.assertEqual(evaluate_reference_python(snap, defn, BUILTIN_DRAFT), expected_pseudonyms)

        # R16 true zero -> empty set in both evaluators
        zero_def, _, _ = validate_definition({
            "population": "distinct_patients",
            "diagnosis": {"system": "SNOMED_CT", "code": "44054006", "timing": "any"},
            "observation": {
                "system": "LOINC", "code": "4548-4", "unit": "%",
                "operator": ">", "value": "99.0", "relative_to": "any",
            },
        })
        self.assertEqual(evaluate_primary_sql(snap, zero_def, BUILTIN_DRAFT), set())
        self.assertEqual(evaluate_reference_python(snap, zero_def, BUILTIN_DRAFT), set())

    def test_stage2_correction_explanations_baseline_and_archive_lifecycle(self):
        from aegis.quality import explain_failure

        # 2.04: Local failure explanations cover safe Q01-Q03 codes with no model calls or raw data.
        exp = explain_failure("headers", "blocked")
        self.assertEqual(exp["stage"], "structure")
        self.assertIn("headers", exp["summary"].lower())
        self.assertEqual(explain_failure("", "review_required")["stage"], "quality")

        # 2.01: Upload a correction into the same dataset (dataset_id) and verify one lineage.
        patients = [f"L{i:02d},1980-01-01," for i in range(1, 13)]
        conditions = [f"L{i:02d},2010-01-01,44054006" for i in range(1, 13)]
        meds = [f"L{i:02d},2010-01-01,861007,Metformin" for i in range(1, 13)]
        obs = [f"L{i:02d},2010-01-05,4548-4,7.0,%" for i in range(1, 13)]
        files = _build_csvs(patients, conditions, meds, obs)
        job1, snap1 = self._ingest_and_publish(files, name="Lineage Study")
        ds_id = str(snap1.dataset_id)

        corr = self._post(f"{self.base}/uploads", {
            "dataset_id": ds_id, "source": "synthetic correction", "purpose": "stage 2 test",
            "synthetic": True, "profile": "coherent_csv",
            "files": {r: {"size": len(b), "sha256": sha256(b).hexdigest()} for r, b in files.items()},
        })
        self.assertEqual(corr.status_code, 201, corr.content)
        self.assertEqual(corr.json()["dataset_id"], ds_id)
        job2 = corr.json()["id"]
        upath = f"{self.base}/uploads/{job2}"
        for role, content in files.items():
            tok = self._post(upath + "/parts/authorize", {
                "role": role, "number": 1, "sha256": sha256(content).hexdigest(),
            }).json()["authorization"]
            self.assertEqual(self.client.put(
                upath + "/parts", content, content_type="application/octet-stream",
                HTTP_UPLOAD_AUTHORIZATION=tok,
            ).status_code, 200)
        self.assertEqual(self._post(upath + "/complete", {}).status_code, 202)
        self.assertTrue(run_one(inspect_fixture))

        # 2.05: Quality returns local explanation & independent baseline flag (owner cannot self-approve).
        q_owner = self.client.get(f"{self.base}/runs/{job2}/quality").json()
        self.assertFalse(q_owner["can_approve_baseline"])
        self.assertIn("explanation", q_owner)
        self._login(self.reviewer)
        q_rev = self.client.get(f"{self.base}/runs/{job2}/quality").json()
        self.assertTrue(q_rev["can_approve_baseline"])
        self.assertEqual(self._post(f"{self.base}/runs/{job2}/baseline", {"confirm": True}).status_code, 200)
        self._login(self.owner)

        # 2.06: Reversible archive blocks new uploads/publish; restore re-enables them.
        self.assertEqual(self._post(f"{self.base}/datasets/{ds_id}/archive", {"confirm": True}).status_code, 200)
        self.assertTrue(self.client.get(f"{self.base}/datasets/{ds_id}").json()["archived"])
        self.assertEqual(self._post(f"{self.base}/uploads", {
            "dataset_id": ds_id, "source": "blocked", "purpose": "stage 2 test",
            "synthetic": True, "profile": "coherent_csv",
            "files": {r: {"size": len(b), "sha256": sha256(b).hexdigest()} for r, b in files.items()},
        }).status_code, 409)
        self.assertEqual(self._post(f"{self.base}/runs/{job2}/publish", {"profile": "ordinary"}).status_code, 409)
        self.assertEqual(self._post(f"{self.base}/datasets/{ds_id}/restore", {"confirm": True}).status_code, 200)
        self.assertFalse(self.client.get(f"{self.base}/datasets/{ds_id}").json()["archived"])
        self.assertEqual(self._post(f"{self.base}/runs/{job2}/publish", {"profile": "ordinary"}).status_code, 202)

    def test_stage3_round_robin_dispatch_fairness(self):
        from . import worker

        order = []
        def fake_claim():
            order.append("import")
            return object()

        def fake_import(_job, _inspector):
            return True

        def fake_pub():
            order.append("publish")
            return True

        def fake_exec():
            order.append("research")
            return True

        worker._DISPATCH_TURN = 0
        with (
            patch.object(worker, "claim", side_effect=fake_claim),
            patch.object(worker, "_run_import_job", side_effect=fake_import),
            patch.object(worker, "_run_snapshot_publish", side_effect=fake_pub),
            patch.object(worker, "_run_research_execution", side_effect=fake_exec),
        ):
            self.assertTrue(worker.run_one(inspect_fixture))
            self.assertTrue(worker.run_one(inspect_fixture))
            self.assertTrue(worker.run_one(inspect_fixture))
        self.assertEqual(order, ["import", "publish", "research"])

    def test_stage4_last_owner_and_stage5_readiness(self):
        # 4.02: Removing the sole active owner fails with 409 last_owner.
        self.assertEqual(self.client.delete(f"{self.base}/members/{self.grant.pk}").status_code, 409)
        self.assertTrue(Membership.objects.filter(pk=self.grant.pk).exists())

        # 5.02: Liveness stays simple; readiness checks DB + storage and fails closed (503).
        h = self.client.get("/api/v1/health")
        self.assertEqual((h.status_code, h.json()), (200, {"status": "alive"}))
        with (
            patch("intake.management.commands.intake_check.database_ready", return_value=True),
            patch("intake.management.commands.intake_check.storage_ready", return_value=True),
        ):
            r_ok = self.client.get("/api/v1/ready")
            self.assertEqual((r_ok.status_code, r_ok.json()), (200, {"status": "ready"}))
        with patch("intake.management.commands.intake_check.storage_ready", return_value=False):
            r_bad = self.client.get("/api/v1/ready")
            self.assertEqual((r_bad.status_code, r_bad.json()), (503, {"status": "unavailable"}))
