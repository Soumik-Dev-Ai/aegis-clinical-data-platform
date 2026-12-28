# Core C1 implementation and verification

**Read the [current qualification report](24-qualification.md) first.** The 53-case run below is historical. The current engine policy rejects the former test image.

[Development roadmap](21-roadmap.md) · [Setup and API walkthrough](../backend/README.md) · [Acceptance cases](14-verification.md)

**C1 is under verification.** The local backend can produce a private candidate and restricted quality report from an authenticated upload. Full-file acceptance and production qualification remain open. Research access is closed. This checkpoint can run with the frontend and every later module absent.

## Module walkthrough

| Module | Entry point and design choice | Verification |
|---|---|---|
| Accounts and authority | Django password hashing, session and CSRF controls. Signup proves email ownership before accepting the password. TOTP confirms privileged sessions and rejects reuse of a consumed time step. Membership checks apply per request and again when a delayed job starts or commits. | Prove registration, token reuse, sign-in, MFA, sign-out, owner invariants, cross-workspace denial and revocation during inspection. |
| Workspace database | Django migrations supply tables, constraints and indexes. A workspace row lock coordinates import, deletion, membership and retry state changes on PostgreSQL. Transaction-local PostgreSQL policies constrain the web role's view of intake metadata and artifacts by current workspace and membership. SQLite supports the local developer path. | Apply migrations, exercise the API suite on both engines and use a restricted PostgreSQL role on one reused connection. |
| Resumable transfer | An authenticated workspace-qualified API binds a source manifest and upload session. A short-lived part token covers role, part number, digest, user grant and grant generation. Exact server receipts support restart. Bytes are bounded and stored in private files. | Interrupt and retry parts, reject incorrect checksums, detect missing receipts, verify completion replay, close expired sessions and reject an altered assembled manifest before scanning. |
| Isolated inspection | A disposable OCI task receives only exact input and official signatures. Strict ZIP structure and streaming limits run inside the container. A clean verdict needs complete scanner coverage as judged by the task, current signatures, exact hashes and complete CSV record counts. | Verify rejection and unavailable outcomes in tests. Qualify the real engine, signatures, boundary sizes, timing and resource controls before enabling deployment. |
| Rules and normalization | A bounded CSV iterator keeps multiline ordinal order. A disk-backed index detects repeated content without retaining original values in the candidate. A temporary identity index resolves parent rows. Reconciliation checks count and ordinal span against separately inspected counts. | Test malformed encoding and quoting behavior, duplicate invalid prescriptions, conflicting identity, orphan handling, written calendar dates, age boundaries and exact decimal scale. |
| Worker, retention and review | A persisted queue and lease guard transitions. Attempts seal individual artifacts. Approval checks rehash inspected input and keep the candidate private. Review holds cover unresolved findings and initial absolute metrics. Explicit deletion hides the dataset before physical cleanup. | Verify full intake, cleanup, scanner failure, retry, modified bytes and revocation during inspection. Test a failed or expired lease without accepting a partial candidate. |

### Code and test map

| Follow this path | Check the behavior here |
|---|---|
| [Local client](../backend/aegis/intake_client.py) → [request and tenant handling](../backend/intake/http.py) | [Loopback HTTP test](../backend/intake/test_client.py) proves cookies, CSRF, MFA, upload replay and logout. |
| [Transfer](../backend/intake/transfers.py) → [worker](../backend/intake/worker.py) | [Service tests](../backend/intake/tests.py) exercise real receipts, failures before and after queueing, leases, retry, deletion, account flows and restricted PostgreSQL roles. |
| [Sandbox launcher](../backend/aegis/inspection.py) → [inspection task](../backend/aegis/inspect_task.py) | [Incomplete verdicts](../backend/tests/test_inspection.py) and [live inspection](../backend/tests/test_live_inspection.py) test different failure paths. |
| [Archive](../backend/aegis/archive.py) → [CSV reader](../backend/aegis/csv_profile.py) → [normalization](../backend/aegis/normalize.py) | [Input cases](../backend/tests/test_input.py), [boundary cases](../backend/tests/test_boundaries.py), [ledger tests](../backend/tests/test_normalize.py) and [volume test](../backend/tests/test_volume.py) exercise the data path. |
| [Quality rules](../backend/aegis/quality.py) → [worker decision](../backend/intake/worker.py) | [Quality tests](../backend/tests/test_quality.py) check the exact thresholds, sample denominators, mapping digest and protected category output. |

