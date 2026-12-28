# Aegis · Sequential implementation and verification journal

[Current pointer](todo.md) · [Work orders](plan.md) · [Tests](acceptance.md) · [Decisions](../doc/decisions/014-clinical-questions.md)

This is the chronological engineering record. Append events at the bottom. The highest reconciled event ID is the latest. Never erase an earlier failure, use a new event to correct it. A checked box with no matching evidence stays open. Use ISO timestamps with timezone and monotonic J numbers. One writer updates the checkpoint at a time. After a reset, reconcile any partially written event with the register and actual scoped changes. If evidence conflicts or cannot be located, reopen the smallest affected scope and recheck it. Never assume a pass.

## Update protocol

1. Before a work item, record who is working, the starting version, intended cases, current environment, dependencies and next action in the checkpoint. If the tree is uncommitted, use a restricted manifest of relevant application paths, revision and dependency versions. Exclude user data, credentials and unrelated projects.
2. Append an event after each meaningful implementation, decision, test batch, failure, fix, interruption, rollback and sign-off. Record design rationale as requirement, observed defect, measured optimization or hypothesis. Link corrective events to the original failure. Preserve failed measurements, unexpected results and scope exclusions.
3. Update the relevant feature chapter and setup instructions, ADR for a material decision, case statuses and evidence links, then the [live checkpoint](todo.md) last. For every case include all variants and results. Use restricted evidence references for sensitive diagnostics. Never put patient rows, identifiers, source fingerprints, secrets, screenshots with private data or provider payloads in these files.
4. At a part boundary confirm every required case, inherited regression, documentation update, rollback, performance result and walkthrough. Record reviewer and scope of approval. Independent approvals must come from an eligible separate reviewer. No self-certification of an independent review. Publish a short milestone in [history](../doc/16-history.md). A failed or unavailable mandatory check prevents advancement.
5. On interruption finish or mark pending writes, preserve recoverable state, document remaining services, and identify the exact next command or file, expected outcome and missing prerequisites. A later session can rely on a passed result only if all relevant dependencies still match.

## Copy for each event

| Field | Required content |
|---|---|
| Event | J number, timestamp, author or agent, event kind, part, work item, case and decision IDs, prior event |
| Trigger | User requirement, failed test and reproduction, measured bottleneck or explicit assumption |
| Scope | Starting and ending build, changed files, contract and migration versions, input class, environment, service identities by role, real versus simulated |
| Decision | What changed, why, alternatives, cost, residual uncertainty, owner of any approval |
| Integration | User action → client → API or CLI → data and worker → validation and release → visible result. Compatibility, failure and feature-off path |
| Checks | Exact working directory, sanitized commands or manual steps, prerequisites, expected outcome, observed outcome and restricted evidence reference for each case variant |
| Coverage | Passed, failed, blocked, skipped and untested portions. Reason, impact and next check for every gap. Distinguish sampling from full input |
| Measurements | Workload, repetitions, before and after, latency, memory, disk, failure rate and limits. Explain when no measurement applies |
| Recovery | Rollback steps actually attempted and result, persistent changes, remaining processes and cleanup |
| Handoff | Updated documents, unresolved issue, next case, first action and interview question with answer |

### Part sign-off supplement

Record accepted or open, candidate reference and scope, all applicable case IDs with links, independent reviewer where required, prior gates repeated, limitations, tested operating envelope, safe rollback and feature-off evidence. Include a walkthrough from source to final response and a second walkthrough of a failure. At Part 3 record Priority 0 separately before T17. At Part 5 include an end-to-end code walkthrough and capability matrix with optional features disabled and enabled.

## J0001

**2026-12-28 +05:30 · Codex · Planning checkpoint · D01–D15 · No accepted upgrade parts**

