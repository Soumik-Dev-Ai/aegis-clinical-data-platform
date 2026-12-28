# C1 qualification and agent restart instructions

**Decision — C1 remains open.** This report supersedes older test counts for the current revision. Start with the [standalone roadmap](21-roadmap.md). The owner handles storage and the actual synthetic input. Never read local private folders or fetch data. Keep C2, frontend implementation and external deployment out of this assignment.

## Reproduce from a clean checkout

Use Python 3.12. From the project root in PowerShell, install the pinned development set in a dedicated environment. No cloud credentials or user data are needed.

~~~powershell
uv venv --python 3.12 .venv
uv pip install --python .venv/Scripts/python.exe -r backend/requirements-dev.txt
uv pip check --python .venv/Scripts/python.exe
.venv/Scripts/python.exe backend/verify_c1.py
~~~

The script clears inherited Aegis and Django settings in child processes, generates throwaway test keys and runs lint, framework checks, migration drift detection, SQLite service tests, pytest with volume enabled and a deployment configuration check. A failed command stops the run. Skips and deployment warnings still need review. Use this command for the local CI job. Never let this job grant production approval.

## Evidence from this revision

| Check | Outcome and interpretation |
|---|---|
| Django service | PostgreSQL 16.15 passed 23 of 24 including restricted roles on a reused connection. SQLite passed 22 of 24 with the policy test and live scanner skipped. Do not add repeat counts. |
| Processing | 33 passed and three live container cases skipped. Five engine-version cases use simulated verdicts. The 105,000-record test took 0.534 seconds to parse and 5.290 seconds to normalize. The artifact was 14,524,416 bytes. No inference about the owner's dataset. |
| Restore | Applied migrations in a disposable loopback PostgreSQL container, made a custom-format dump, restored into a new database with error checking and verified 21 migration records and no outstanding migrations. Removed the container. This covered the empty schema only. |
| Settings | Frame denial and private no-store headers passed. Hosted database connections now force verify-full with a five-second connection timeout. Django reported only W005 and W021 by default. A configuration-only test with both HSTS options enabled reported no warnings. Actual domain and TLS remain unverified. |
| Integrity | Direct CSVs now compare inspected hashes to reserved digests in memory and read the actual files once before and once after normalization. This removes one complete read per direct input. The altered-input test still blocked promotion. ZIP integrity checks stay separate. |
| Scanner | Worker readiness refused the installed ClamAV 1.4.6 image. The previous successful smoke run predates the stricter policy. No current successful live scan is claimed. |
| Static checks | Ruff and migration drift checks passed. |

## Remaining work in order

Worker startup now runs the image probe in local mode and the full worker readiness command in hosted mode. Failed readiness stops the command before job selection. Supervise restarts and monitor queued cleanup while the service is offline.

1. **Scanner operator.** Rebuild from backend with a patched package and a reviewed base image. The [ClamAV release notice](https://blog.clamav.net/2026/11/clamav-155-147-security-patch-release.html) informs the minimum accepted versions of 1.4.7 on the 1.4 branch and 1.5.5 on 1.5. Other branches need review. Check newer advisories before hosting. Rebuild even if the old image tag exists. Use a reviewed immutable image digest for hosting. Follow [setup](../backend/README.md) for FreshClam, the update marker and both readiness probes. If the package source still resolves to an older engine, keep intake offline. Never lower the threshold. A stale local image may lack the pre-scan check, so enforce successful readiness before starting the worker.
2. **Integration agent.** Use the manual test commands in the operator guide with a disposable PostgreSQL cluster, AEGIS_TEST_RLS=1, AEGIS_LIVE_SCAN, AEGIS_SIGNATURES and AEGIS_VOLUME_TEST=1. The local verification script intentionally ignores these. Require 24 Django and 36 pytest cases with zero skips on this revision. Demonstrate CSV, ZIP, missing signatures and authenticated upload to a private candidate. Exercise stale signatures, controlled detection, service timeouts and all limit boundaries separately.
3. **Operations agent.** In an authorized isolated environment confirm real HTTPS, verified DB TLS, SMTP delivery, role separation, private shared-volume access, monitoring and secrets management. Keep AEGIS_HSTS_SUBDOMAINS and AEGIS_HSTS_PRELOAD unset unless the domain owner has verified all affected hosts and accepted the policy. Test two simultaneous reservations with one request ID, cancellation during inspection, grant revocation and worker death after assembly. Require one reservation, no stale commit and orphan cleanup. Measure latency, error rate, queue wait, disk and memory under concurrent workloads. Use one worker until measured otherwise.
4. **Recovery agent.** Stop writes, capture matched database and protected-volume backups and preserve role and key references separately. Restore into a disconnected environment. Verify migration state, row policies, audit continuity, all retained checksums and deletion tombstones. Reject old sessions, recheck grants and scan age before resuming. Record elapsed recovery time and any loss. On failure keep the restored service offline and preserve the known-good environment.
5. **Owner and reviewer.** After storage and user-selected input are available, finish the [source checklist](23-core-c1.md) and 26 C1 cases in [verification](14-verification.md). Document unresolved scope including MFA replacement, multi-host admission and deployment limits. Keep hosted release blocked until production evidence exists. Obtain explicit acceptance before any C2 work.

**Interview prompt.** Why did a previous scanner pass become blocked? A valid signature database and successful test on an older build do not establish that the installed engine meets today's version policy. Record the engine, signature revision, exact build and policy with each result.