## Implementation decisions

- **Django and filesystem storage.** The first operating target uses workspace-private files and a PostgreSQL-compatible control database. Bounded, disk-backed SQLite tables support normalization and the sealed candidate, independently of which engine runs Django's control database. No in-memory copy of the complete event dataset is needed. Measure the approach on the actual input before making a throughput claim.
- **Protected timeline.** Store one scoped person key, per-person day positions and event age. Birth dates and source identifiers never appear in the candidate. Source descriptions stay in sealed input. The original calendar supports exact age calculation in trusted processing. Date shifting and operational independent certification belong to A1.
- **Corrections.** A new upload can target the same dataset. It receives a separate source manifest and processing identity. Failed, revoked and deleted attempts cannot return a candidate. Review states preserve restricted evidence. No arbitrary waiver exists in the intake API.
- **Clinical mapping boundary.** C1 retains medication product codes and traceable source ordinals. The built-in numeric observation binding accepts code 4548-4 with the literal percent unit. An operator can pin a reviewed package of additional numeric unit spellings, controlled categories and product labels. Unbound observations receive an unsupported disposition. The package digest records exactly which rules ran. Scientific approval and cohort answers remain separate.
- **Quality comparisons.** Evaluate absolute findings from the first import. Compare changes only against an earlier baseline independently accepted for the same dataset, profile, bindings and ruleset. A change from 0 of 200 to 2 of 200 unlinked rows triggers the one percentage point increase rule. Below 100 assessed rows in either sample the rate comparison is omitted. A review hold prevents baseline approval.
- **Capacity failures.** Check estimated scratch needs at reservation, immediately before each part write and before assembly. An out-of-space write returns 507 without issuing a receipt. A worker that lacks space retains verified parts in a pending job. Restore capacity and retry the same job. Monitor the shared volume independently because simultaneous reservations are possible.
- **Storage protection.** Raw source stays on the trusted worker volume after screening. Protect that volume and backup at the operating-system and deployment layer. Candidate checksums and scan record counts remain restricted metadata. Use only synthetic inputs authorized by the competition and the user.

## Walk through one import

1. Prove ownership of the account email, sign in and complete MFA. In the chosen workspace, submit a manifest describing the four user-selected files. Each part permission binds a single file role, number and digest to the present membership.
2. Ask for server receipts after an interrupted transfer. Complete only when every required receipt exists. The durable queue records the request once. The worker rechecks authority, claims a lease and recomputes the complete file digests from the stored parts.
3. Inspect the exact bytes in the network-denied container. An archive and its four extracted members share one scanner invocation, so signature loading is reused. The sandbox inspects structure and records the complete logical row count for each file. Missing or stale signatures, incomplete evidence and scanner timeouts leave the import pending.
4. Match the returned digests again before normalization. Resolve patient identities before event rows. Record a rejected prescription and its duplicate separately. Retain the effect of the invalid record as restricted evidence. Compare ordinals with the independent inspection count.
5. Seal the candidate under its attempt and record the artifact checksum. Recheck the lease and current grant before attaching it to the import. Send the operator only the state and quality summary. A deletion hides it immediately and schedules physical cleanup.

### Questions to practice

| Question | Explanation to verify in the implementation |
|---|---|
| Why record receipts instead of trusting browser progress? | Browser progress measures bytes sent. A receipt binds bytes stored by the service to the file role, part number, length and digest. Completion verifies the assembled file. |
| Why look at the first invalid row when a duplicate was removed? | Deduplication is a primary disposition for the later ordinal. It cannot erase the representative's missing-date evidence. |
| Why can a clean scan or balanced ledger still leave a review state? | A clean scan covers the scanner decision. Reconciliation covers accounting. Missing values, conflicts and review thresholds still affect whether the data can support later questions. |

## Checkpoint evidence

The fixtures are small, test-owned and temporary. Scanner decisions injected in the normal Django suite test routing and failure handling. The opt-in scanner checks exercise OCI isolation and real ClamAV as well. The 75-case master register remains the full program of work.

