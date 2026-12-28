# Full-Stack Integration, AI Verification, Load Testing & Cloud Deployment Report

**Date:** 2026-12-28 (`+05:30`) · **Latest Verified Branch:** `main` (`Soumik-Dev-Ai/aegis-clinical-data-platform`)

---

## 1. Full Backend–Frontend Audit & Upgrades (P0–P2)

A complete route-by-route audit comparing [urls.py](../backend/aegis/urls.py), [accounts.py](../backend/intake/accounts.py), [transfers.py](../backend/intake/transfers.py), and [study.py](../backend/intake/study.py) against [live.ts](../frontend/src/service/live.ts), [types.ts](../frontend/src/service/types.ts), and `frontend/src/pages/*.tsx` closed the following gaps:

| Stage | Upgrade Implemented | Files Changed |
|---|---|---|
| **P0** | Multi-provider AI router, numeric verification + re-prompt guardrail, multilingual aggregate summary (`GET W/runs/<id>/summary`), and capability-scoped `POST W/chat` assistant + `Ask Aegis` header drawer | `backend/aegis/ai_summary.py`, `backend/intake/transfers.py`, `backend/intake/study.py`, `backend/aegis/urls.py`, `frontend/src/components/AssistantDrawer.tsx`, `frontend/src/components/Header.tsx`, `frontend/src/pages/Quality.tsx`, `frontend/src/index.css` |
| **P0** | Exposed `POST W/research/validate` `preview` criteria flags (`Diagnosis`, `Medication`, `Age`, `Lab`) cleanly before execution | `frontend/src/service/live.ts`, `frontend/src/pages/Research.tsx` |
| **P1** | Connected quality baseline approval (`POST W/runs/<id>/baseline`), snapshot withdrawal (`POST W/snapshots/<id>/withdraw`), workspace research grants (`POST W/grants`, `revoke`), terminology governance (`W/terminology*`), saved questions picker (`GET W/research`), and workspace creation (`POST /workspaces`) | `frontend/src/service/types.ts`, `frontend/src/service/live.ts`, `frontend/src/harness/fixtureAdapter.ts`, `frontend/src/pages/Quality.tsx`, `frontend/src/pages/DatasetDetail.tsx`, `frontend/src/pages/Workspace.tsx`, `frontend/src/pages/Datasets.tsx`, `frontend/src/pages/Research.tsx`, `frontend/src/pages/Account.tsx` |
| **P2** | Added live `POST W/members/<id>/role` endpoint (replacing frontend `unavailable` stub, enforcing last-owner `409` protection), normalized synchronous `query_count` `execution_id` handling, and mapped `verification_status: "attested"`, medication coverage, and A1/dual-engine status cards | `backend/intake/accounts.py`, `backend/aegis/urls.py`, `frontend/src/service/live.ts` |

---

## 2. Architecture Decisions

1. **Undisclosed Multi-Provider AI Slots + Pure Dynamic `/models` Discovery ([ai_summary.py](../backend/aegis/ai_summary.py))**
   - Reads two neutral slots (`AEGIS_AI_PROVIDER_1_KEY/_URL/_MODEL` and `AEGIS_AI_PROVIDER_2_KEY/_URL/_MODEL`, plus backward-compatible `AEGIS_AI_API_KEY`).
   - Infers API endpoints from standard key prefixes when `_URL` is omitted and queries `GET /models` dynamically to rank non-reasoning/non-embedding chat models purely by generic capability markers (`instruct`, `-it`, `chat`, `mini`, `flash`, `instant`, `fast`) and parameter count (`\b(\d+(?:\.\d+)?)b\b`).
   - **Zero hardcoded model strings or fallback model lists:** if `/models` is unavailable and no explicit model override is set, routing advances cleanly to the next slot or local deterministic phrasing.
   - Caches proven working models in `_PREFERRED_MODEL` and quarantines failing models in `_FAILED_MODELS` for 120s.
