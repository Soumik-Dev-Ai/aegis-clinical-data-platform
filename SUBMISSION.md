# Aegis — Mini Clinical Data Platform (One-Page Submission Summary)

## 1. Quickstart (One Command, No Hardcoded IDs or Data)

```powershell
# Run on any folder with patients.csv, conditions.csv, medications.csv, observations.csv
.venv\Scripts\python.exe run_demo.py --data-dir "clinical data"

# Run the 4 built-in bad-input safety demonstrations
.venv\Scripts\python.exe run_demo.py --bad-inputs

# Ask a different typed question (reuses the same engine, no code edits)
.venv\Scripts\python.exe run_demo.py --data-dir "another folder" --question my_question.json

# Optional A1 date-shifting invariance + A2 plain-language summary (uses AEGIS_AI_API_KEY if set, else local fallback)
.venv\Scripts\python.exe run_demo.py --data-dir "clinical data" --shift-dates --explain
```

*(Full multi-tenant web mode with PostgreSQL 18 RLS, React/Vite UI, MFA, and live ClamAV 1.5.5 container scanning is documented in `backend/README.md` and `doc/27-core-integration.md`.)*

---

## 2. Design & Mandatory Answer

**Question:** Distinct patients aged ≥18 at their **first** metformin prescription, with SNOMED CT `44054006` (any date), and LOINC `4548-4` HbA1c strictly `> 5.7%` on a later written calendar day.  
**Result on the Coherent synthetic dataset (`340.9 MiB`, `1,891,032` rows):** **`66`** (verified identically across `evaluate_primary_sql`, `evaluate_reference_python`, and an independent raw-CSV oracle).

| File | Total | Accepted | Duplicate | Held | Notes |
|---|---:|---:|---:|---:|---|
| `patients.csv` | 3,539 | 3,539 | 0 | 0 | Mixed-case `Id` mapped; names/addresses dropped; HMAC-SHA256 scoped pseudonyms |
| `conditions.csv` | 35,874 | 35,874 | 0 | 0 | `382` patients with `44054006`; `152` distinct codes inventoried |
| `medications.csv` | 371,210 | 370,999 | 0 | 211 | `70` `DT-003` (`STOP < START`, isolated in `provisional_start`, 0 metformin) + `141` `DT-004` (`START > DEATHDATE`); `215` patients on metformin `860975` |
| `observations.csv` | 1,480,409 | 1,477,079 | 1,249 | 2,081 | `31,234` LOINC `4548-4` (100% `%`); `1,449,175` non-HbA1c preserved as source-only typed events; `2,081` `DT-004` post-death held |

**Normalization & Privacy Rules:**
- **Dates:** Written calendar day preserved (UTC offsets never shift dates); Feb 29 turns 18 on Mar 1 in non-leap years; age checked at earliest exposure *before* filtering refills.
- **Decimals:** Exact `Decimal` arithmetic (`5.700000000000000001 > 5.7`, `5.70` excluded).
- **Privacy:** Zero raw IDs, names, addresses, or rows in outputs; counts `< 10` return uniform `suppressed` payload; **multi-query differencing defense is actually coded** (bidirectional set-difference + n-way disjoint subset remainder check + PostgreSQL `SELECT FOR UPDATE` `P04` serialization across concurrent releases + cross-dataset `source_digest` history).

**One Feature of Our Own:** Dual independent evaluation comparing **protected member sets** (not just counts — equal-sized wrong cohorts fail closed with `409 verification_failed`), paired with a pre-filter keyed binding inventory (`binding_inventory`) so rare unmapped codes or label conflicts cannot hide behind averages.

---

## 3. Bad-Input Tests (`run_demo.py --bad-inputs`)
1. **Wrong HbA1c unit (`mmol/mol`)** → held as `OBS-003`; cohort suppressed (`0 < 10`).
2. **Impossible date (`2020-02-30`)** → rejected as `DT-001`; logged in ledger, no silent drop.
3. **Unknown `PATIENT` ID (`GHOST-999`)** → rejected as `REF-001`; no orphan admitted.
4. **Single-patient probe (`HbA1c > 19.0%`)** → uniformly withheld (`suppressed`, never reveals `1`).

*(Additional verified security checks: base64 EICAR blocked as `threat_detected` inside `--network=none` ClamAV `1.5.5` container; 13/13 zip-slip/bomb/encrypted ZIP cases rejected; CSV formula neutralization `P16`.)*

---

## 4. Verification Snapshot
- **Backend (`verify_c1.py`):** `ruff` clean, `manage.py check` 0 issues, **37 Django tests (34 OK, 3 opt-in skips)**, **52 pytest (3 opt-in skips)**, 105k volume (`CSV 0.689s, normalize 5.068s`).
- **PostgreSQL 18.6 + RLS + Edge:** `intake_check --role web|worker` 5/5 `ok`, `P04` concurrent `commit_release` serialized with 0 deadlocks, Edge E2E browser flow passed.
- **Frontend:** `tsc` clean, Vite split build clean (`index-*.js` `76.07 kB` gzip), **67/67 Vitest passed**.

---

## 5. Limits, What We Left Out & Why
- **Date shifting (`A1`) & LLM quality prose (`A2`)**: Kept out of Core to keep counts deterministic, avoid external API keys/PII egress, and preserve fast reproducibility.
- **Hosted cloud deployment**: Not deployed publicly (free serverless tiers lack 4 GiB disk + ClamAV RAM); ready for a single free Linux VM (Docker + PostgreSQL + Caddy) without AWS cost.
- **Artifact size**: Preserving all `1.48M` typed observations grew `candidate.sqlite3` from `310 MB` → `623 MB` (`172.55s`); acceptable for full auditability, indexed via `event_role_code_person_day`.

---

## 6. Candid AI-Use Log
- **Used AI for:** Scaffolding Django/React integration, generating boundary tests (`R01–R16`), parallel multi-track load/RLS/contract verification, diagnosing Windows Docker Desktop service lockups, and drafting documentation.
- **What AI got wrong / what we caught & fixed:**
  1. *3-way disjoint disclosure leak:* Initial `evaluate_multi_cell_release` checked 1-way & 2-way disjoint subsets only (`50 - (15+15+15) = 5 < 10` leaked the 3rd cell). Caught by Track C stress test; replaced with n-way disjoint union check.
  2. *Unredacted fallback strings:* `explain_failure()` echoed unknown `reason`/`status` values verbatim. Caught by Track C; locked fallback to `"unknown"`.
  3. *Debian ClamAV version:* `Dockerfile.inspection` used `python:3.12-slim-bookworm` (`clamav 1.4.6` < policy `1.4.7+`/`1.5.5+`). Replaced with digest-pinned `clamav/clamav-debian:1.5_base` (`ClamAV 1.5.5`).
  4. *Frontend contract gaps:* Correction uploads required `form.name` even when `datasetId` was set; `live.ts` didn't clear `aegis.upload:*` or capabilities on `401`/logout; `restoreDataset` and `d.archived` weren't wired. Caught by Track D and fixed.
  5. *Slow reference evaluator:* `evaluate_reference_python` streamed all `410k+` events unconditionally (`1.45s`). Added targeted `Q(role, code)` filter while keeping Python logic independent of SQL aggregation.
  6. *Rejected suggestion:* Declined adding an LLM into error counting/query execution to eliminate hallucination, API-key friction, and clinical data egress.
