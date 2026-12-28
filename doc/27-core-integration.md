# Core integration audit and verification

> Historical integration evidence. The [later independent audit](../tasks/independent-judge-review.md) found the unchanged source did not publish. Follow [T13–T16](../tasks/acceptance.md) for the new one-command, browser, operational and packaging gates.

[Roadmap](21-roadmap.md) · [Target behavior](25-feature-integration.md) · [Test definitions](14-verification.md) · [Backend](../backend/README.md) · [Frontend](../frontend/README.md)

**Verdict.** The supplied frontend and backend were incompatible at intake. They now work together locally for the ordinary research journey. This is an integration checkpoint, not acceptance for real deployments. No user dataset was selected or accessed. No cloud service was deployed. A1 certification and later modules remain outside this work.

## Architecture and compatibility

The client uses React and TypeScript. Vite builds separate page chunks and forwards API requests to Django. Authentication uses server sessions and CSRF with a same-origin browser path. PostgreSQL holds the control, snapshot, execution and release records. Separate worker processing handles the upload, sealed candidate, publication and queued evaluation. Development SQLite and the standalone folder command are local paths. Check [route definitions](../backend/aegis/urls.py) against [the live adapter](../frontend/src/service/live.ts) whenever either changes.

In this table W expands to `/api/v1/workspaces/{workspace_id}`. Other service routes start with `/api/v1`.

| Area | Difference found and implemented resolution | Evidence or remaining limit |
|---|---|---|
| Entry and navigation | The preview originally exposed a harness link and a single-file build. Normal npm commands now select the split configuration with history routing, no public harness directory and no harness link. | Production build, isolation checks and component tests. Full visual parity with all four references and device performance still need review. |
| Identity | GET /session can return a null user and csrf_token. Send X-CSRFToken on writes, refresh after login, obtain workspaces only after MFA. Send name and email at signup, choose password with verification token. Enroll using the authenticator setup key, confirm and save one-use recovery codes. | Real browser signup, verification, login and enrollment passed using a temporary mail outbox. External email delivery remains untested. |
| Workspace and account | Normalize workspace_id and workspace__name into the view model. Scope URLs to the selected membership. Added account profile and password handling, invitation inspection and owner settings. | API authorization still decides each operation. Role editing, individual session revocation and a complete organization-management UI remain unavailable. |
| Transfers | Instead of an external signed destination, reserve the manifest at W/uploads. Hash files incrementally in 1 MiB chunks. Request one-based part permissions with SHA-256 and PUT the bytes to the same workspace using Upload-Authorization. Check receipts and use POST for cancellation. | Browser upload with real byte verification passed. Unit tests exercise interruption. The UI retains transfer selection in memory. A closed tab loses that selection. |
| Inspection and quality | W/runs/{import}/quality supplies source dispositions, findings, inspection metadata and current status. A worker rechecks digests and rejects a mismatched version. | The browser test injects a test inspection decision. Antivirus, real signature freshness and sandbox throughput are separate gates. The client does not expose all baseline or terminology approval operations. |
| Publication | POST W/runs/{import}/publish with the expected prior pointer and ordinary profile. Poll staging before showing the active snapshot. A locked staging job prevents competing workers from loading the same candidate. SQLite opens candidate paths as escaped file URIs, including Windows paths with special characters. | Publication and ordinary profile passed. The browser currently uses the configured terminology default. Review dictionary approval and coverage before relying on any result. |
| Questions | Snapshot-specific concepts use diagnosis, exposure and observation domains. The template maps metformin to an ingredient, preserving combination products. Thresholds stay decimal strings. Unchanged saved criteria use the revision execute endpoint. Edited criteria call W/query/count with a fresh definition. | Browser search, save and exact revision execution passed. The editor currently exposes the three-domain template. The API supports additional shapes. Reopening a saved question requires selecting its dataset and snapshot. |
| Jobs and results | W/runs distinguishes import and execution. The adapter polls status then retrieves W/executions/{id}/result separately. Browser requests prefer queued execution. A withdrawn snapshot blocks cached release. Queued evaluation checks the pinned terminology digest before proceeding. | Browser observed the expected test count, then stale state on edit and suppression after a higher threshold. Full overload, polling cancellation and concurrent release qualification remain open. |
| Reports | Export creates a report, issues a ticket under W/reports/{id}/tickets and posts it to W/downloads. Accept an attachment only. Migration 0008 binds tickets to the issuing session. Old unbound tickets must be reissued. | CSV content, report lookup, ticket reuse, cross-session denial, policy change and withdrawal covered. Validate interruptions and permission changes during delivery on the hosted infrastructure. |

## Reproduce the checks

From the root in PowerShell, install Python 3.12 dependencies as described in the [backend guide](../backend/README.md). Use Node 24 and npm 11 for the tested client setup. Never point automated checks at a shared database.

~~~powershell
.venv/Scripts/python.exe backend/verify_c1.py
Set-Location frontend
npm ci
npm run typecheck
npx tsc -p tsconfig.test.json
npm run build
npm test -- --maxWorkers=2
Set-Location ../backend
~~~