2. **Python Numeric Grounding & Re-prompt Verification + Privacy Gate**
   - Every AI reply (both `/summary` and `/chat`) must pass an integer allowlist check against Python-computed aggregates. Any ungrounded integer triggers an automatic re-prompt listing the invalid numbers; persistent failure triggers immediate local deterministic fallback (`source: "local_fallback"`, `verified: true`).
   - AI never receives a database connection, patient IDs, raw rows, or `<10` distinct-patient counts.
3. **Simplified Username/Email + Password Auth (`AEGIS_SIMPLE_AUTH=1`) with Optional Advanced SMTP/MFA**
   - Signup (`POST /auth/signup`) with `password` creates the user, personal workspace, and personal grant atomically and opens an authenticated session (`201 {"status": "signed_in"}`) with zero SMTP verification blocker.
   - Login (`POST /auth/login`) authenticates directly (`mfa_required: false`) when `AEGIS_SIMPLE_AUTH=1` and no TOTP `Factor` is enrolled; [Auth.tsx](../frontend/src/pages/Auth.tsx) and [live.ts](../frontend/src/service/live.ts) enter `/home` in one step.
   - Strict SMTP email verification and mandatory TOTP MFA remain intact for `AEGIS_SIMPLE_AUTH=0` and existing security tests, with `intake_check --role web` no longer requiring SMTP when `SIMPLE_AUTH=1`.
4. **Cloud Web Readiness (Render Free + Supabase IPv4 Pooler + RLS)**
   - [settings.py](../backend/aegis/settings.py) adds `SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")`, honors `AEGIS_DB_SSLMODE` (enabling `sslmode=require` on Render Free without a manual root CA bundle), and falls back to console email if `AEGIS_SMTP_HOST` is omitted.
   - Provisioned Supabase project `aegis-clinical-platform` (`kwrunbbamocxzqrydkqa`, PostgreSQL 17.12, `ap-south-1`), applied all 25 Django migrations (`auth`, `contenttypes`, `intake 0001..0010`, `sessions`), created restricted non-superuser roles (`aegis_web_login` / `aegis_worker_login`), and enabled all 16 Row-Level Security policies via [tenant_policies.sql](../backend/db/tenant_policies.sql) over Supabase's IPv4 Session Pooler (`aws-0-ap-south-1.pooler.supabase.com:5432`).

---

## 3. Defects Discovered & Fixed During Testing

| # | Defect Observed | Root Cause | Resolution & Re-verification |
|---|---|---|---|
| 1 | Slot 2 (`403`) & wrong model fallback on live AI endpoints | `Python-urllib` default `User-Agent` triggered CDN blocking on `/models`, and model scoring matched `minimax`, `cosmos`, `guard`, and reasoning models returning JSON `null` coerced by `str(None)` to `"None"` | Added `User-Agent: Aegis/1.0`, rejected `None`/empty `content` (`ValueError("empty_response")`), filtered non-chat tokens, added `_FAILED_MODELS` / `_PREFERRED_MODEL` caches, and removed all hardcoded model names (`cb3685f`). |
| 2 | Live `chat_assistant` concept match returned no cohort matches | `_concept_match_for_chat` queried `SnapshotEvent` with role names `"condition"`, `"medication"`, `"observation"` instead of `"conditions.csv"`, `"medications.csv"`, `"observations.csv"` | Fixed exact CSV role names in [study.py](../backend/intake/study.py); verified `query_count` + `chat` returned matched cohort count `35` in load tests. |
| 3 | Render Free HTTPS redirect loop & Supabase DB connection failures | `settings.py` lacked `SECURE_PROXY_SSL_HEADER`, hardcoded `sslmode="verify-full"` when `LOCAL=0`, and direct `db.*.supabase.co` resolved to IPv6 only | Added `SECURE_PROXY_SSL_HEADER`, read `AEGIS_DB_SSLMODE`, configured IPv4 session pooler (`5292541`). |
| 4 | Test role constant mismatch (`422 invalid_role` vs `409`) | Test passed `"manager"` instead of `Membership.MANAGER` (`"data_manager"`) and omitted `ResearchGrant` in org workspace `quality.view` test | Updated [tests.py](../backend/intake/tests.py); `39/39` Django tests passed (`d2a115b`, `cb3685f`). |
| 5 | Unit test leakage from live `.env` & external LLM wording variance | `_load_dotenv()` populated real API keys from `.env` during `test_part4_5.py` and `intake/tests.py` | Mocked `_load_dotenv` / `_configured_slots` in isolated tests so unit suites run offline & deterministically. |
| 6 | Assistant drawer test ambiguity (`Found multiple elements with /withheld/i`) | Drawer answer text `"withheld"` matched the existing Quality badge `<span class="status">Withheld</span>` behind the dialog | Scoped assertion to `/individual patient rows are withheld/i`; `68/68` Vitest passed. |

