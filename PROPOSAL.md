# Project Proposal — Aegis: Privacy-Preserving Clinical Data Platform

**Repository:** https://github.com/Soumik-Dev-Ai/aegis-clinical-data-platform  
**Live Frontend (Vercel):** https://aegis-clinical-data-platform.vercel.app  
**Live Backend API (Render):** https://aegis-clinical-data-platform.onrender.com  
**Cloud Database:** Supabase PostgreSQL 17.12 (`aegis-clinical-platform`, Row-Level Security enabled)  
**Date:** 28 December 2026

---

## 1. Executive Summary

Clinical and healthcare analysts routinely receive fragmented patient CSV exports across demographics, conditions, medications, and laboratory observations. Naive SQL joins over raw files cause four severe failures:
1. **Silent clinical errors** (timezone shifting changing eligibility ages, floating-point drift on lab cutoffs, `STOP < START` errors dropping valid earliest prescriptions, post-death events corrupting follow-up).
2. **Privacy leakage** (retaining patient identifiers, exposing counts `< 10`, or allowing repeated overlapping queries to reconstruct small-cell counts via differencing).
3. **Opaque black-box results** (equal aggregate numbers masking completely disjoint patient cohorts).
4. **Inaccessibility for non-technical stakeholders** (raw JSON error codes, medical vocabulary IDs without search, and zero plain-language or multilingual explanations of rejected, held, or censored records).

**Aegis** solves all four problems in one unified platform: a deterministic, dual-verified clinical intake and cohort research engine paired with a privacy-first React frontend, tenant-isolated PostgreSQL RLS storage, and a hallucination-guarded multilingual AI explanation layer.

---

## 2. What Has Been Built (System Architecture & Implemented Modules)

### 2.1 End-to-End Platform Pipeline
1. **Authenticated Multi-Tenant Workspaces & Governance (`backend/intake/accounts.py`, `access.py`, `db/tenant_policies.sql`)**
   - Supports personal and multi-member organizational workspaces (`Owner`, `Data Manager`, `Reviewer`) with explicit per-dataset `ResearchGrant` scoping (`can_quality`, `can_research`, `can_export`), role changes (`W/members/<id>/role` with `last_owner` `409` protection), and audit logging.
   - Configurable authentication: fast email + password onboarding (`AEGIS_SIMPLE_AUTH=1`) for immediate cloud web access, with strict SMTP verification and TOTP MFA (`pyotp`) preserved cleanly for high-assurance environments.
2. **Chunked Quarantine Intake & Isolated Malware Inspection (`transfers.py`, `inspection.py`, `Dockerfile.inspection`, `archive.py`)**
   - Validates exact file sizes, SHA-256 part digests, and zip-slip/zip-bomb protections before staging uploads in quarantine.
   - Inspects uploaded bytes in a hardened, unprivileged, network-isolated (`--network=none`, `--read-only`, `--cap-drop=ALL`) **ClamAV 1.5.5** container (verified against EICAR test payloads).
3. **Deterministic Clinical Normalization & Pre-Filter Inventory (`normalize.py`, `quality.py`, `inventory.py`, `rxnorm_review.py`, `terminology.py`)**
   - Replaces raw patient identifiers immediately with scoped HMAC-SHA256 pseudonyms (`AEGIS_LINKAGE_KEY`).
   - Preserves written calendar dates cleanly (no UTC offset shift; leap-day Feb 29 handling), computes exact `Decimal` measurements (`5.700000000000000001 > 5.7`), flags impossible dates (`DT-001`), bad lab units (`OBS-003`), unknown patients (`REF-001`), post-death chronology events (`DT-004`), and isolates `STOP < START` errors (`DT-003`) cleanly into `provisional_start` so earliest prescription ages remain accurate.
   - Inventories every clinical code and medication label across all files before filtering, catching unmapped codes (`MED-002`) rather than dropping them silently.
4. **Dual-Engine Cohort Research & Disclosure Firewall (`research.py`, `disclosure.py`, `reports.py`)**
   - Typed, bounded cohort definitions (Diagnosis, First Exposure + Age, Later-Day Quantitative Observation) eliminate arbitrary SQL injection risk.
   - Executes every query across **two independent engines** (`evaluate_primary_sql` + `evaluate_reference_python`) and compares **protected member sets**, refusing mismatched cohorts with `409 verification_failed`.
   - Enforces a minimum disclosure floor (`>= 10` distinct patients), uniform `suppressed` responses, **n-way disjoint differencing checks** across historical queries (`source_digest` lineage), PostgreSQL `SELECT FOR UPDATE` serialization locks (`P04`), CSV formula-injection neutralization (`P16`), and single-use download tickets (`W/downloads`).