| Executed check | Observed result |
|---|---|
| PostgreSQL 16.15 and Django | All 22 tests passed in 66.827 seconds. Included a real upload through ClamAV to a private candidate. Separate checks exercised restricted web and worker roles on a reused connection, and the local client over HTTP with a test scanner. |
| Parser, normalization, quality and inspection | All 31 pytest cases passed in 129.08 seconds with live scanning and the volume case enabled. Together the suites cover 53 automated cases, distinct from the design register. |
| Docker Desktop inspection times | The four direct header fixtures took 69.11 seconds, the ZIP took 49.12 seconds and missing signatures caused a pending decision in 1.41 seconds. Single observations include scanner startup. They cannot predict typical latency or establish a speed advantage for either format. |
| Controlled volume | The CSV pass took 0.590 seconds. Normalization took 6.106 seconds and accounted for 100,000 accepted observations and 5,000 exact duplicates. The complete fixture candidate was 14,524,416 bytes. A separate standalone run on Windows recorded a peak test-process working set of 62,296,064 bytes. These measurements exclude scanner, web and database service memory. |
| Local repeatability | SQLite ran 20 Django tests successfully and skipped two environment-specific cases. The default pytest run passed 27 and skipped four opt-in cases. These repeat the tests above. Django system check and Ruff passed. The migration check found no model changes. |

The live test used ClamAV 1.4.6 with official signatures including daily revision 28223. FreshClam recommended 1.4.7 for the scanner engine. Qualify a supported patched engine before hosting. The tests used Docker Desktop's Linux engine and a loopback-only disposable PostgreSQL container. The database was stopped and the temporary signature files removed after the tests. Follow the operator guide to refresh signatures before intake.

An earlier combined run encountered three failed assertions and one error during a period of low disk space. The reservation and worker guards refused work. The separate verification runs above passed with both guards enabled. Regression tests now cover insufficient space before reservation, a failed disk flush during a part write and loss of scratch space after queuing. The local database and migrations passed readiness. The storage probe failed with about 0.5 GiB free on the system drive after temporary resource cleanup. Production readiness and user-selected input verification remain open.

| Acceptance group | Evidence and remaining checks |
|---|---|
| I02–I11, I13–I14 | Header, record, reconciliation, private transformation and retry checks exist. A full run with the user's source, version comparison and all supported field cases still require evidence. |
| P06, P08, P10–P15 | Tested workspace access, candidate fields, CSRF, last-owner protection and fail-closed scan routing. Qualify deployment connections, privileges, stale signatures, trust boundaries and scan limits with the real deployment. |
| G03–G08 | Tests cover strict profiles, resumed receipts, duplicate precedence, initial holds, compatible baseline deltas and mismatched rules. Assisted profiles, source-dependent mapping coverage, every exact ceiling and concurrent resource exhaustion remain outside this evidence. |
| Performance and operations | Per-stage accounting and bounded structures are in place. Measure authorized full-size ingestion, peak disk and RSS, throughput, concurrent admissions, service recovery and retention on the intended environment. |

## Known scope and exit status

C1 supports strict imports, local developer operation and an independent private candidate workflow. Password recovery and internal workspace invitations use bound expiring codes. MFA recovery consumes a single-use code after password sign-in. Factor replacement, fleet-wide storage admission and hosted operational qualification still require work. The assisted mapping workflow and key migration remain outside this checkpoint.

### Before accepting C1

1. Provide private storage with at least 4 GiB free for the readiness check and enough additional capacity for the chosen source and concurrent workloads. Verify both roles with `intake_check`. Check service identities, file permissions, scanner updates and cleanup after restart.
2. Have the user select the authorized synthetic folder or ZIP. Run the [local client](../backend/README.md) through the normal API and worker. Record a sanitized manifest, per-stage timing, scanner revision, policy, rule identifiers, peak memory and disk consumption.
3. For each file compare the independently inspected logical count with accepted + rejected + duplicate + held. Confirm ordinal coverage, inspect the restricted schema, explain each hold and check that no source identifier appears in the operator response. Repeat the reservation with the same request ID to confirm a single import.
4. Check tenant denial, revoked grants, failed inspection, interrupted write, expired lease, deletion, recovery from backup and the limits in the intended environment. Record the test conditions, outstanding risks and acceptance decision. Keep C2 closed until C1 is accepted.

See [C1 setup](../backend/README.md) for the operating entry points, settings and exact API calls. Review the [PostgreSQL policies](../backend/db/tenant_policies.sql), [sandbox envelope](09-security.md) and [operations checklist](13-operations.md) before a hosted qualification.