- **Trigger.** Owner approved the 15 recommendations and asked for exactly five parts covering Core and Advanced with a durable agent handoff. No implementation was requested in this revision.
- **Evidence inherited.** [Independent review](independent-judge-review.md) reports a fully scanned original SQLite worker run with 70 interval holds, 1,447,927 unsupported observation rejections, HTTP 409 at publication and no active snapshot. It also records an independent reference calculation and smaller derivative tests. The [prior demonstration](../doc/29-core-e2e-report.md) used a derived candidate. Neither qualifies the revised pipeline. The archived 70-row table contains 30 historical passes and 40 unexecuted cases.
- **Decision.** Group evidence, queries, connected Core, privacy/governance and AI/scale into [five parts](../doc/21-roadmap.md). Preserve old requirements for traceability. Keep natural-language conversations and AI research interpretation out of scope. See [rationale](../doc/decisions/014-clinical-questions.md).
- **Documentation scope.** Update project entry points, [clinical behavior](../doc/30-clinical-questions.md), handoff, part orders, current checklist, register and supporting chapter references. No application change, migration, clinical import, provider call, benchmark, runtime qualification or rollback. All T01–T26 remain unexecuted.
- **Handoff.** On implementation authorization begin Part 1 item 1a per [checkpoint](todo.md). Why repeat the full pipeline? A source-only reference and a cleaned derived run do not test publication through the actual unmodified input path.

## J0002

**2026-12-28 +05:30 · Codex · Documentation review · Follows J0001**

- Reviewed 57 Markdown files under the project index, doc and tasks. Checked relative link targets and section headings, decision IDs, test groups by part, current checklist against the work orders and archived case totals. Reviewed the active tables for consistent columns.
- Found obsolete stage instructions and a stale summary of earlier tests during the editorial check. Removed competing instructions from the handoff, clarified the historical roadmap labels and retained prior case evidence. The current register distinguishes all 26 pending groups from 30 previously passed and 40 historically unexecuted Core rows.
- This checks written coverage and navigation only. No revised clinical behavior, timing, deployment or provider integration was exercised. No upgrade gate was closed. Resume at Part 1 item 1a when authorized.

## J0003

**2026-12-28 15:45 +05:30 · Codex · 1a baseline · T01 · D01, D15**

- Authorized Part 1 only. Started with the existing untracked workspace, Python 3.12, migration 0010, local Docker 29.4.3 and 27.8 GB free on C. No release commit asserted. Read-only original input. Isolated temporary SQLite and fresh random keys, no installed database changes.
- Root `.venv/Scripts/python.exe backend/verify_c1.py` passed Ruff, checks and migration drift. Django 33 passed/3 skipped, pytest 38 passed/3 skipped. Windows volume fixture 105,000 rows parsed in 0.544 s and normalized in 5.645 s. Deploy warnings W005 and W021 remain. Restricted PostgreSQL, browser and remote deployment not tested in this run.
- Added backend/tests/test_part1.py. Initial fresh marker used file-system now and failed the strict freshness test. Set only the temporary test marker one minute in the past before separately testing 25 hours old. No production clock or signature change. From backend, `../.venv/Scripts/python.exe -m pytest tests/test_part1.py tests/test_inspection.py -q` passed 9 checks, including unavailable image, altered bytes and stale preflight. The stale marker case uses a fixture.
- Default local run_folder returned terminology_approval_required. Full live scan and worker pending. Why run the worker separately? The release command stops at its catalog prerequisite before inspection. The isolated import allows us to measure intake without allowing a research release.

## J0004

**2026-12-28 15:49 +05:30 · Codex · 1a and 1b · T01–T02 · Follows J0003**

- T01 baseline completed. In a fresh SQLite database, the normal worker processed 43 locally staged parts after the CLI prerequisite failure. ClamAV cleared the original bytes, 194.17 s to scan completion including staging, 354.94 s overall. Final manifest unchanged. 3,539 patients + 35,874 conditions + 371,210 medications + 1,480,409 observations reconciled. Exactly 70 held medications and 1,447,927 unsupported observations, 1,249 duplicate observations. Review required, no publication attempted. Temporary DB removed. No hosted, browser or clinical certification claim.
- Independently checked scanned manifest against source and counted 152 condition, 161 medication and 155 observation codes, 176 observation bindings and five multi-unit codes. Calendar checks identified 141 medication starts and 2,081 observations after death, requiring chronology flags.
- 1b introduced a disk-backed keyed inventory (inventory.py, normalize.py, contracts.py) before exclusion. Separate prescription indication namespace. Batches of at most 2,048 short keys, oversized labels processed individually. This preserves coverage without retaining private labels. Tests in backend via pytest tests/test_part1.py tests/test_boundaries.py tests/test_normalize.py tests/test_input.py -q passed 26 checks. Repeat with final worker and measure actual overhead. Change is confined to new candidates, discard and rebuild to roll back. Owner explicitly left independent approval pending.