5. **Advanced Analytics Modules (`shifting.py`, `ai_summary.py`, `sensitivity.py`)**
   - **A1 Date Shifting (`shifting.py`):** Deterministic scoped nonzero per-person date offsets preserving intervals, NULL stop dates, and completed ages, with automated cohort equivalence verification (`verify_shifted_equivalence`).
   - **A2 Verified Aggregate AI & Multilingual Assistant (`ai_summary.py`, `W/runs/<id>/summary`, `W/chat`):** Explains quality dispositions, rejected/held rules, and privacy censorship in plain English or user-selected languages using undisclosed dynamic API provider routing.
   - **A3 Sensitivity & Safe Attrition (`sensitivity.py`):** Computes threshold sensitivity curves and funnel attrition steps while suppressing small incremental step differences (`< 10`).
6. **Accessible Editorial Web UI (`frontend/src/`)**
   - React 19 + TypeScript + Vite split-chunk application (`Instrument Serif` + `DM Sans`, light/dark modes, 44px touch targets, `axe-core` verified accessibility) with same-origin Vercel API proxying (`vercel.json`) to Render + Supabase:
     - Interactive **Ask Aegis** multilingual aggregate chat drawer (`AssistantDrawer.tsx`), live **Plain-Language Quality Summary** with language switcher (`Quality.tsx`), baseline approval, snapshot withdrawal, terminology governance (`Datasets.tsx`), research grants & role management (`Workspace.tsx`), saved question selector + validation preview (`Research.tsx`), and one-time report exports (`ReportDetail.tsx`).

---

## 3. Technology Stack & Justification ("Why This Tech Stack?")

| Layer | Choice | Why Chosen Over Alternatives |
|---|---|---|
| **Backend & Clinical Engine** | **Python 3.12 + Django 5.2 + Gunicorn** | Python provides native arbitrary-precision `decimal.Decimal` (critical for strict medical lab thresholds like `5.7`), built-in `csv`/`sqlite3`/`hmac`/`hashlib`, and rapid security guarantees (CSRF, Argon2id password hashing, ORM transactions). Heavyweight frameworks or microservices would add operational latency and deployment cost without benefit. |
| **Primary Control & Policy DB** | **PostgreSQL 17/18 + Native Row-Level Security (Supabase)** | Managed PostgreSQL natively enforces database-level tenant isolation (`ENABLE ROW LEVEL SECURITY` across all 16 `intake_*` tables) and `SELECT FOR UPDATE` concurrency serialization across multi-user releases. Running via IPv4 Session Pooler (`aws-0-ap-south-1.pooler.supabase.com`) enables $0 cloud hosting compatibility with Render Free. |
| **Per-Snapshot Clinical Store** | **Isolated Indexed SQLite Artifacts (`event_role_code_person_day`)** | Keeps large normalized clinical event histories (1.89M+ rows) immutably bound to a hashed snapshot (`artifact_sha256`), enabling fast repeatable indexed queries and atomic rollback without polluting shared Postgres tables. |
| **Malware Inspection Sandbox** | **Docker + Pinned ClamAV 1.5.5** | Isolates untrusted file/ZIP parsing inside an ephemeral container (`--network=none`, dropped Linux capabilities) separate from the web process. |
| **Frontend UI & Build** | **React 19 + TypeScript + Vite + Tailwind CSS v4** | Strong static typing across API contracts (`ServiceAdapter`), lazy route code-splitting (`vite.split.config.ts`), low gzip bundle footprint (~78 kB main entry), full WCAG keyboard/ARIA compliance (`axe-core` tested), and instant edge hosting on Vercel. |
| **Testing & QA** | **Django TestCase + Pytest + Vitest + Playwright** | Covers multi-layer guarantees: unit boundaries, 105k–1.89M CSV scale, concurrency/race tests, React component race-condition tests (`Q -> V -> Q`), accessibility audits, and browser E2E automation. |
| **Cloud Hosting ($0 Tier)** | **Vercel (UI) + Render (API) + Supabase (DB)** | Eliminates paid AWS infrastructure while providing HTTPS, managed PostgreSQL TLS, CI/CD auto-deploy from GitHub, and same-origin cookie proxying (`vercel.json`). |

