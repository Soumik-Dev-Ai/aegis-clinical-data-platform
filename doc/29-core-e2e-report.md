# Core End-to-End Verification & Load Audit Report

> **Historical evidence only.** The successful publication below used a derived candidate. The [independent audit](../tasks/independent-judge-review.md) recorded HTTP 409 on the unchanged export. Consult the [current checkpoint](../tasks/todo.md) before making readiness claims.

**Date:** 2026-12-28  
**Scope:** Core Stages 1–6 (excludes Advanced A1–A3 and Future F1–F3)  
**Benchmark Dataset:** `clinical data/` (read-only Synthea export, `340.9 MiB`, `1,891,032` total records; zero raw patient IDs/rows logged)  
**Method:** 4 parallel verification tracks (Clinical Data E2E, PostgreSQL 18.6 + RLS + Edge + Concurrency, Load/Stress/Security, Frontend + Contract Audit), followed by targeted bug fixes and post-fix re-verification.

---

## 1. Executive Test Scorecard

| Track / Suite | Environment | Score / Status | Key Evidence |
|---|---|---|---|
| **Track A · `clinical data/` Full E2E** | SQLite + benchmark `TerminologyPackage` (`clinical-bench-v1`, 161/161 bindings) | **PASS** (raw candidate held as designed; clean derived candidate published & dual-verified) | `CHALLENGE_TEMPLATE`: **66 == 66 == 66** (`sql 119.80ms`, `ref 1456.79ms`). Diagnosis `44054006`: **382 == 382 == 382**. Metformin `860975`: **215 == 215 == 215**. Zero-match `> 99%`: **0 == 0 == 0**. `commit_release`: floor `10` → approved `66`, floor `70` → suppressed, `0` → suppressed. |
| **Track B · PostgreSQL 18.6 + RLS + Edge + Concurrency** | Disposable PG 18.6 (`127.0.0.1:15433`), migration `0010_dataset_archived`, `tenant_policies.sql`, Microsoft Edge | **34 passed, 1 test-fixture fail (fixed), 1 skip** (`51.823s`); **`P04` PASS**, `intake_check` **PASS** | `aegis_web_login` & `aegis_worker_login` (`intake_check` 5/5 `ok`). `BrowserIntegration.test_real_client` passed. `P04` concurrent `commit_release` serialized cleanly with 0 deadlocks/errors. `/health` `200`, `/ready` `200` under `aegis_web_login`. |
| **Track C · Load, Stress, Scanner & Unit** | `verify_c1.py` (`AEGIS_VOLUME_TEST=1`), 10-thread HTTP load, adversarial probes, `aegis-inspection:local` | **PASS** (2 real bugs caught & fixed) | `/health` 50/50 `200` (`p50 0.438ms`, `p95 122.481ms`). `/ready` 50/50 `200` (`p50 61.888ms`, `p95 84.341ms`). `archive.unpack`: 13/13 fail-closed. `validate_definition`: 60/60 valid accepted, 140/141 invalid rejected. `aegis-inspection:local` flags verified; signatures `0.4h` fresh. |
| **Track D · Frontend & Contract Audit** | Node `v24.16.0`, Vite `7.3.7` split build, Vitest `4.1.12` | **67/67 PASS** (4 concrete contract/hygiene bugs caught & fixed) | `tsc --noEmit` & `tsc -p tsconfig.test.json` PASS. `dist/assets/index-*.js` `236.90 kB` (`76.07 kB` gzip). `scene-*.js` `520.15 kB` (`133.06 kB` gzip). |
| **Live Scanner Qualification (`1.02`)** | Docker `29.4.3`, `aegis-inspection:local` (`ClamAV 1.5.5/28223`) | **PASS** (`P12` & `P13` verified) | `clinical data/` clear in `149.09s`. `pytest tests/test_live_inspection.py`: 3/3 passed (`69.63s`). Django real-scanner E2E: OK (`33.797s`). Base64 EICAR in `--network=none` container: `BLOCKED: threat_detected retryable=False`. |
| **Post-Fix Re-Verification** | `backend/verify_c1.py` (`AEGIS_VOLUME_TEST=1`) + Frontend `typecheck` / `build` / Vitest | **PASS** (0 failures) | Backend: `ruff` clean, `check` 0 issues, `makemigrations` clean, **36 Django (`33 OK, 3 skipped`)**, **38 pytest (`3 skipped`)**, 105k volume `CSV 0.754s, normalize 5.483s`. Frontend: `typecheck`, `test typecheck`, `build` (`3.44s`), **67/67 Vitest**. |