For the complete database test, configure a disposable PostgreSQL cluster on loopback and set the six AEGIS_DB settings from the backend guide. The test database creator must be able to create a test database and test roles. Use separate, ephemeral keys. Do not use the test database owner for running the application. With the current directory at backend, use the following in that test shell.

~~~powershell
$env:AEGIS_LOCAL='1'
$env:AEGIS_SECRET_KEY = & ../.venv/Scripts/python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
$env:AEGIS_LINKAGE_KEY = & ../.venv/Scripts/python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
$env:AEGIS_TEST_RLS='1'
$env:AEGIS_BROWSER_TEST='1'
$env:AEGIS_BROWSER_CHANNEL='msedge'
../.venv/Scripts/python.exe manage.py test intake
~~~

The [browser test](../backend/intake/test_browser.py) launches the [headless browser script](../frontend/scripts/core-live.mjs) using the built frontend, an ephemeral Vite preview port and a live Django test server. It uses only test-owned temporary data. Set AEGIS_BROWSER_CHANNEL to an installed supported browser channel as needed. The browser test always isolates scanner behavior. Run the [separate live scanner suite](24-qualification.md) with a supported image and current signatures. The older case counts there predate C2 and C3.

## Observed outcomes

| Suite | Observed result |
|---|---|
| Client | TypeScript checks for app and tests passed. Vite produced the split build. 67 Vitest checks passed (including server-capability UI gating and `createLiveAdapter` check). |
| PostgreSQL 18 on loopback with Edge | 32 of 33 Django tests passed in 56.461 seconds. One real scanner test skipped. Restricted-role tests exercised publication, `ResearchGrant` RLS isolation, capability denial, evaluation, withheld release and tenant switching. Restricted `intake_check` verified `0009` + `tenant_policies.sql`. |
| Local SQLite | 30 of 33 Django tests passed (`13.647s`). Browser, PostgreSQL role and live scanner cases skipped in this profile. The folder CLI and repeated use passed with test inspection. Hosted CLI fails closed (`2`, `hosted_cli_unavailable`) when `LOCAL=False` or PostgreSQL. |
| Processing | 38 pytest cases passed, three live container cases skipped (`10.57s`). The 105,000-observation fixture took 0.691 seconds to parse and 7.401 seconds to normalize (`14,524,416` bytes). |
| Build and checks | Ruff, Django checks and migration consistency passed. Deployment checks still warn about HSTS subdomains and preload. The main JS bundle was about 76 kB compressed. The lazy 3D scene was about 520 kB before compression and 133 kB compressed, above Vite's raw chunk warning threshold. |

These suites overlap. The original 75 acceptance cases are a different register. Do not sum repeat runs or report full acceptance. The first browser run lost a session during concurrent requests. Session renewal now occurs at most once a minute on successful authenticated API traffic. The later PostgreSQL browser runs passed. This does not establish concurrent capacity.

## Operate locally

Use separate fresh service shells with the same persistent secrets and private storage configured per the [operating guide](../backend/README.md). Back up any existing database before upgrading. Apply migrations as the owner through 0010. Added `POST W/datasets/{id}/archive`, `POST W/datasets/{id}/restore`, `GET /api/v1/ready`, local `explanation` + `can_approve_baseline` in `quality`, correction uploads (`?dataset=`), and round-robin worker dispatch. Latest SQLite/unit verification: `36` Django tests (`33 OK, 3 skipped`), `38` pytest (`3 skipped`, 105k volume `CSV 0.536s / normalize 5.389s`), and `67` Vitest tests (`vite build` clean). For PostgreSQL apply the correct role policies and use separate web and worker identities. Install an approved terminology package and qualify the scanner. Run both readiness probes. Start the Django API on 127.0.0.1 port 8000 and one intake_worker, then run npm run dev from frontend. Open the loopback URL printed by Vite. For a built client use npm run preview. Never enable the fixture adapter or test scanner in a service process.

**Open release gates.** Stage `1.02` live scanner qualification **passed** (`aegis-inspection:local`, pinned `clamav/clamav-debian:1.5_base@sha256:393e35d9bfa0bad89732073c2cff6d9ea73a31bb80d85207672b26fbf29c02de`, `ClamAV 1.5.5/28223`, `freshclam` signatures + `update.ok`; `intake_check --role worker` 5/5 `ok`, `pytest tests/test_live_inspection.py` 3/3 passed, Django `test_end_to_end_with_real_scanner` OK). Full read-only `clinical data/` (340.9 MB, `1,891,032` rows) scanned `clear` in `149.09s` and normalized in `159.31s` (`310,366,208` B artifact), properly holding for review: `70` held rows in `medications.csv` and `159/161` unknown medication bindings (`292,012/371,210` rows, `critical_complete: false`) under `BUILTIN_DRAFT`. Validate independent terminology approval, held-row disposition, controlled EICAR signal (`P13`), deployment/restore, simultaneous admissions, overlapping disclosure decisions, and sustained load before release or challenge certification.

**Known scope gaps.** Dataset and run views filter bounded service lists. Full cursor pagination, complete attempt histories, archive controls, session/device management, approval screens, stronger project-scoped permissions, cross-channel privacy review and deployment verification are still incomplete. The UI supports the primary synthetic flow. It does not yet expose all planned operations. Do not publish the system as production-ready.