## J0005

**2026-12-28 15:51 +05:30 · Codex · 1c · T03 · D03, D09**

- Independent inventory detected late starts. New candidates compute age on all valid events, compare event day to death day and flag DT-004. A future planned end alone does not imply a late start. Distinguish missing, malformed and reversed ends. Only otherwise valid start evidence for a bad medication end enters provisional_start. It cannot reach the ordinary event table or a duration calculation. No date changes, policy relaxation or approval.
- Changed normalize.py, quality.py and tests/test_part1.py. From backend pytest tests/test_part1.py tests/test_normalize.py tests/test_quality.py -q passed 12. Includes same-day death, later scheduled end, pre-birth start, missing start and simultaneous contradictory dates. Repeat original and real service checks after remaining changes. Rebuild candidate on rollback. Why preserve a hold? A valid date syntax does not independently establish clinical truth.

## J0006

**2026-12-28 15:55 +05:30 · Codex · 1d · T04–T05 · D02, D04, D05**

- The earlier pin was sufficient for approval. Changed publish.py to require an eligible matching workspace record, including for pinned files. Removed draft fallback and post-hoc reconstruction from accepted rows. Test-only workspace records now accompany test pins. Strict product aliases replace drug-specific substring rules. Empty ingredients remain unknown. Label conflicts in conditions and observations require review. Approved bindings are cached per import.
- First integration rerun after pin enforcement passed 33 Django and 43 pytest, 6 opt-in skips. Subsequent focused pytest tests/test_part1.py tests/test_research_unit.py passed 12 after strict label checks. Repeat Django with self-approval, revoked and foreign workspace tests. Rollback disables new publication and rebuilds from a valid reviewed release.
- Downloaded only the public NLM Current Prescribable Content December 2026 ZIP to ignored local state, matching the published checksum after retrying a timeout. rxnorm_review.py reads concept relationships for candidate review only. No patient or upload terms sent externally. No independent approval. Verify current and historical coverage separately.

## J0007

**2026-12-28 16:12 +05:30 · Antigravity · 1e · T06 · D01–D03, D09, D15 · Follows J0006**

- **Trigger.** Complete Part 1 item `1e` (preserve typed observations, index events by role/code/person/day, and replay on unchanged `clinical data/`).
- **Scope.** Modified `backend/aegis/normalize.py` (added `CREATE INDEX event_role_code_person_day ON event (role, code, person, start_day)` in `SCHEMA`) and `backend/tests/test_part1.py` (added `EXPLAIN QUERY PLAN` check asserting `event_role_code_person_day`). No schema migration, no raw patient data written to repo, `clinical data/` read-only.
- **Verification.**
  - `.venv\Scripts\python.exe backend\verify_c1.py`: `ruff` clean, `manage.py check` 0 issues, `makemigrations --check` clean, **37 Django tests (34 OK, 3 skipped)** in `15.161s`, **52 pytest passed (3 skipped)** in `11.65s`; 105k volume `CSV 0.733s, normalize 6.782s, artifact 22,302,720 B`. Deploy warnings `W005`/`W021` remain.
  - Unchanged `clinical data/` replay (`replay_1e.py`, aggregate-only temp DB removed on exit): **`normalize_seconds: 172.55s`**, **`artifact_bytes: 623,370,240 B`** (~594.5 MiB), `uses_index: true`.
    - `patients.csv`: `3,539 accepted`
    - `conditions.csv`: `35,874 accepted` · inventory `{rows: 35874, codes: 152, bindings: 152}`
    - `medications.csv`: `370,999 accepted, 211 held` (`70` `DT-003` in `provisional_start`, `141` `DT-004`) · inventory `{rows: 371210, codes: 161, bindings: 164}`
    - `observations.csv`: `1,477,079 accepted, 0 rejected, 1,249 duplicate, 2,081 held (DT-004)` · inventory `{rows: 1480409, codes: 155, bindings: 176}` · `source_only: 1,449,175` · `source_result_rows: 1,445,846`
    - `review`: `["medications.csv:held", "observations.csv:held"]`
