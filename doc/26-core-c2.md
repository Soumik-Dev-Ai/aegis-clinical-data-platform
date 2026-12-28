# Core C2 implementation and verification

**Historical checkpoint.** The [integration report](27-core-integration.md) supersedes the integration hold and describes later database and browser checks.

[Development roadmap](21-roadmap.md) · [Qualification status](24-qualification.md) · [Feature integration guide](25-feature-integration.md) · [Core C1](23-core-c1.md)

**C2 backend is implemented for local verification under explicit owner authorization.** C1 live scanner, storage capacity, PostgreSQL RLS execution, and user-selected full-file acceptance remain open. C3 frontend synchronization is held until explicit owner instruction. No production readiness or A1 challenge certification is claimed.

## Module walkthrough

| Module | Entry point and design choice | Verification |
|---|---|---|
| Terminology & catalog | [terminology.py](../backend/aegis/terminology.py) validates immutable packages (`diagnosis`, `medications`, `observations`), computes SHA-256 digests, assesses row and distinct-binding coverage, and searches approved concepts without patient counts. Supports `AEGIS_TERMINOLOGY`/`AEGIS_TERMINOLOGY_SHA256` and two-person API approval (`TerminologyPackage`). | Unit tests cover coverage denominators, pinned digest validation, tamper rejection, and catalog ranking. Integration tests verify two-person approval (`403` self-approval, `200` independent reviewer). |
| Publication & snapshot staging | [publish.py](../backend/aegis/publish.py) streams sealed `candidate.sqlite3` rows into `SnapshotPatient`, `SnapshotEvent`, and `SnapshotEvidenceGap` in 5,000-row batches (`bulk_create`), checks unresolved ledger entries, computes domain capabilities, and flips `Dataset.active_snapshot` atomically with `expected_previous_id` conflict protection. | Verified stale-pointer `409` preservation of prior active snapshot, withdrawal on dataset deletion, and 1,200-patient / 4,800-event batch streaming. |
| Research engine | [research.py](../backend/aegis/research.py) validates typed JSON definitions (`validate_definition`), checks `SnapshotEvidenceGap` impact (`assess_evidence` / DEC-R25), and runs both person-grain SQL (`evaluate_primary_sql`) and independent row-streaming Python (`evaluate_reference_python`). Uses `Decimal(value_text)` alongside `NUMERIC(38,18)` to preserve 18-decimal precision on SQLite and PostgreSQL. | Verified R01–R16 boundaries (age at earliest exposure before adult refill, 18th fractional digit `5.700000000000000001 > 5.7`, written calendar day with offset timestamps, same-day exclusion, combination drug `861819`, Feb 29 -> Mar 1 leap-day rule, `MED-001` evidence hold vs `G13` unrelated diagnosis pass, and `409 verification_failed` on mock disagreement). |
| Disclosure & reports | [disclosure.py](../backend/aegis/disclosure.py) serializes release commits per dataset scope (`Workspace` + `Dataset` row locks), enforces minimum floor `>= 10`, checks pairwise set differences (`len(A - B)` and `len(B - A)`) against prior approved cohorts, and provides multi-cell prioritization (`evaluate_multi_cell_release`). [reports.py](../backend/aegis/reports.py) builds allowlisted reports and formula-safe CSV exports (`P16`). | Verified `0..9` uniform suppression, `G10` multi-cell prioritization (`110/54/50` and disjoint `20`s in `41`), `G17` floor elevation `10 -> 20` withholding `15` on report/download, `G02` 60s single-use download tickets, and CSV formula escaping. |
| Worker, C3-ready API & CLI | [study.py](../backend/intake/study.py) and [urls.py](../backend/aegis/urls.py) expose workspace-qualified endpoints for terminology, snapshot publish/withdraw/concepts, validation, saved revisions, `DEC-R29` calibrated `query/count`, unified `/runs`, `/reports`, `/tickets`, and `/downloads`. [worker.py](../backend/intake/worker.py) executes staged publications and queued executions. [cli.py](../backend/aegis/cli.py) implements `python -m aegis run --data-dir ...`. | Verified `DEC-R29` queuing (`< 30` runs -> `202`) vs calibrated inline execution (`30` runs <= 750ms -> `200`), `Idempotency-Key` replay/conflict, unified `/runs`, `profile="challenge"` `422 certification_unavailable` refusal, and folder-with-spaces CLI execution & snapshot reuse. |

## Ponytail engineering notes

- **Reused**: Existing Django auth/MFA/CSRF/RLS pipeline (`intake/accounts.py`, `intake/access.py`, `intake/http.py`), `exact_number` from `aegis/normalize.py`, `CODE` regex from `aegis/quality.py`, `select_input` from `aegis/intake_client.py`, and stdlib `zlib`/`decimal`/`csv`/`sqlite3`. Zero new Python dependencies were added.
- **Avoided**: Separate microservices, third-party query builders, or client-side calculation. Stored `cohort_blob` as zlib-compressed sorted 32-byte keys for fast set-diff checks without an extra join table.
- **Known limits & revisit triggers**:
  - `SnapshotPatient`/`SnapshotEvent` use Django ORM bulk batches over `candidate.sqlite3`. Revisit with PostgreSQL `COPY` / Polars if ingestion throughput on 10M-row datasets requires it.
  - `evaluate_primary_sql` avoids SQLite's bind-parameter limit by skipping `person__in` when candidate count > 500 and filtering in Python over the indexed `(snapshot, role, code)` scan. Measure actual PostgreSQL query plans under `AEGIS_TEST_RLS=1`.
  - `profile="challenge"` (A1 date shifting and independent certification) remains explicitly refused (`422 certification_unavailable`) until A1 is authorized.

## Observed verification on this revision

Executed via `.venv/Scripts/python.exe backend/verify_c1.py` (SQLite, `AEGIS_LOCAL=1`, `AEGIS_VOLUME_TEST=1`):

- `ruff check .`: passed (0 errors).
- `manage.py check`: passed (0 issues).
- `manage.py makemigrations --check --dry-run`: passed (no drift after `0007_dataset_history_generation_and_more.py`).
- `manage.py test intake`: **29 tests run, 27 passed, 2 skipped** (`PostgreSQLPolicyTests` requires `AEGIS_TEST_RLS=1`; `test_end_to_end_with_real_scanner` requires `AEGIS_LIVE_SCAN`).
- `pytest -q -s`: **37 passed, 3 skipped** in 11.50s (3 live-container cases skipped; 105,000-record volume test: CSV pass 0.754s, normalize 7.481s, artifact 14,524,416 bytes).
- `manage.py check --deploy`: passed with expected `security.W005` / `security.W021` warnings only.
- `python -m aegis run --help`: passed.

### Remaining open checks before claiming readiness

1. Resolve all open C1 items in [qualification](24-qualification.md) (ClamAV `1.4.7+`/`1.5.5+` image rebuild, FreshClam signatures, >= 4 GiB storage, `AEGIS_TEST_RLS=1` and `AEGIS_LIVE_SCAN` zero-skip run, user-selected synthetic dataset run).
2. Run `db/tenant_policies.sql` and `PostgreSQLPolicyTests` (`AEGIS_TEST_RLS=1`) on a disposable PostgreSQL cluster to verify C2 table policies (`intake_snapshot*`, `intake_researchexecution`, `intake_releasedecision`, `intake_report`, `intake_downloadticket`, `intake_terminologypackage`).
3. Synchronize the separate C3 React frontend against the workspace-qualified `/api/v1/workspaces/{id}/...` endpoints upon owner instruction.
