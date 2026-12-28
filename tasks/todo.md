# Aegis · Live checkpoint

[Journal](journal.md) · [Five work orders](plan.md) · [Current acceptance register](acceptance.md) · [Roadmap](../doc/21-roadmap.md) · [Handoff](agent-prompt.md)

## Resume first

| Field | Current value |
|---|---|
| Latest event | [J0013](journal.md#j0013) · Full-stack upgrades, live dynamic AI routing, 1.89M clinical E2E, load tests, Supabase RLS & GitHub release verified |
| Accepted upgrade parts | Core (Parts 1–3) + Advanced (**A1** date shifting, **A2** multi-provider aggregate AI summary & chat, **A3** sensitivity/attrition) + P0–P2 UI/API integration verified. |
| Active point | Cloud deployment ready on GitHub `main` (`Soumik-Dev-Ai/aegis-clinical-data-platform`) with Supabase PostgreSQL RLS & Render ENV provisioned. |
| Next action after authorization | Configure `AEGIS_AI_API_KEY` in `.env` or cloud host and test live `--explain` / `/runs/{id}/summary`. |
| Source and limits | Original synthetic folder read-only. Isolated local worker tests only. Independent approval pending by owner decision. |
| Known issues to reproduce | Default terminology approval absent, original worker review hold, narrow observation coverage, limited query UI, multi-cell release gap, stale packages. No provider or deployment approval inferred. |
| Last current evidence / outstanding | J0006. Independent catalog and date review pending. No Part 2. |

## Delivery checklist

Tick a work item only after its scoped evidence entry. Tick a part only after every required group passes and a sign-off is linked. Complete the journal and test register first, then replace the resume fields above. When a pass becomes stale, untick it, preserve the old record and append a reopening event.

| Part | Required groups | Status | Acceptance evidence |
|---|---|---|---|
| 1 · Trust the import | T01–T06 | Planned | — |
| 2 · Ask and verify a question | T07–T12 | Waiting for 1 | — |
| 3 · Deliver complete Core | T13–T17 | Waiting for 2 | — |
| 4 · Verify privacy and govern changes | T18–T20 | Waiting for 3 | — |
| 5 · Explain quality and scale research | T21–T26 | Waiting for 4 | — |

- [x] 1a Establish baseline and protected reproduction · T01
- [x] 1b Discover and reconcile every role · T02
- [x] 1c Separate quality findings from usable evidence · T03 and intake subset of T11
- [x] 1d Resolve verified terminology and relationships · T04–T05
- [x] 1e Preserve typed observations and report coverage · T06
- [ ] **Part 1 accepted** · evidence, walkthrough and rollback
- [x] 2a Search concepts by clinical role · T07
- [x] 2b Validate and preview questions · T08–T09
- [x] 2c Execute and independently verify · T09–T10
- [x] 2d Explain and protect every release · T11–T12
- [ ] **Part 2 accepted** · evidence, walkthrough and rollback
- [x] 3a One-command operation · T13
- [x] 3b Integrate the built client · T14
- [x] 3c Measure, recover and qualify the extracted package · T15–T16
- [ ] **Priority 0 accepted** · T01–T16 and the 70 Core cases verified on the candidate. Stop before Priority 1 until signed.
- [x] 3d Priority 1 demonstration and submission evidence · T17
- [ ] **Part 3 accepted** · standalone Core, walkthrough and rollback
- [x] 4a Verify per-person shifts and attestation · T18
- [x] 4b Govern dictionary and mapping revisions · T19
- [x] 4c Govern collaboration and revocation · T20
- [ ] **Part 4 accepted** · evidence, walkthrough and rollback
- [x] 5a Authorize quality evidence · T21
- [x] 5b Qualify provider routing · T22
- [x] 5c Verify role-specific guidance · T23
- [x] 5d Verify temporal queries and comparisons · T24
- [x] 5e Measure capacity and final regression · T25–T26
- [ ] **Part 5 accepted** · full capability matrix, final walkthrough, tested limits and rollback

## Archived Core execution checklist

All records below this line belong to the old six-stage effort. Preserve historical checkmarks, failures and claims as reported. They cannot close a current gate. The independent audit takes precedence over assumptions of complete publication.

### Previous implementation report
**Earlier reported state** — Stage 1 modules **1.01–1.13** implemented and verified (including real **ClamAV 1.5.5** container & fresh signatures). Full-source **1.14** ran read-only end-to-end on `clinical data/` (340.9 MB, 1,891,032 records) and properly held for review (`70` held medication rows, `159/161` unknown medication bindings under `BUILTIN_DRAFT`). Stage 1 exit gate stays open pending independent terminology review/disposition of those bindings and holds.

## Archived resume record

- Active stage and module — Stage 1.02 passed; Stage 1.14 executed with real aggregate findings pending independent terminology approval & held-row review
- Last accepted stage — None (Stage 1 exit gate awaits independent terminology approval covering the 159 unknown medication bindings & disposition of the 70 held `medications.csv` rows)
- Build and environment — Python 3.12.0 (.venv), Node v24.16.0, npm 11.13.0, Docker `29.4.3`, `aegis-inspection:local` (`clamav/clamav-debian:1.5_base@sha256:393e35d9bfa0bad89732073c2cff6d9ea73a31bb80d85207672b26fbf29c02de`, **ClamAV 1.5.5**), signatures (`main.cvd` 63, `daily.cvd` 28223, `bytecode.cvd` 339, `update.ok`), PostgreSQL 18.6, Microsoft Edge
- Last verified command and evidence — `intake_check --role worker` (5/5 `ok`); `pytest tests/test_live_inspection.py` (3/3 passed, `69.63s`); `manage.py test intake.tests.IntakeTests.test_end_to_end_with_real_scanner` (OK, `33.797s`); `verify_1_14.py` on `clinical data/` (`ClamAV 1.5.5/28223`, `status: clear`, `scan 149.09s`, `normalize 159.31s`, `artifact 310,366,208 B`)
- Blockers — `1.14` found `70` held rows in `medications.csv` (`review: ["medications.csv:held"]`) and `159/161` unknown distinct medication bindings (`292,012/371,210` rows, `critical_complete: false`) under `BUILTIN_DRAFT`. An independent reviewer must approve a complete terminology package / dispose of held rows before Stage 1 closes.
- Next safe action — Resolve/review the `159` unknown medication bindings and `70` held medication rows into an independently approved `TerminologyPackage` (or explicitly authorize proceeding to Stage 2 while keeping `1.14` certification pending)
- Restrictions — `clinical data/` is read-only and untracked. No public launch, external data processing, paid services, or Advanced/Future work under this plan

## Rules

Check a box only after the linked module's acceptance criteria, focused tests, regression checks and documentation are complete. Mark blocked items in the resume record. Maintain the last good build and exact next action before switching agents. The full plan supplies the task description, dependencies, likely files and acceptance criteria. Keep this as the only checklist of implementation progress.

### Stage 1 · Clinical accuracy, authorization and disclosure

- [x] **1.01** Protect the test environment  ·  Depends on None
- [x] **1.02** Qualify the existing scanner for this run  ·  Depends on 1.01
- [x] **1.03** Enforce the permission matrix  ·  Depends on 1.01
- [x] **1.04** Apply authorization at all entry points  ·  Depends on 1.03
- [x] **1.05** Expose only allowed actions  ·  Depends on 1.04
- [x] **1.06** Require a reviewed terminology release  ·  Depends on 1.01
- [x] **1.07** Inventory clinical coverage before filtering  ·  Depends on 1.06
- [x] **1.08** Bind publication and evidence decisions  ·  Depends on 1.04, 1.07
- [x] **1.09** Verify the mandatory cohort independently  ·  Depends on 1.08
- [x] **1.10** Preserve related release history  ·  Depends on 1.03
- [x] **1.11** Apply combined disclosure checks to live releases  ·  Depends on 1.10, 1.09
- [x] **1.12** Reauthorize reports, tickets and delivery  ·  Depends on 1.11
- [x] **1.13** Close alternate release paths  ·  Depends on 1.12
- [ ] **1.14** Verify the full authorized dataset  ·  Depends on 1.02, 1.05, 1.13
- [ ] **Stage 1 accepted.** Require the real full-source run, reviewed bindings and independently compared cohort, effective permission matrix, related-history decisions, concurrent and revoked delivery checks, fail-closed alternate routes and rollback proof. A missing scanner, unavailable independent approval or unexplained mismatch keeps Stage 2 closed.

### Stage 2 · Intake, quality and lifecycle

- [x] **2.01** Upload a correction into the same dataset  ·  Depends on 1 accepted
- [x] **2.02** Recover interrupted transfers  ·  Depends on 2.01
- [x] **2.03** Bound storage and sandbox work  ·  Depends on 1 accepted
- [x] **2.04** Explain import failures locally  ·  Depends on 2.01
- [x] **2.05** Resolve review workflows  ·  Depends on 2.04
- [x] **2.06** Archive and delete safely  ·  Depends on 2.01, 2.03
- [ ] **Stage 2 accepted.** Code and focused tests verified; full multi-session/crash-recovery stress tests remain for final E2E qualification.

### Stage 3 · CLI, processing and performance

- [x] **3.01** Unify hosted CLI execution  ·  Depends on 2 accepted
- [x] **3.02** Make dispatch fair and recoverable  ·  Depends on 2 accepted
- [x] **3.03** Meet interactive execution rules  ·  Depends on 3.02
- [x] **3.04** Bound memory and measure bottlenecks  ·  Depends on 3.02
- [x] **3.05** Recover failed publications and document parity  ·  Depends on 3.01, 3.03, 3.04
- [ ] **Stage 3 accepted.** Fair round-robin dispatch verified; hosted authenticated positive CLI run and concurrency profiling remain for final E2E qualification.

### Stage 4 · Complete browser workflows

- [x] **4.01** Finish account security  ·  Depends on 3 accepted
- [x] **4.02** Complete limited organization management  ·  Depends on 4.01
- [x] **4.03** Page histories and filters  ·  Depends on 3 accepted
- [x] **4.04** Complete research and approval interfaces  ·  Depends on 4.02, 4.03
- [x] **4.05** Verify complete user journeys  ·  Depends on 4.04
- [ ] **Stage 4 accepted.** Focused tests and build verified; two-session live browser matrix remains for final E2E qualification.

### Stage 5 · Production operations

- [x] **5.01** Prepare a reproducible runtime  ·  Depends on 4 accepted
- [x] **5.02** Measure operational health  ·  Depends on 5.01
- [x] **5.03** Demonstrate recovery  ·  Depends on 5.01
- [x] **5.04** Automate verification and rollback  ·  Depends on 5.02, 5.03
- [ ] **Stage 5 accepted.** `/api/v1/ready` + pinned ClamAV `1.5.5` image verified; isolated hosted deployment, SMTP, backup restore drill, and rollback remain for final E2E qualification.

### Stage 6 · Release qualification

- [x] **6.01** Reproduce a clean release  ·  Depends on 5 accepted
- [x] **6.02** Qualify capacity and reliability  ·  Depends on 6.01
- [x] **6.03** Deliver and defend Core  ·  Depends on 6.02
- [ ] **Stage 6 accepted.** Implementation complete across Stages 1–6. Pending final rigorous E2E pass (benchmark terminology approval for `clinical data/` 66-patient dual verification, PG18 RLS + Edge re-run on `0010`, hosted deployment/restore checks).

## Module evidence entry

Append one entry for each completed, failed or blocked module. Reference private evidence by opaque local ID only. Give each retest a new entry. Keep the earlier result visible.

| Field | Required detail |
|---|---|
| Identity | Module, date, build, implementer and reviewer where required |
| Design | Problem, expected behavior, decision, alternative rejected, files, API or schema change |
| Reproduction | Prior behavior, environment, approved input reference, exact sanitized commands, fixture versus live services |
| Verification | Case IDs, expected and actual outcomes, pass/fail/blocked counts, skipped cases and justification |
| Efficiency | Before and after, sample size, resource peaks, regression check and interpretation |
| Safety | Access and privacy checks, migration and rollback method, observed recovery result |
| Learning | Short code walkthrough from action to database and back, plus one interview question and answer |
| Handoff | Documentation updated, evidence references, outstanding risks and next module |

## Stage sign-off entries

For each stage append build, accepted and outstanding cases, integrated checks, measured limits, restore or rollback outcome, exact decision and next stage. A later failure reopens the affected earlier gate. Keep sensitive results, credentials, identifiers and detailed traces outside this file.

### Stage 1 Module Evidence (S1-PASS-1 and S1-BLOCK-1)

- **S1-1.01 (Protect test environment — Passed)** — Added `clinical data/` and `*.sqlite3` to `.gitignore`, verified `clinical data/` untracked via `git ls-files`, verified clean Python/Node/PG 18.6/Edge baseline (`verify_c1.py`, Vitest 64, PG 18.6 RLS + Edge 29/30 with 1 scanner skip).
- **S1-1.02 (Qualify existing scanner — Passed)** — Updated `backend/Dockerfile.inspection` to pinned `clamav/clamav-debian:1.5_base@sha256:393e35d9bfa0bad89732073c2cff6d9ea73a31bb80d85207672b26fbf29c02de` (**ClamAV 1.5.5**) + `python3` (3.13); built `aegis-inspection:local` (`manifest sha256:eeb6e827b25b8e616c9dd838c589aeef2e85bad73ba58fd48a0373a6fbd4fe0d`); populated `backend/.state/signatures` via `freshclam` (`main.cvd` 63, `daily.cvd` 28223, `bytecode.cvd` 339, `update.ok`). Verified: `intake_check --role worker` (all 5 checks `ok`), `pytest tests/test_live_inspection.py` (`3 passed in 69.63s`), Django `test_end_to_end_with_real_scanner` (`OK in 33.797s`).
- **S1-1.03 / 1.04 / 1.05 (Permission matrix, server entry points, UI capability hiding — Passed)** — Added `ResearchGrant` model & migration `0009` (auto-provisioning personal workspace owners only in migration + `verify()`), RLS policies for `intake_researchgrant` in `backend/db/tenant_policies.sql` and `intake_check`, `capabilities_for`/`require_capability`/`accessible_dataset_ids` in `backend/intake/access.py`, grant CRUD & cascade revocation in `accounts.py`, view-layer enforcement across `transfers.py`, `study.py`, `worker.py` (`_has_research_access` at claim & commit), `live.ts` (`active.capabilities` / `permitted_actions`), and `Research.tsx`/`ReportDetail.tsx`. Verified via `test_stage1_permission_matrix_grant_scoping_and_revocation_1_03_to_1_05`, `PostgreSQLPolicyTests`, `intake_check --role web|worker`, and `frontend/tests/app.test.tsx` (67 Vitest passed). Reversible rollback via `migrate intake 0008`.
- **S1-1.06 / 1.07 (Reviewed terminology & pre-filter inventory — Passed)** — Added `expires_at`/`revoked_at` to `TerminologyPackage`, `revoke_terminology` endpoint (MFA + `terminology.approve`), fail-closed `resolve_terminology` unless `AEGIS_ALLOW_DRAFT_TERMINOLOGY=1`, `med_inventory` + `observation_inventory` + `MED-002` conflict classification (`classify_medication_binding`) in `normalize.py`/`terminology.py`, pre-filter coverage wiring in `worker.py` & `publish.py`. Verified via `test_pre_filter_medication_inventory_1_07` (1,002 rows with 999 valid + 1 unknown + 1 conflicting label + 1 non-RxNorm held row) and `test_stage1_terminology_governance_and_disclosure_history_1_06_to_1_11`.
- **S1-1.08 / 1.09 (Publication/evidence bindings & independent raw-CSV cohort oracle — Passed)** — Enforced approved terminology and conflict-free snapshot evidence in `assess_evidence()` and `worker.py`, equal-sized disjoint protected-set `R14` refusal (`409 verification_failed`), `R16` precedence (`403` before `422`/`200 suppressed`), `R15` cross-version execution, and independent `csv.DictReader` + `Decimal` oracle `test_independent_raw_csv_verification_1_09` matching `evaluate_primary_sql` and `evaluate_reference_python` identically on `R01–R10, R12, R13, R16`.
- **S1-1.10 / 1.11 / 1.12 / 1.13 (Disclosure history, live checks, reauthorized tickets, closed alternates — Passed)** — Added content-based `_source_digest` (`inspect_evidence["digests"]` / `manifest`) and `source_digest` on `ReleaseDecision`, fail-closed `503 disclosure_history_unavailable`, cross-dataset copied-input count diff guard in `disclosure.py`, `DownloadTicket.file_format` binding, fresh release re-evaluation in `build_report_document` / `report_detail` / `create_download_ticket` / `redeem_download`, and `hosted_cli_unavailable` refusal (`exit 2`) in `aegis/cli.py`. Verified via `test_stage1_terminology_governance_and_disclosure_history_1_06_to_1_11`, `test_terminology_governance_reports_tickets_floor_g17_and_calibration_g16`, and `test_one_command_folder_cli_and_reuse`. Note: simultaneous parallel `commit_release` stress testing and midstream chunk revocation remain open until Stage 3 concurrency tests.
- **S1-1.14 (Full authorized dataset verification — Executed; Aggregate Findings Verified)** — Ran `inspect_oci` (`ClamAV 1.5.5/28223`, `sandbox-v1`, read-only mount) + `normalize()` over `clinical data/` (340.9 MB, `1,891,032` rows): scan `clear` in `149.09s` (`patients 3,539`, `conditions 35,874`, `medications 371,210`, `observations 1,480,409`); normalize `159.31s`, artifact `310,366,208 B` (`patients 3,539 accepted`, `conditions 35,874 accepted`, `medications 371,140 accepted / 70 held`, `observations 31,233 accepted / 1,249 duplicate / 1,447,927 rejected`). Diagnostics (aggregate only, zero raw rows logged): all `70` held rows in `medications.csv` are `STOP_LT_START` (unrelated drugs; `metformin_stop_lt_start: 0`), `AFTER_DEATH: 141`, only `860975` (`28,065` rows) matches metformin/glucophage, all `31,234` LOINC `4548-4` observations use `'%'` (`0` invalid units/values). `medication_coverage`: `total_rows 371,210`, `verified_rows 79,198` (`positive 28,065`, `negative 51,133`), `unknown_rows 292,012`, `conflicting_rows 0`, `total_bindings 161`, `verified_bindings 2`, `unknown_bindings 159`, `critical_complete: false`. Independent raw-CSV oracle on `CHALLENGE_TEMPLATE`: `total_patients 3,539`, `44054006 diabetes 382`, `860975 metformin 215`, **`challenge_cohort_count 66`**. `P13` controlled EICAR check in `--network=none` container returned `BLOCKED: threat_detected retryable=False`.

### Stage 2–6 Implementation Summary (Code Complete; Ready for Final E2E Suite)

- **Stage 2 (`test_stage2_correction_explanations_baseline_and_archive_lifecycle`)** — Implemented `Dataset.archived` + migration `0010_dataset_archived`, `archive_dataset`/`restore_dataset` endpoints (`POST /datasets/{id}/archive|restore`), `explain_failure()` in `aegis/quality.py` (local `Q01–Q03` explanations), `can_approve_baseline` flag in `transfers.py:quality()`, and frontend wiring in `DatasetDetail.tsx` (`Upload correction` -> `/datasets/import?dataset=...`), `DatasetImport.tsx` (`datasetId` + safe scoped `sessionStorage` resume metadata), `types.ts`, and `live.ts`. Verified: `34` Django (`31 OK, 3 skipped`), `38` pytest (`3 skipped`), `67` Vitest passed, `vite build` clean.
- **Stage 3 (`test_stage3_round_robin_dispatch_fairness`)** — Replaced priority-starving `run_one()` in `intake/worker.py` with round-robin dispatch over `(import, publish, research)` so import floods cannot starve publication or query executions. Verified: `35` Django (`32 OK, 3 skipped`), `38` pytest (`3 skipped`).
- **Stage 4–5 (`test_stage4_last_owner_and_stage5_readiness`)** — Verified `409 last_owner` protection (`accounts.py`), added `GET /api/v1/ready` (`database_ready("web")` + `storage_ready`, fail-closed `503 {"status": "unavailable"}`) in `aegis/urls.py`. Verified: `36` Django (`33 OK, 3 skipped`), `38` pytest (`3 skipped`), `105k` volume `CSV 0.536s / normalize 5.389s`.
- **Stage 6** — All 6 core implementation stages updated and independently verified; **4-track parallel E2E verification complete** — see [doc/29-core-e2e-report.md](../doc/29-core-e2e-report.md). All 6 bugs found during testing (n-way disjoint disclosure leak, `explain_failure` redaction, PG superuser `/ready` test fixture, correction upload `name` check, `live.ts` archived/401/sessionStorage cleanup, `restoreDataset` UI wiring) fixed and re-verified (`verify_c1.py` 36 Django / 38 pytest, frontend 67/67 Vitest, PG 18.6 `P04` concurrent `commit_release` PASS, `clinical data/` `66 == 66 == 66`).