---

## 4. Verification Matrix, Test Cases & Load Results

| Suite / Benchmark | Command / Target | Observed Result |
|---|---|---|
| **Static Check & Migrations** | `.venv\Scripts\python.exe backend/verify_c1.py` (`ruff`, `manage.py check`, `makemigrations --check`) | `ruff` 0 issues, `check` 0 issues, no pending migrations |
| **Django Backend Integration Suite** | `manage.py test intake` ([tests.py](../backend/intake/tests.py), [test_c2.py](../backend/intake/test_c2.py), [test_client.py](../backend/intake/test_client.py)) | **39 tests ran in `15.061s` — `OK` (3 skipped)** (covers auth, RBAC, grants, RLS, `summary`, `chat`, `change_role`, `SIMPLE_AUTH`, worker round-robin) |
| **Pytest Core + AI + A1/A3 Suite** | `pytest -q -s` ([test_part1.py](../backend/tests/test_part1.py), [test_part4_5.py](../backend/tests/test_part4_5.py), [test_volume.py](../backend/tests/test_volume.py), etc.) | **56 passed, 3 skipped in `9.38s`** (`105k` CSV pass `0.618s`, normalize `5.397s`, artifact `22,302,720 B`) |
| **Frontend Types, Unit, Axe A11y & Build** | `npm run typecheck`, `tsc -p tsconfig.test.json --noEmit`, `npm test`, `npm run build` | **68/68 Vitest passed in `26.20s`** (including `axe-core` accessibility & `Ask Aegis` drawer); `vite build` succeeded in **`4.40s`** |
| **Full Clinical Dataset E2E (`1,891,032` rows)** | `.venv\Scripts\python.exe run_demo.py --data-dir "clinical data" --shift-dates --explain` | **`212.31s` — exit `0`**: `patients 3,539`, `conditions 35,874`, `medications 370,999` (`211` held), `observations 1,477,079` (`1,249` dup, `2,081` held); **`distinct_patients: 66` (`approved`)**; date-shift equivalence `verified: true` (`symmetric_diff_count: 0`); live AI summary `verified: true` (`model: openai/gpt-oss-20b`) |
| **Bad-Input Safety Suite** | `.venv\Scripts\python.exe run_demo.py --bad-inputs` | **4/4 passed** (`OBS-003` unit hold, `DT-001` impossible date reject, `REF-001` unknown patient reject, single-patient `<10` suppression) |
| **Concurrent Load & Race Stress Suite** | Temporary isolated DB (`scratch/load_stress.py`, 8 concurrent workers) | **42/42 HTTP burst `200 OK`** (`p50: 374.06 ms`, `p95: 1178.91 ms`, `max: 2556.63 ms`); **10-thread ticket race: `0` duplicate downloads**; **6/6 concurrent live AI requests `200 OK` & `verified: true`** |
| **Cloud Supabase Readiness** | `manage.py intake_check --role web` as `aegis_web_login` with `AEGIS_SIMPLE_AUTH=1` | **`database_and_migrations ok`**, **`private_storage_and_free_space ok`** (25 migrations + 16 RLS policies active, exit `0`) |
| **GitHub Secret Hygiene & Push** | `git check-ignore .env` + `git grep --cached` | `.env` and `clinical data/` excluded cleanly; all code pushed to `Soumik-Dev-Ai/aegis-clinical-data-platform` (`main`, latest code commit `cb3685f`) |