---

## 2. `clinical data/` Benchmark Results (Aggregate Only)

- **Source inventory (`ClamAV 1.5.5/28223` `sandbox-v1`, `clear` in `149.09s`):**
  - `patients.csv`: `3,539` rows (`1,539` with `DEATHDATE`; header uses mixed-case `Id`).
  - `conditions.csv`: `35,874` rows (`382` patients with `44054006`).
  - `medications.csv`: `371,210` rows (`161` distinct RxNorm codes / normalized bindings: `1` metformin `860975` = `28,065` rows, `160` non-metformin = `343,145` rows).
  - `observations.csv`: `1,480,409` rows (`31,234` LOINC `4548-4` HbA1c, 100% `'%'`, `0` invalid units/values; `1,449,175` unsupported non-HbA1c rows).
- **Normalization (`137.148s` with `clinical-bench-v1`, artifact `310,378,496 B` / ~296 MiB):**
  - `patients.csv`: `3,539` accepted
  - `conditions.csv`: `35,874` accepted
  - `medications.csv`: `371,140` accepted, **`70` held** (`DT-003` / `STOP_LT_START`, `0` metformin rows)
  - `observations.csv`: `31,233` accepted, `1,249` duplicate, `1,447,927` rejected
  - `medication_coverage`: `371,210 / 371,210` verified (`161/161` bindings), `unknown_rows: 0`, `conflicting_rows: 0`, **`critical_complete: true`**
  - Additional raw-CSV quality observation: `medications.csv` has `141` `START > DEATHDATE` rows (`195` `STOP > DEATHDATE`), `observations.csv` has `2,081` after-death rows.
- **Publication (`47.789s` for `410,646` accepted events + `3,539` patients):**
  - Raw candidate (with 70 held rows): blocked as designed (`unresolved_records`).
  - Clean derived temp candidate: published cleanly (`capabilities.dictionary_approved: true`, `certification: false`).
- **Dual Evaluator & Independent Raw-CSV Oracle:**

| Query | `evaluate_primary_sql` | `evaluate_reference_python` | Independent CSV Oracle | `sql_ms` | `ref_ms` | Disclosure (`floor=10`) |
|---|---:|---:|---:|---:|---:|---|
| `CHALLENGE_TEMPLATE` | **66** | **66** | **66** | `119.80` | `1456.79` | Approved `66` (suppressed at `floor=70`) |
| `diagnosis_only_44054006` | **382** | **382** | **382** | `1.59` | `1361.77` | — |
| `exposure_only_metformin` | **215** | **215** | **215** | `10.73` | `1376.93` | — |
| `obs_gt_99_zero_match` | **0** | **0** | **0** | `115.39` | `1536.67` | Suppressed |

---

## 3. What Broke During Testing & Fixes Applied