---

## 4. Key Architectural Decisions & Rationale ("Why We Took These Decisions")

1. **Dual-Engine Protected Set Equivalence (`409 verification_failed`) instead of Count-Only Checks (`D14`)**
   - *Why:* Two buggy queries can both return count `66` by coincidence over completely different patients. Hashing/comparing protected patient sets proves structural accuracy across independent evaluators (`evaluate_primary_sql` vs `evaluate_reference_python`).
2. **Aggregate-Only AI Sandbox + Python Numeric Re-Prompt Engine (`ai_summary.py`)**
   - *Why:* LLMs must never touch raw patient rows, database connections, or suppressed `< 10` counts, and must never hallucinate statistics. Python computes every number, sends an allowlisted aggregate JSON to the AI strictly for plain-language/multilingual phrasing, checks every integer in the response, re-prompts once if any ungrounded digit appears, and falls back to deterministic Python phrasing on mismatch or outage.
3. **Pure Dynamic `/models` Discovery Across Undisclosed Multi-Provider Keys**
   - *Why:* Provider model deprecations (e.g., discontinued aliases) break hardcoded apps. Reading neutral slots (`AEGIS_AI_PROVIDER_1_*`, `AEGIS_AI_PROVIDER_2_*`), inferring endpoints from key prefixes when URL is omitted, querying `GET /models`, ranking generically by chat/instruct capabilities & parameter size, quarantining failing/null-content models for 120s, and caching proven fast models eliminates brittle vendor coupling.
4. **Simple Email + Password Default (`AEGIS_SIMPLE_AUTH=1`) with Optional Advanced SMTP/MFA**
   - *Why:* Mandatory SMTP confirmation and TOTP QR codes block quick hackathon evaluator onboarding and break free-tier deployments when SMTP credentials are absent. Moving SMTP/MFA to opt-in strict mode (`AEGIS_SIMPLE_AUTH=0`) delivers one-step web onboarding while keeping 100% of MFA/SMTP security code verified and intact.
5. **Render Same-Origin Vercel Proxy (`vercel.json`) + `CSRF_TRUSTED_ORIGINS` (`settings.py`)**
   - *Why:* Cross-origin `fetch(..., { credentials: "include" })` between `.vercel.app` and `.onrender.com` triggers third-party cookie blocking and CSRF rejections in modern browsers. Rewriting `/api/:path*` cleanly through Vercel makes auth cookies first-party while `CSRF_TRUSTED_ORIGINS` + `SECURE_PROXY_SSL_HEADER` protect POST requests behind Render's TLS proxy.
6. **Separation of Duties (`Owner` vs `Data Manager` vs `Independent Reviewer`)**
   - *Why:* The person who imports data cannot approve their own quality baseline (`POST W/runs/<id>/baseline`) or approve their own terminology package (`POST W/terminology/<id>/approve`). Enforcing this server-side prevents silent self-approval of broken clinical mappings.

---

## 5. Innovative Features Implemented

1. **Zero-Trust AI Phrasing with Automated Numeric Self-Correction:** To our knowledge, few clinical prototypes combine an LLM conversational assistant (`Ask Aegis` + multilingual quality summaries) with a **deterministic Python integer firewall** that programmatically catches hallucinated counts, re-prompts the LLM with exact offending values, and guarantees `0` leaked patient rows or `< 10` counts even under adversarial prompting.
2. **Zero-Config Provider Failover & Auto-Discovery Router:** Automatically converts undisclosed API keys into active endpoints, filters out non-chat/embedding/guard/video models returned by provider `/models` catalogs, recovers from `content: null` reasoning models and CDN `User-Agent` blocks, and seamlessly fails over between providers (verified live across NVIDIA NIM and Groq).
3. **Stateful N-Way Disjoint Differencing Prevention:** Unlike basic `< 10` suppression checks, `disclosure.py` tracks cumulative historical queries per source digest under PostgreSQL row locks (`SELECT FOR UPDATE`) so sequential overlapping queries cannot deduce a hidden small subgroup by subtraction.
4. **Independent Protected-Set Verification & Invariant Date-Shifting:** Guarantees that date-shifted longitudinal timelines preserve exact eligibility and member identity across `1,891,032` synthetic rows with zero symmetric set difference.
5. **Pre-Filter Binding Inventory (`inventory.py`, `MED-002`):** Exposes rare coding conflicts and missing terminology coverage *before* cohort execution hides missing evidence.

