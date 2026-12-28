# Aegis backend

For the connected client, ordinary research worker, migration 0008 and browser verification, start with [Core integration](../doc/27-core-integration.md). The following instructions cover intake prerequisites.

Start with [current qualification and automated checks](../doc/24-qualification.md). Run `manage.py intake_check --role worker` before starting any worker. Stop on failure. The previous 1.4.6 image is no longer accepted.

C1 accepts a user-selected four-file synthetic dataset through an authenticated Django API. A separate worker verifies transfer integrity and asks a disposable ClamAV container to inspect the exact bytes. Complete inputs can produce a private candidate and per-record disposition ledger. The candidate has no research access. The service can operate independently as an intake and quality workflow.

## Local setup

Use Python 3.12 with the pinned [development requirements](requirements-dev.txt). Start from the repository root in PowerShell. Run the environment creation and secret generation once per installation. For this workspace the virtual environment and migrations have already been created. Restore the same secret values from private storage for every subsequent session.

~~~powershell
$env:UV_CACHE_DIR = Join-Path $PWD '.uv-cache'
if (-not (Test-Path .venv/Scripts/python.exe)) { uv venv --python 3.12 .venv }
uv pip install --python .venv/Scripts/python.exe -r backend/requirements-dev.txt
$env:AEGIS_LOCAL = '1'
$env:AEGIS_SECRET_KEY = & .venv/Scripts/python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
$env:AEGIS_LINKAGE_KEY = & .venv/Scripts/python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
Set-Location -LiteralPath backend
New-Item -ItemType Directory -Path .state -Force
../.venv/Scripts/python.exe manage.py migrate
../.venv/Scripts/python.exe manage.py intake_check --role web
~~~

Save the generated secrets in an authorized local secret store and reuse them for the database and candidate lineage. Losing the linkage secret changes scoped patient keys. Start the worker in a second shell with the same environment using `manage.py intake_worker`. Use `--once` for one queue pass. Run one worker per deployment until concurrent claims and resource limits have been qualified.

SQLite provides a local development and test database in `.state`. Configure PostgreSQL through `AEGIS_DB_NAME`, `AEGIS_DB_USER`, `AEGIS_DB_PASSWORD`, `AEGIS_DB_HOST`, `AEGIS_DB_PORT` and `AEGIS_DB_SSLMODE`. Use verified TLS for hosted access. Configure `AEGIS_HOSTS`, HTTPS and SMTP before evaluating hosted use. Run a production WSGI server with `aegis.wsgi:application`. Local mail writes verification codes to the development console. Keep local configuration on loopback. Access to `AEGIS_STORAGE` and the Django database is restricted to service operators. Review the outstanding deployment checks in the C1 report.

For a new PostgreSQL deployment, run migrations as the database owner. Provision separate non-owning login roles for web and worker. Each inherits only its assigned NOLOGIN group, `aegis_web` or `aegis_worker`. Apply [tenant_policies.sql](db/tenant_policies.sql) once as the migration owner. Grant database connection and schema usage according to the deployment. Keep migration credentials out of the runtime. Use a shared private volume with separate service identities and limit Docker access to the worker.

## Isolated inspection

Build the local image when Docker's Linux engine is ready.

~~~powershell
docker build --file Dockerfile.inspection --tag aegis-inspection:local .
$env:AEGIS_INSPECTION_IMAGE = 'aegis-inspection:local'
New-Item -ItemType Directory -Path .state/signatures -Force
$env:AEGIS_SIGNATURES = (Resolve-Path -LiteralPath .state/signatures).Path
docker run --rm --pull=never --user 0:0 --entrypoint freshclam --mount "type=bind,src=$env:AEGIS_SIGNATURES,dst=/signatures" $env:AEGIS_INSPECTION_IMAGE --user=root --datadir=/signatures --stdout
if ($LASTEXITCODE -ne 0) { throw 'Signature update failed' }
Set-Content -LiteralPath (Join-Path $env:AEGIS_SIGNATURES 'update.ok') -Value 'FreshClam update completed'
../.venv/Scripts/python.exe manage.py intake_check --role worker
~~~