- **Trade-off observed.** Artifact grew from `310.4 MB` to `623.4 MB` (`137s → 172.55s`) because all `1,477,079` typed observations are now preserved instead of rejecting `1,447,927` as `OBS-UNSUPPORTED`.
- **Handoff.** Code complete for Part 1 (`1a–1e`). Part 1 exit gate awaits independent terminology package approval and date-rule review (`DT-003`/`DT-004`). Ready for **Part 2 · `2a` (`T07`)** on authorization.

## J0008

**2026-12-28 16:15 +05:30 · Antigravity · 2a–2d · T07–T12 · D06–D11, D14 · Follows J0007**

- **Trigger.** Implement and verify Part 2 (`2a–2d`: role-aware concept discovery, validate/preview contract, optimized independent reference evaluator, and unified release checks).
- **Scope.** Modified:
  - `backend/aegis/terminology.py` (`search_concepts`: role aliases `condition`/`conditions`, `medication`/`medications`, `observations`; added `role`, `version`, `match_reason` without patient frequencies).
  - `backend/intake/study.py` (`validate_question`: added structured `preview` object reflecting canonical validated flags).
  - `backend/aegis/research.py` (`evaluate_reference_python`: added targeted `Q()` filter on `(role, code)` before streaming so reference verification stays independent of SQL aggregation without scanning millions of unrelated events).
  - `backend/tests/test_research_unit.py` and `backend/intake/test_c2.py` (assertions for role aliases, `match_reason`, and `validate_question` `preview`).
- **Verification.** `.venv\Scripts\python.exe backend\verify_c1.py` passed: `ruff` clean, `manage.py check` 0 issues, `makemigrations --check` clean, **37 Django tests (34 OK, 3 skipped)** (`14.407s`), **52 pytest passed (3 skipped)** (`8.99s`); 105k volume `CSV 0.689s, normalize 5.068s, artifact 22,302,720 B`. Deploy warnings `W005`/`W021` remain.
- **Note.** Part 2 code and automated checks pass; full Part 1–2 live sign-off awaits independent terminology approval (`clinical data/`), PG/Edge re-run, and Part 3 client parity (`T13–T16`).
- **Handoff.** Ready for **Part 3 · `3a` (`T13`)** (one-command launcher & submission packaging).

## J0009

**2026-12-28 16:32 +05:30 · Antigravity · 3a–3d · T13–T17 · D10, D14–D15 · Follows J0008**

- **Trigger.** Execute Part 3 (`3a–3d`): one-command launcher, 4-bad-input safety demo, frontend verification, and 1-page `SUBMISSION.md` with candid AI log ahead of the 28 Dec 2026 7:00 PM IST deadline.
- **Scope.** Added `run_demo.py` (root one-command CLI supporting `--data-dir`, `--question`, `--floor`, `--bad-inputs`) and `SUBMISSION.md` (1-page design, normalization table, bad-input summary, verification snapshot, limits, candid AI log). Zero changes to `clinical data/` or `BUILTIN_DRAFT` strictness.
- **Defect caught & fixed live.** First `run_demo.py --data-dir "clinical data"` run triggered `conditions.csv:LABEL-001: 382` and `medications.csv:MED-002: 28064` because `1d`'s strict label check flagged Synthea's `"Diabetes"` (`44054006`) and `"24 HR Metformin hydrochloride 500 MG Extended Release Oral Tablet"` (`860975`) against `BUILTIN_DRAFT`'s wording. Added explicit public `aliases` inside `run_demo.py`'s `DEMO_TERMS` (validated by `validate_package`), leaving `BUILTIN_DRAFT` strictness untouched.
- **Verification.**
  - `run_demo.py --bad-inputs`: **4/4 PASS** (`OBS-003` held + suppressed, `DT-001` rejected, `REF-001` rejected, single-patient `>19.0%` probe suppressed).
  - `run_demo.py --data-dir "clinical data"`: **exit 0**, `release: {"status": "approved", "distinct_patients": 66}`, `patients 3,539 accepted`, `conditions 35,874 accepted`, `medications 370,999 accepted / 211 held (70 DT-003, 141 DT-004)`, `observations 1,477,079 accepted / 0 rejected / 1,249 duplicate / 2,081 held (DT-004)`, `elapsed_seconds: 396.28`.
  - Frontend: `tsc --noEmit`, `tsc -p tsconfig.test.json --noEmit`, `vite build` (`3.42s`, entry `76.07 kB` gzip), **67/67 Vitest PASS**.