---

## 6. Why Each Core & Advanced Feature Was Chosen

- **Plain-Language & Multilingual Quality Explanations (`Quality.tsx` + `Ask Aegis`):** Clinical operations teams and non-technical stakeholders need immediate answers to *"Why were records held (`DT-004`, `OBS-003`) or deleted/rejected (`REF-001`, `DT-001`)?"* and *"Why is this count censored (`< 10`)?"* without reading system JSON logs.
- **Structured Concept Search (`terminology.py`):** Enables researchers to search clinical concepts (e.g., `"diabetes"`, `"metformin"`, `"HbA1c"`) without memorizing SNOMED CT, RxNorm, or LOINC identifiers.
- **Baseline & Terminology Governance UI (`Quality.tsx`, `Datasets.tsx`, `Workspace.tsx`, `DatasetDetail.tsx`):** Closes the full operational loop in the browser—research grants, member role changes, baseline approvals, terminology reviews, and snapshot withdrawals all happen with audit trails rather than raw CLI commands.
- **One-Command Reproducible CLI (`run_demo.py`):** Allows judges and automated graders to reproduce the entire 1.89M-row clinical benchmark and 4 bad-input safety proofs in a single command offline.

---

## 7. Verified Outcomes & Benchmark Metrics

- **Full Clinical Dataset (`clinical data/`, `1,891,032` rows, `340.9 MiB`):** Completed in `212.31s` via `run_demo.py --data-dir "clinical data" --shift-dates --explain` -> **`approved` (`66` distinct patients)**, `date_shift_verification: true` (`symmetric_diff_count: 0`), and live AI plain-language summary (`verified: true`).
- **Automated Regression & Test Coverage:**
  - Backend: **39 Django integration tests** (`15.061s`, `3` PG/Docker opt-in skips), **56 pytest unit/volume tests** (`9.38s`, `105k` CSV pass `0.618s` / normalize `5.397s`), `ruff` & `manage.py check` 0 errors.
  - Frontend: `tsc` strict typechecks clean, **68/68 Vitest tests** (`26.20s`, including `axe-core` accessibility audits and `Ask Aegis` drawer), Vite split production build (`4.40s`, ~78 kB gzipped main bundle).
  - Concurrent Load Stress Suite: **42/42 HTTP burst `200 OK`** (`p50: 374.06 ms`, `p95: 1178.91 ms`), **6/6 concurrent live AI calls `200 OK` & verified**, **0** duplicate redemptions under a 10-thread ticket race.
  - Live Cloud Deployment: `https://aegis-clinical-data-platform.vercel.app/api/v1/ready` verified **`200 {"status": "ready"}`** end-to-end across Vercel → Render → Supabase RLS.

---

## 8. Future Upgrades & Expected Long-Term Outcomes

1. **Dedicated Containerized Worker Node & Encrypted Object Storage (S3 / Cloudflare R2):** Deploy `manage.py intake_worker` + ClamAV `1.5.5` alongside durable object storage so full browser-uploaded datasets trigger live containerized virus scans asynchronously without ephemeral PaaS disk constraints.
2. **Interactive A3 Sensitivity Curves & Attrition Visualizations:** Surface `sensitivity.py`'s threshold sensitivity sweeps and safe attrition waterfalls interactively inside [Research.tsx](frontend/src/pages/Research.tsx) with disclosure-safe suppression overlays.
3. **Formal Differential Privacy Budget Accounting ($\varepsilon$-Privacy Ledger):** Upgrade heuristic n-way set differencing into mathematically composable privacy budgets across multi-researcher workspaces.
4. **Broader Clinical Interoperability (OMOP CDM / HL7 FHIR Bulk Export & Richer Grammar):** Support multi-exposure drug eras, temporal washout windows, negation exclusions, and automated RxNorm hierarchy expansion while preserving dual-engine verification.
5. **Continuous Synthetic Playwright Verification & Video Telemetry (`F1–F3`):** Run scheduled headless Playwright E2E checks across staging builds verifying upload, publish, query, and PDF/CSV export availability continuously.

**Expected Long-Term Outcome:** Transform Aegis from a hackathon prototype into an auditable, zero-trust clinical research fabric where hospitals, public health institutes, and researchers collaborate over sensitive health records with mathematical privacy guarantees, multi-engine accuracy proof, and AI accessibility everyone on a clinical team can trust.