The signatures directory must already contain an operator-maintained ClamAV database. Run FreshClam in a separate trusted updater. Create or touch `update.ok` only after a successful update check against that directory. Give the inspection container read access. Bind the image and signature settings in the worker environment. A missing image, engine or signature check leaves inspection pending. Build and deploy an approved image digest for a qualified environment. See [ClamAV scanning and limits](https://docs.clamav.net/manual/Usage/Scanning.html).

The worker gives the container only the exact attempt input and signature directories. It uses a read-only root, no network, an unprivileged user, dropped Linux capabilities, bounded CPU, RAM, processes, scratch and wall time. Give the web process no access to the Docker socket. Use a dedicated container engine or worker host for deployment and verify the actual controls on that environment.

## Standalone intake without the frontend

Use the same virtual environment, secrets and private data location in the API and worker shells. Keep the worker's Docker privileges and signature directory separate from the web process. For a dedicated private local volume, set `AEGIS_STORAGE` in both processes before running the readiness commands. The preflight checks database migrations, deployment role when using PostgreSQL, scratch writability and at least 4 GiB free. The worker also checks its image, update marker, database files and optional bindings. The live scanner verifies the signature publication time on every job.

From `backend`, start the API with `../.venv/Scripts/python.exe manage.py runserver 127.0.0.1:8000` and start the worker in its own shell with `../.venv/Scripts/python.exe manage.py intake_worker`. In a client shell, replace the example path with the authorized synthetic folder or ZIP.

~~~powershell
../.venv/Scripts/python.exe -m aegis.intake_client "C:\path\to\selected-folder" --register --synthetic --name "Local intake" --source "Coherent synthetic CSV" --purpose "C1 verification" --profile coherent_csv --wait 1500
~~~

The local client talks only to 127.0.0.1. It selects the four named files, hashes the contents and uploads through the same authenticated API used by the browser. With `--register`, enter the code shown by the local mail backend and set a password. Save the displayed authenticator seed and recovery codes privately. Keep registration and MFA enrollment out of demo recordings. For later runs omit `--register`. Select an organization with `--workspace` and an existing dataset lineage with `--dataset` when appropriate.

After a disconnection, reuse the printed `--request-id` and unchanged file selection and metadata. The service rejects a changed manifest for the same key. A completed reservation returns the existing state. The command exits 0 for a private candidate or accepted comparison baseline, 2 for other returned states and 1 for a service or input error. The default wait is zero. An asynchronous job can be revisited with its request ID.

## API walkthrough

Every route starts with `/api/v1`. State-changing requests use the session cookie and `X-CSRFToken` from `GET /session`. Supply cookie handling and never include secrets or private values in captured logs.

| Operation | Request contract | Result |
|---|---|---|
| Register and verify | POST `/auth/signup` with email, then POST `/auth/verify` with emailed token and chosen password | Verified account and personal workspace |
| Sign in and establish MFA | POST `/auth/login`, POST `/auth/mfa/setup` with password for first enrollment, then POST `/auth/mfa/confirm` with six digits | Revocable session. Workspace reads and writes require MFA. Renew CSRF after login. |
| MFA recovery | Save the ten one-time recovery codes displayed at first enrollment. After password sign-in, POST `/auth/mfa/recovery` with an unused code. | MFA-confirmed session. Consumed code cannot be reused. |
| Workspaces | GET or POST `/workspaces` | Authorized workspace list or limited organization |
| Internal invitations | POST `/workspaces/{workspace}/invitations`, POST `/invitations/accept`, POST `…/invitations/{id}/revoke` | MFA-protected internal membership tied to the intended verified address and current inviter |
| Password recovery | POST `/auth/recover`, then POST `/auth/recover/confirm` with email, token and new password | New password invalidates existing sessions and preserves MFA |
| Upload reservation | POST `/workspaces/{workspace}/uploads` with name or dataset_id, synthetic true, source, purpose, profile and files. Supply a stable `Idempotency-Key` across retries. | 24-hour session and 8 MiB part size. Identical authenticated retries return the same reservation. |
| Part authorization and transfer | POST `/workspaces/{workspace}/uploads/{id}/parts/authorize` with role, one-based number and sha256. PUT `…/parts` with the token in `Upload-Authorization` and exact bytes | Verified receipt |
| Progress and completion | GET `/workspaces/{workspace}/uploads/{id}`, POST `…/complete` | Ordered receipts, missing parts or idempotent queue acknowledgement |
| Cancel and retry | POST `…/cancel` or `…/retry` | Cancellation or bounded retry of a pending inspection |
| Dataset and quality | GET `/workspaces/{workspace}/datasets`, GET `…/datasets/{dataset}`, GET `…/runs/{id}/quality` | Version metadata and authorized operator diagnostics |
| Quality baseline | POST `/workspaces/{workspace}/runs/{id}/baseline` with `{"confirm":true}` | A different workspace reviewer with recent MFA can accept a clean candidate for future quality comparisons. |
| Erasure | DELETE `…/datasets/{dataset}` with `{"confirm":true}` as owner | Immediate access removal and queued cleanup |
| Sign out | POST `/auth/logout` | Revoked session |

Upload file keys must be exactly `patients.csv`, `conditions.csv`, `medications.csv` and `observations.csv`, or `archive.zip` containing the four. Each manifest entry uses `size` in bytes and a lowercase SHA-256 `sha256`. `explicit_systems` requires supplied compatible SYSTEM fields. Use `coherent_csv` only for the declared synthetic source with the built-in system bindings. The declaration is provenance metadata. The operator must establish whether source evidence supports it.

These workspace-qualified C1 endpoints are the implemented service surface. The broader [interface specification](../doc/12-interfaces.md) includes proposed operations for later parts. The response `candidate` indicates a sealed private artifact. `review_required` adds unresolved integrity findings. Neither state activates a snapshot.

## Quality and recovery

Only the worker reads `AEGIS_BINDINGS`, an optional operator-managed UTF-8 JSON file with a matching `AEGIS_BINDINGS_SHA256`. Pin a reviewed package outside the upload directory. The optional `numeric` map binds a test code to a list containing the canonical unit first and accepted equivalent spellings after it. The `categorical` map binds test codes to dictionaries from allowed input labels to controlled output codes. The optional `medications` map binds product codes to reviewed description spellings for uncertainty checks. The built-in 4548-4 mapping always requires literal %. Retain separate approval evidence for every package. The digest checks identity only.

The worker compares quality against the latest prior independently accepted baseline for the same dataset, profile, binding digest and ruleset. First imports still receive absolute checks. Every import keeps its own immutable identifier. Review items require corrected input or a reviewed configuration and a fresh import. Automated publication and answer calculation are outside C1.

| State or error | Operator action |
|---|---|
| 507 storage_capacity | The reservation or part write stopped. Restore free space and reuse the same request ID. A failed write creates no receipt. A pending worker with this reason requires a job retry. |
| 503 storage_unavailable | Check the private volume mount and permissions before resuming. Use the same storage location for web and worker. |
| 409 incomplete_transfer | Request missing part numbers and renew permissions for those parts. |
| inspection_pending | Restore scanner availability, signatures or storage. Retry with the same grant for up to three total attempts. Inspect operator_review_required after exhaustion. |
| blocked | Inspect the safe reason. Correct the source or manifest and make a fresh reservation. |
| review_required | Inspect the aggregate findings. A review hold prevents baseline approval. |
| deletion_pending | The worker removes the live artifacts on its next eligible sweep, after active work exits or the lease expires. Account for retained backups independently. |

An import reservation budgets two copies of the transfer and four times the maximum estimated expanded size, plus 64 MiB of control space. The worker repeats the free-space check before assembly. Plan additional capacity for any concurrent workloads. Workspace ceilings are 20 datasets, 10 retained versions per dataset, 5 active or waiting uploads and 8 GiB of reserved source bytes. Monitor actual disk use alongside those logical limits.

## Tests

From `backend` with the same environment, run `../.venv/Scripts/python.exe -m pytest -q`, `../.venv/Scripts/python.exe manage.py test intake` and `../.venv/Scripts/python.exe manage.py check`. The service tests use tiny test-owned temporary fixtures and explicitly injected scan decisions. See the [C1 verification report](../doc/23-core-c1.md) for what has been exercised and which checks require a qualified environment.

For the PostgreSQL policy fixture, set `AEGIS_TEST_RLS=1` only against a disposable PostgreSQL cluster where the test owner can provision temporary roles. Use the database settings above with a test owner allowed to create a test database. Do not point tests at a shared or production database. The fixture creates its two group roles during the test. For the scanner smoke tests, set `AEGIS_LIVE_SCAN` to the local inspection image tag and `AEGIS_SIGNATURES` to the updated signature directory. Run both the Django and pytest commands from a process that can access Docker. Verify the output includes the real scanner and restricted-role cases without skips.

Enable the temporary 105,000-record normalization stress test with `AEGIS_VOLUME_TEST=1`. It reuses the existing test record with distinct event ordinals and repeated copies. It runs only inside the test temporary directory. The command `../.venv/Scripts/python.exe -m pytest -s -q tests/test_volume.py` prints processing time and artifact bytes. On Windows, optional psutil also reports peak process working set.