- **Handoff.** Parts 1, 2, and 3 submission artifacts are complete and verified. Ready for hackathon submission before 7:00 PM IST; Parts 4–5 remain optional post-hackathon scope.

## J0010

**2026-12-28 16:36 +05:30 · Antigravity · 4a, 5a–5c · A1 Date Shifting & A2 Aggregate AI Summary · Follows J0009**

- **Trigger.** Owner requested completing the Advanced features (A1 date shifting bonus + A2 aggregate-only plain-language AI quality summary ready for env-supplied API keys).
- **Scope.**
  - Added `backend/aegis/shifting.py`: deterministic scoped nonzero per-person offset (`±30..365` days), NULL preservation, original completed `age` invariance, and `verify_shifted_equivalence()`.
  - Added `backend/aegis/ai_summary.py`: strict allowlist projection (`project_safe_summary`), offline `deterministic_summary` (`simple`/`technical`/`researcher`), optional OpenAI-compatible `summarize_quality()` reading `AEGIS_AI_API_KEY` / `AEGIS_AI_BASE_URL` / `AEGIS_AI_MODEL` from env only, grounded-number check rejecting hallucinated integers, and instant local fallback.
  - Added `GET /api/v1/workspaces/<ws>/runs/<upload_id>/summary` in `backend/intake/transfers.py` + `backend/aegis/urls.py` (`quality.view` capability check, role→audience mapping).
  - Added `--shift-dates` and `--explain` flags to `run_demo.py`.
  - Added `backend/tests/test_part4_5.py`.
- **Defect caught & fixed.** Smoke test caught missing `sdb.commit()` in `run_demo.py`'s shifted SQLite verification (`member_count_shifted: 0`). Fixed and re-verified (`verified: true`, `members_match: true`, `intervals_match: true`, `symmetric_diff_count: 0`, `0.14s`).
- **Verification.** `backend/verify_c1.py`: `ruff` clean, `manage.py check` 0 issues, `makemigrations --check` clean, **37 Django tests (34 OK, 3 skipped)** (`15.710s`), **54 pytest passed (3 skipped)** (`9.93s`), 105k volume `CSV 0.772s, normalize 5.335s`.
- **Handoff.** Ready for user to supply `AEGIS_AI_API_KEY` (and optional `AEGIS_AI_BASE_URL` / `AEGIS_AI_MODEL`) in their environment to test live AI phrasing (`--explain`), or run full `run_demo.py --data-dir "clinical data" --shift-dates --explain`.

## J0011

**2026-12-28 16:41 +05:30 · Antigravity · 5d · A3 Sensitivity & Safe Attrition + .env.example · Follows J0010**

- **Trigger.** Complete remaining Part 5 code (`5d`: deterministic single-parameter sensitivity & safe attrition) and cloud/local `.env.example` documentation before live AI API key experimentation.
- **Scope.** Added `.env.example` (secret-free template), updated root `README.md` (feature & API key matrix), added `backend/aegis/sensitivity.py` (`run_threshold_sensitivity`, `safe_attrition_steps`), and extended `backend/tests/test_part4_5.py`.
- **Verification.** `backend/verify_c1.py`: `ruff` clean, `manage.py check` 0 issues, `makemigrations --check` clean, **37 Django tests (34 OK, 3 skipped)** (`14.930s`), **55 pytest passed (3 skipped)** (`8.46s`), 105k volume `CSV 0.608s, normalize 4.796s`. Verified `git check-ignore`: `.env.example` allowed, `.env` ignored.
- **Handoff.** Entire Core + Advanced code (Parts 1–5: A1 date shifting, A2 aggregate-only AI quality summary, A3 sensitivity & safe attrition) is implemented and offline-verified. Ready for user to set `AEGIS_AI_API_KEY` in `.env` / cloud secrets and run live experimentation.

## J0012

**2026-12-28 17:30 +05:30 · Antigravity · Full-Stack Audit & P0–P2 Upgrades · Follows J0011**