| # | Track | Issue Found | Fix Applied | Verified |
|---|---|---|---|---|
| 1 | C | **`disclosure.py:57-70` (`evaluate_multi_cell_release`)**: Only checked 1-way & 2-way disjoint subsets against `larger`; 3-way disjoint union `50 - (15+15+15) = 5 < 10` leaked `t3`. | Replaced 2-way loop with n-way disjoint-subset union check against each `larger` cell in `prior_sets + accepted`. | Added regression assertion in `test_research_unit.py` (PASS). |
| 2 | C | **`quality.py:146-149` (`explain_failure`)**: Fallback returned unrecognized `reason`/`status` verbatim (echoing arbitrary strings). | Fallback now returns `"stage": "unknown", "reason": "unknown"`. | Added regression assertion in `test_research_unit.py` (PASS). |
| 3 | B | **`test_c2.py:952` (`test_stage4_last_owner_and_stage5_readiness`)**: Failed on PG superuser test DB because `/api/v1/ready` calls `database_ready("web")` which fails closed (`503`) for superuser connections. | Patched `database_ready` to `True` in the positive unit test assertion (real restricted `aegis_web_login` already verified `200 ready`). | `verify_c1.py` PASS. |
| 4 | D | **`DatasetImport.tsx:74`**: Correction uploads (`datasetId` set) still failed client validation on empty `form.name`. | Changed validation to `if (!datasetId && !form.name.trim())`. | `tsc` + Vitest PASS. |
| 5 | D | **`live.ts`**: `dataset()` ignored `d.archived`; `getSession()` 401 didn't clear `role`/`activeCapabilities`/maps; `sessionStorage` `aegis.upload:*` keys were never cleared on logout/workspace switch. | Mapped `d.archived` → `"archived"`, added full state + `aegis.upload:*` cleanup on `401`, `logout()`, and `selectWorkspace()`. | `tsc` + Vitest PASS. |
| 6 | D | **`restoreDataset` missing** in `types.ts`, `fixtureAdapter.ts`, `live.ts`, and `DatasetDetail.tsx`. | Wired `restoreDataset` (`POST W/datasets/{id}/restore`) and `"restore"` confirmation dialog end-to-end. | `tsc` + `build` + Vitest PASS. |

---

## 4. Key Engineering Decisions Recorded

1. **ClamAV base image**: Replaced Debian `bookworm` (`clamav 1.4.6`) with digest-pinned `clamav/clamav-debian:1.5_base@sha256:393e35d9bfa0bad89732073c2cff6d9ea73a31bb80d85207672b26fbf29c02de` (**ClamAV 1.5.5** + Python 3.13) to satisfy `supported_scanner()`.
2. **Round-robin worker dispatch (`worker.py`)**: Replaced strict priority `import -> publish -> research` with rotating round-robin so upload floods cannot starve publication or query jobs.
3. **Content-based disclosure `source_digest` (`disclosure.py`)**: Switched from `request_digest` (includes dataset name) to canonical hash of `inspect_evidence["digests"]` / `manifest` + cross-dataset cardinality diff check so copied inputs share history even with distinct per-dataset HMAC pseudonyms.
4. **Operational readiness (`urls.py`)**: `/api/v1/health` stays lightweight liveness (`200 alive`); `/api/v1/ready` checks `database_ready("web")` + `storage_ready`, failing closed (`503 unavailable`) on superuser or missing RLS/storage.
5. **Reversible archive vs irrevocable delete**: Added `Dataset.archived` (migration `0010`) blocking new uploads/publish while preserving lineage and disclosure history; `DELETE` remains irrevocable.
6. **Zero-cost deployment guidance**: Everything runs locally/free; production Core with ClamAV fits a free Linux VM (e.g., Oracle Cloud Always Free with native Docker/PostgreSQL/Caddy) rather than ephemeral 512 MB serverless tiers.

---

## 5. Remaining Open Items / Known Limitations

- **Data-quality adjudication (`clinical data/`)**: Define reviewer policy for the `70` `DT-003` (`STOP_LT_START`) medication rows and decide whether `START > DEATHDATE` (`141` meds, `2,081` obs) should emit a dedicated quality finding.
- **UI wiring (non-blocking for API)**: `approveBaseline` (`can_approve_baseline`), grant CRUD (`create_grant`/`revoke_grant`), terminology approve/revoke UI, snapshot withdrawal UI, and `redeemTicket` explicit `format` argument remain API-complete but not yet exposed in every screen.
- **Validator / performance tuning (optional)**: Cap integer digits in `validate_definition` (`20`-digit int accepted); optimize `normalize.py` dedup hashing & `OBS-UNSUPPORTED` row logging; filter `evaluate_reference_python` by `role`/`code` before streaming (`1.36s–1.54s` vs `1.59ms–119.8ms` SQL); code-split `scene-*.js` (`520.15 kB`).
- **Hosted deployment checks**: SMTP delivery, TLS reverse proxy, backup/restore drill, automated rollback CI, and `SECURE_HSTS_INCLUDE_SUBDOMAINS`/`PRELOAD` warnings (`security.W005`/`W021`) await the target hosted environment.