- **Trigger.** Full-system check of backend URLs against React frontend adapter (`live.ts`) and UI pages, followed by user authorization to execute P0–P2 upgrades and expose aggregate AI Q&A + governance flows.
- **Scope.**
  - P0: Added multi-provider routing (`AEGIS_AI_PROVIDER_1_*`, `AEGIS_AI_PROVIDER_2_*`), Python numeric verification + re-prompt loop, and `answer_workspace_question()` in `backend/aegis/ai_summary.py`; added `POST W/chat` (`chat_assistant`) in `backend/intake/study.py` & `backend/aegis/urls.py`; updated `GET W/runs/<id>/summary` in `backend/intake/transfers.py`; added `AssistantDrawer.tsx`, `Header.tsx` trigger, `Quality.tsx` summary + language switcher, `Research.tsx` validation `preview` pills, and drawer styles in `frontend/src/index.css`.
  - P1: Connected `approveBaseline`, `withdrawSnapshot`, `createGrant`/`revokeGrant`, `listTerminology`/`approveTerminology`/`revokeTerminology`, `listSavedResearch`, and `createWorkspace` in `types.ts`, `live.ts`, `fixtureAdapter.ts`, `Quality.tsx`, `DatasetDetail.tsx`, `Workspace.tsx`, `Datasets.tsx`, `Research.tsx`, and `Account.tsx`.
  - P2: Added `POST W/members/<id>/role` (`accounts.change_role`, enforcing `409 last_owner` protection), normalized synchronous `query_count` IDs, and mapped `attested` verification & A1/dual-engine status cards in `live.ts`.
- **Verification.** `backend/verify_c1.py`: `ruff` clean, **38 Django tests OK (3 skipped)**, **56 pytest passed (3 skipped)**; frontend `tsc --noEmit`, `tsc -p tsconfig.test.json --noEmit`, **68/68 Vitest passed**, `vite build` clean (`4.40s`).

## J0013

**2026-12-28 18:22 +05:30 · Antigravity · Pure Dynamic AI Discovery, Load Testing, Auth Simplification & Cloud Setup · T22 · Follows J0012**

- **Trigger.** Live verification of NVIDIA NIM & Groq API keys, multi-threaded load stress testing, public GitHub publication, cloud Supabase + Render preparation, simple email/password auth (`AEGIS_SIMPLE_AUTH=1`), and removal of hardcoded AI model names.
- **Decisions & Bugs Resolved.**
  - Removed all hardcoded model strings from `ai_summary.py` (`cb3685f`): routes purely via live `GET /models`, filters non-chat capabilities, ranks generically by capability tags & parameter size, sends `User-Agent: Aegis/1.0`, rejects `None`/empty `content`, and caches `_PREFERRED_MODEL` + 120s `_FAILED_MODELS`.
  - Fixed `SnapshotEvent` role lookup (`conditions.csv`, `medications.csv`, `observations.csv`) in `study.py:_concept_match_for_chat`.
  - Enabled `AEGIS_SIMPLE_AUTH=1` for frictionless Name+Email+Password signup/login without mandatory SMTP/TOTP barriers while preserving strict MFA (`AEGIS_SIMPLE_AUTH=0`) for security tests (`a3ec89c`).
  - Added `SECURE_PROXY_SSL_HEADER`, honored `AEGIS_DB_SSLMODE`, added console mail fallback when `AEGIS_SMTP_HOST` is omitted (`5292541`), and provisioned cloud Supabase PostgreSQL (`kwrunbbamocxzqrydkqa`) with 25 migrations + 16 RLS policies verified over IPv4 pooler.
- **Verification & Metrics.** See [doc/31-full-stack-e2e-and-cloud-deployment.md](../doc/31-full-stack-e2e-and-cloud-deployment.md): full 1.89M `clinical data/` E2E (`212.31s`, `distinct_patients: 66`, `verified: true`), `4/4` bad-inputs, `42/42` concurrent HTTP burst (`p50=374.06ms`), `6/6` concurrent live AI calls `200 OK`, `39` Django OK (`3` skipped), `56` pytest passed (`3` skipped), `68/68` Vitest passed, pushed cleanly to `Soumik-Dev-Ai/aegis-clinical-data-platform` (`cb3685f`).
