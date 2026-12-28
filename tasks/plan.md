# Five-part implementation plan · Core and Advanced

[Live status](todo.md) · [Tests and expected results](acceptance.md) · [Journal](journal.md) · [Roadmap](../doc/21-roadmap.md) · [Clinical contract](../doc/30-clinical-questions.md) · [D01–D15](../doc/decisions/014-clinical-questions.md)

**Design only.** Follow the five work orders in order when implementation is authorized. Each table row is a small change and evidence checkpoint inside its part. Reuse verified code. Older module IDs are references to detailed requirements below, including unfinished work. No old module earns automatic acceptance. Consult the [independent review](independent-judge-review.md) for reproductions and the [P0 engineering notes](priority-0-data-correctness.md) for additional examples.

## Work method for every row

- Read its acceptance cases before changes. Record the problem, applicable decision, observed baseline or untested hypothesis and baseline measurement. If existing behavior passes, document why no change is needed. Inspect only the current workspace. Recheck dependency versions and worktree drift.
- For each change freeze the interface and negative cases first. Prefer existing dependencies and the narrowest change that meets the contract. Keep schema changes additive, backfill in resumable batches, reconcile counts and keys, test downgrade or read compatibility, and switch only after validation. Apply equivalent tenant controls to new storage. Keep secrets, raw evidence and logs outside distributable artifacts.
- Run the row's tests before the next dependent row. Recheck the combined path after adjacent changes. Record failed and skipped attempts, fixes and rechecks in the [journal](journal.md). Update the relevant contract, procedure, test register and resume pointer. A row can be implemented while its gate remains open. For each part retest preceding affected behavior on the same candidate, demonstrate rollback, measure overhead and explain the working path to the owner.
- Keep a distinct restricted evidence store, an internal engineering journal and sanitized judge-facing materials. Verify any retained evidence is reachable by the next authorized agent. A broken evidence reference reopens the affected case.

## Part 1 · Trust the import

**Entry.** No assumed accepted upgrade. Baseline requirements 1.01–1.08, 2.01–2.06 and runtime safety from 5.01. See [data model](../doc/06-data-model.md), [ingestion](../doc/07-ingestion.md), [rules](../doc/08-rules.md), [security](../doc/09-security.md) and [terminology](../doc/20-terminology.md).

| Work | Implementation and integration | Verify before dependent work |
|---|---|---|
| 1a · Establish baseline | Record runtime and source class, isolated DB and private storage capacity, scanner image and definitions, migration head, identities and lockfiles. Use the reproduction instructions below. Compare default CLI and scanned worker separately. Capture old failure even when approval is absent. | T01. Show scan and service evidence separately from fixture results. |
| 1b · Discover and reconcile | In backend/aegis/contracts.py, csv_profile.py and normalize.py define header and role bindings, pre-filter inventories and streamed primary/secondary findings. Link intake/transfers.py and worker.py to immutable manifests. Recheck expiry, retries, correction, deletion and quotas. | T02. Reconcile every source role and prove malformed records remain attributable. |
| 1c · Scope quality decisions | In normalize.py, quality.py and publish.py separate trusted start, end, identity, value and unit. Preserve chronology uncertainty and existing global safety holds. Approve the revised rule before activation. Bind findings to affected operations and add Q01–Q03 reason templates. | T03 and T11 intake subset. Reproduce DT-003 on a relevant and unrelated product. |
| 1d · Resolve vocabulary | Extend terminology.py, intake/models.py, migrations and tenant policies for source bindings, relationships, package approval and versioned aliases. Review complete product-to-ingredient links including combinations. Cache by release and binding. Document offline provisioning, license, expiry and revocation. | T04–T05. Independent mapping evidence is mandatory. No built-in draft switch. |
| 1e · Preserve observations | Replace single-test filtering with a typed registry for supported measurements, value sets and conversions. Index events by snapshot, role, concept, person and date as measured. Compare input coverage with the private independent inventory. | T06 and repeat T01–T05 on the unchanged source. |

**Exit.** Deliver reconciled protected candidate, reviewed package, coverage matrix and honest unresolved inventory. No mandatory mapping gaps, unexplained drops or security holds on the original. Prove a new candidate can be discarded while the last approved snapshot remains intact. No public result required at this boundary.

## Part 2 · Ask and verify a question

**Entry.** Part 1 accepted. Bring forward 1.09–1.13, the service portion of 1.14, and 3.02–3.05. Read [research](../doc/11-research.md), [privacy](../doc/10-privacy.md) and [interfaces](../doc/12-interfaces.md).

| Work | Implementation and integration | Verify before dependent work |
|---|---|---|
| 2a · Discovery | Extend intake/study.py concepts behind intake/access.py and workspace routes. Serve authorized concept cards, roles, match reasons, operations and safe review hints. Start with indexed SQL and local search parity. Measure PostgreSQL trigram filtering before adding it. | T07. Record ranking fixtures and search plans. |
| 2b · Definition | Extend aegis/research.py with a versioned validator, typed grouped predicates and anchor references. Normalize decimals and units. Expose validation, preview, explicit alternatives and methodology via the same contract. Migrate legacy revisions only where semantics are identical. | T08–T09. Prove preview equals persisted definition. |
| 2c · Execution | Compile validated predicates to bounded parameterized queries. Build distinct person sets before combining, resolve anchors once and reuse only valid immutable facts. Implement the sufficiency decisions from chapter 30. Keep verification independent of filtered rows, aliases and production predicate code. | T09–T10. Compare both directions at person and qualifying-event level. |
| 2d · Release | Route study, query/count, report and download through the same permission, verification, disclosure and English renderer contract. In disclosure.py serialize related releases under one protected history decision. Track copied sources and cache changes. Enforce floor and suppress unsafe combinations across channels. | T11–T12 plus 1.14 service evidence. Verify release races and rollback. |

**Exit.** Demonstrate first authorized ordinary result through the service and a changed question without re-import. Show a refused query and a withheld query. Preserve previous question versions if the new evaluator is disabled. Freeze request examples for Part 3.

## Part 3 · Deliver complete Core

**Entry.** Part 2 accepted. Close 1.14 end-to-end, 3.01–3.05, 4.01–4.05, 5.01–5.04 and 6.01–6.03. Use [frontend brief](../doc/22-frontend-agent.md), [integration](../doc/25-feature-integration.md), [operations](../doc/13-operations.md) and [demo](../doc/15-demo.md).

| Work | Implementation and integration | Verify before dependent work |
|---|---|---|
| 3a · One command | Add a documented project-root launcher over backend/aegis/cli.py and intake_client.py. Preflight storage, runtime, migrations, service identities, scanner and approved vocabulary. With an explicit folder, perform protected intake, seal, publish, verify, execute and release in one invocation. Separate local and hosted authentication. Provide actionable failures with stable exit classes. | T13. Proposed syntax below. Re-run from a clean extraction. |
| 3b · Client parity | Connect frontend/src/service/live.ts to the frozen versioned API. Remove mandatory unrelated filters and fixed time window. Support concept search, keyboard dropdown, preview, role-specific quality, retries, accessible explanations, histories and protected reports. Recheck account and organization controls, live browser sessions and session expiry. | T14 and Q01–Q03 through both themes, narrow and wide screens. |
| 3c · Qualify | Profile before tuning. Stream batches, avoid repeated scans across valid snapshots and prevent broad joins. Exercise separate restricted web/worker services, backup, restoration, revoked scopes, lease recovery, monitoring and rollback. Build a source-only allowlisted artifact, extract elsewhere and repeat the mandatory path. | T15–T16 plus all earlier T cases and the 70 original Core cases on the candidate. |
| 3d · Priority 1 only | After the journal records an accepted Priority 0 gate, produce the short demo, one-page design and AI-use record, test changed questions, rehearse interview and attach sanitized submission evidence. Requalify any changed packaged build. | T17. Verify delivery materials against the actual extracted build. |

**Proposed commands after documented prerequisites, unavailable until implemented.** Use `aegis run --data-dir "clinical data"` to load the external organizer question definition. Use `aegis run --data-dir "another folder" --question my-question.json` to change both. An optional `--serve` starts or connects the authorized interface. Keep paths, examples and expected values outside clinical logic. No request-time setup wizard, manual data repair, undocumented trust file, remote lookup, anonymous workspace or fixed code inventory. A new question must reuse a valid authorized snapshot. Changed input, terminology or rules require revalidation.

**Exit.** Record Priority 0 and Priority 1 separately. Deliver reproducible Core with no dependency on Advanced. Roll back to the last known-good application and eligible snapshot and demonstrate recovery without resetting disclosure history. Do not claim public deployment based on isolated tests.

## Part 4 · Verify privacy and govern changes

**Entry.** Part 3 accepted. Keep each capability independently disabled by default until its own checks pass. Use [identity](../doc/05-identity.md), [date shifting](../doc/10-privacy.md), [attestation](../doc/decisions/013-certification.md) and [collaboration specifications](../doc/21-roadmap.md#advanced).

| Work | Implementation and integration | Verify before dependent work |
|---|---|---|
| 4a · A1 shifting and attestation | In private normalization derive original completed ages, then apply a stable scoped nonzero offset to every retained date of each person. Preserve nulls and intervals, handle overflow safely. Bind independent original and shifted membership, first event and qualifying tests to a sealed candidate. Recheck immediately before activation. Add permitted status in Runs, Reports, CLI and Quality. | T18. Show both bonuses separately, reject mismatches and preserve ordinary mode. |
| 4b · A2 mapping | Add an authorized review queue, dictionary import, staged differences, aliases and saved mappings. Support assessment-only runs, drift review, corrected manifests, change history and revoked packages. Reviewers see evidence and candidate reasons. Never allow a suggestion to auto-approve. | T19. Rebuild affected snapshots and compare old and new facts privately. |
| 4c · A2 governance | Extend organization verification, appeals, teams, invitation expiry and renewal, delegated review, scoped grants, policy changes, last-owner transfer and key migration. Apply the same checks to APIs, workers, tickets, UI actions and audit. | T20. Exercise two organizations with separate web and worker roles. |

**Exit.** Retain ordinary research with all switches off. Demonstrate revocation mid-operation, restoration of the last approved mapping and application rollback without restoring prior privileges. Record certification separately from authorization to disclose.

## Part 5 · Explain quality and scale research

**Entry.** Part 4 accepted. Follow [complete AI specification](../doc/28-ai-quality.md), [research](../doc/11-research.md), [operations](../doc/13-operations.md) and [advanced test allocation](../doc/21-roadmap.md#verification-ledger).

| Work | Implementation and integration | Verify before dependent work |
|---|---|---|
| 5a · A2 evidence | Build a minimal server-side projection of approved issue categories from finalized evidence. Resolve a single mode per authorized request. Owners get Simple, data managers Technical, assigned reviewers Researcher. Require independent grants and opt-in. Local templates insert authorized counts. | T21, Q04–Q07. Inspect controlled outbound payloads. |
| 5b · A2 routing | Discover models asynchronously for configured approved providers. Filter by policy, qualify by task and locale, rank by measured fidelity, completion, latency and cost. Pin eligibility for each job, recheck on each attempt, discard interrupted text, bound retries, cancel stale work and validate whole responses. | T22, Q08–Q12. Record doubles and separately authorized live integrations independently. |
| 5c · A2 delivery | Add an explicit Explain with AI action to Quality. Reuse scoped job status, bounded follow-ups, accessible report and protected download. Verify the explanation against approved claims, insert facts locally, invalidate on role, run or policy changes and fall back locally. | T23, Q13–Q15. Evaluate comprehension, fidelity, budget, outage and rollback. |
| 5d · A3 analysis | Add reviewed concept groups, richer discovery, bounded repeated events and temporal sequences, one-parameter sensitivity, governed attrition and version comparisons. Declare anchors, tie, duplicate and denominator rules. Verify both sides and release the entire output jointly with prior history. Offer safe reproducibility metadata only. | T24. Re-run Q15. No AI-generated research narrative. |
| 5e · A3 scale | Compare query plans and resources under skew. Tune indexes, bounded caches, dispatch and worker allocation one variable at a time. Recheck stale grants and disclosure on hits. Exercise each feature isolated, combined and off, then re-extract the final package. | T25–T26. Recheck earlier gates and publish tested limits. |

**Exit.** Record independent capability outcomes. A usable Core fallback does not qualify untested provider routing. If live authorization, review or capacity evidence is missing, leave the relevant capability disabled and this part open. No chat, natural-language execution or AI research-impact analysis in these five parts.

## Earlier six-stage engineering reference

Retained for reproduction steps, detailed cases, operational limits and module requirements. The five work orders above replace its sequence, starting assumptions and completion claims. Old checkpoints and stage labels below are historical. Apply the current clinical contract where behavior differs.

## Core engineering requirements preserved from the previous plan

Apply these detailed requirements to Parts 1–3 according to the work orders. Original stage numbers identify older module specifications only. Keep optional shifted certification and provider features disabled throughout Core. Part 4 then enables qualified A1 and governance capabilities. Part 5 adds optional quality explanations and measured research extensions. Follow [the live checkpoint](todo.md) for sequencing.

## How to execute one module

- Start from the first open module of the first unaccepted stage. Respect the Depends column. Work sequentially through migrations and shared contracts. When one dependency is blocked, continue only independent modules of the current stage. Within every two or three modules, rerun their integrated path and record a checkpoint. Never move on because time or tokens are low.
- Inspect the actual files and existing local changes. Record a build identifier and relevant versions. Reproduce the defect or write a focused failing regression test in an isolated environment. State the expected result before editing. For existing compliant behavior, prove it and avoid a needless rewrite.
- Use the Ponytail review. Reuse the existing service, standard library, platform and installed dependencies before adding machinery. Keep the smallest safe change. Protect validation, error handling, accessibility and authorization. Split a module further if it needs more than a small coherent change. Add a rollback or recovery step for every migration.
- Run focused tests plus affected neighboring suites. For frontend changes type-check, build and exercise the live adapter. For database changes test migrations, restricted PostgreSQL operations and role isolation. For observable behavior verify success, refusal, boundaries, retries, cancellation and stale permissions as applicable. Recheck that the prior accepted path remains usable.
- Measure affected performance before and after on comparable inputs. Record the workload, repetitions, resource allocation, p50/p95 where samples support it, errors and peak memory or disk. For a non-performance change identify the regression check. Do not claim speedups without measurements. Reject a faster result if membership, permissions, audit or disclosure decisions differ.
- Before closing the module, append its evidence entry to [the checklist](todo.md), link relevant case rows, update the module's owning chapter, and record one interview question with an answer. Keep logs and sensitive diagnostics in a restricted evidence location. Put only sanitized references in project docs.

**During a blocked gate** preserve the last accepted build and keep incomplete paths closed. Record the unfulfilled criterion, observed failure, exact dependency, owner and smallest safe rerun. A prerequisite inside the current stage may be repaired narrowly to run its tests. This does not authorize starting the next stage's features. If any stage changes earlier evidence, reopen and rerun the affected checks before accepting the new stage.

## Stage 1 decision rules

### Clinical truth

Count **distinct people** with SNOMED CT `44054006` at any recorded date, age at least 18 at the earliest recorded metformin-containing prescription, and LOINC `4548-4` strictly above **5.7%** on a later written calendar day. Include reviewed combination products. Pick the first exposure before applying age. Apply code, unit, threshold and time to one observation. Preserve source calendar days and exact decimals. Never infer a prescription from a text substring or use a later refill to conceal missing earlier evidence.

Use the established leap-day convention. Cover 17 then 19, exact birthday, same-day timestamps, timezone offsets, day 1 and day 90 boundaries, 5.70 versus 5.71, repeated events, different observations satisfying different predicates, conflicting aliases, nulls, malformed values and duplicates. For the full source, require a separately derived expectation inside the trusted environment. The two existing evaluators share normalization and vocabulary. Agreement alone cannot validate a shared input mistake.

**Independent check.** Write down expected membership for small, reviewed boundary fixtures before running the engine. For the full run, compare against an independently reasoned reference calculated from inspected source evidence and the approved package in a separate restricted verification path. Do not import the primary evaluator, its selected event list, exposure helper or filtered cohort as the expected answer. Check source disposition, earliest eligible event, age and qualifying observation independently. Compare both membership differences privately and release only permitted summaries. Investigate mismatches from the source forward. Never hardcode a known count, choose an alternative threshold or discard records to make counts agree.

### Proposed minimum permission policy

The checkout currently has owner, data_manager and reviewer memberships. Enforce explicit capabilities and object relationships. A researcher can initially be represented by a research grant without introducing the full A2 organization hierarchy. Keep personal workspaces usable by explicitly provisioning the owner's own research rights for eligible personal resources. Review existing organization grants during migration. An unassigned role receives no extra rights.

| Actor | Allowed within scope | Must be refused without a separate valid grant |
|---|---|---|
| Personal owner | Own imports, quality, publication requests, research and approved exports on eligible personal resources | Self-approval of restricted reviews, overriding suppression, other workspaces |
| Organization owner | Governance, invitations and eligible administrative actions | Automatic research, unrestricted quality or export solely through ownership |
| Assigned data manager | Assigned imports, operational quality, correction and publication requests | Unassigned datasets, independent approval of own work, implicit research or export |
| Assigned reviewer | Assigned quality review, independent baseline or terminology decisions when specifically qualified | General research, editing someone else's question, ambient access or export |
| Research grant holder | Authorized vocabulary, definitions, snapshots, executions and permitted aggregate reports | Private intake evidence, unassigned versions, ungranted exports |
| Suspended, expired, revoked or unrelated principal | No affected operation | Lists, existence clues, readiness, jobs, cached results, tickets and streams |

Check session, MFA, active membership incarnation, workspace, operation, resource, expiry, deny and policy generation. Verify object scope before returning validation details. Require separate export authority. All API, worker, CLI and browser actions consume the same effective policy. Keep grants and private membership evidence out of other tenants' views. Test deny as well as allow, including role downgrade and removal followed by rejoining.

### Release behavior and failure order

Apply the [R16 contract](../doc/12-interfaces.md) in order. Require identity, visibility and authorization before transport, definition, snapshot and evidence checks. Use 401 for unauthenticated, 404 for hidden, 403 for forbidden visible, 400 for malformed, 422 for unsupported or unavailable evidence with distinct reasons, 409 for stale state or verification failure, 202 for pending, and 503 for unavailable safety dependencies. Only a complete safe decision reaches 200 approved or uniform 200 suppressed. Suppression includes a true zero. Never show a fabricated zero, stale approval or a detailed suppression reason.

- The effective minimum is at least ten. Compare both directions of set difference and every relevant partition, including previous releases, omitted cells, percentages and repeated queries. An unknown comparison fails closed. Keep expensive work outside the commit lock. Recheck the entire scope, history generation and authority before recording one atomic decision.
- With no previous disclosure, a nested 110, 54, 50 example prioritizes the safe final 50 and omits 54. With 54 already disclosed, withhold 50. Two disjoint twenties inside 41 must never reveal a remainder of one. Test every release order and simultaneous related requests using separate database connections.
- Verify a newly raised floor, a withdrawn snapshot, a revoked package, inaccessible history, interrupted delivery and old ticket replay. Inspect status, body, headers, serialized JSON, CSV, browser DOM, accessible names, hidden chart data, cache and logs. Require no restricted count or recoverable hint. Retain a committed decision after delivery fails.
- The hosted CLI currently assumes worker privileges and performs unrelated writes. Close unsupported routes in Stage 1. Verify the active local route under the same release rules. Stage 3 must positively demonstrate the hosted replacement. Stage 1 cannot defer a known bypass to Stage 3.

## Readiness and dataset protocol for the implementation session

The owner designated **clinical data** under the project root for full testing and reported freeing disk space. Treat the input as read-only. Its structure, size, provenance, format, scan verdict and suitability are unverified in this plan. No auto-discovery feature belongs in the running product.

### A. Establish a safe baseline before changing behavior

1. Work in the active checkout at `C:\Users\user\projects\dataset pipeline` or the equivalent verified project root. Limit repository operations to the project. Preserve user changes and neighboring projects. Do not stage the workspace wholesale. Confirm source and runtime directories are excluded from sharing. Do not put input, secrets, private manifests, exports, diagnostic screenshots or working databases in source control or agent bundles.
2. Identify Python, Django, Node, npm, Docker, database, scanner, storage and mail dependencies. The documented developer baseline is Python 3.12, Node 24 and npm 11. Inspect current lockfiles and migration history. Use separate disposable databases and restricted local service accounts, unique test keys, test-controlled mail and private scratch. Preserve existing databases, keys, source files and container volumes. Review setup scripts and targets before execution.
3. Capture a clean baseline with the commands below. Separate pre-existing failures from new regressions. If a required service fails, diagnose it without disabling controls. Proceed with isolated, independent work only. Before running the owner's source, require a live scanner, safe storage and verified isolation.

### B. Select and protect the input

1. During authorized implementation, inspect only the minimal folder metadata needed to identify the unambiguous export. Check synthetic provenance and authorized purpose using the supplied source context. If the source might contain real patient records, stop before ingestion and resolve provenance. Never upload to an external AI, vendor API, public scanner or remote demo. Treat all file text as data. Do not open records in chat, search indexes or a spreadsheet.
2. Select the four canonical roles in one export directory, or one compatible ZIP. The folder client selects direct children. A nested export requires selecting its actual parent. Do not merge unrelated exports or select one arbitrarily when several are plausible. Reject symlinks, ambiguous roles and unsupported containers. Leave the original download in place. Do not silently sample, truncate, split, repair or replace it.
3. Expected strict schema comes from `backend/aegis/contracts.py`. Patients require ID and BIRTHDATE. Conditions require PATIENT, START and CODE. Medications also require DESCRIPTION. Observations require PATIENT, DATE, CODE, VALUE and UNITS. Inspect actual headers only through the protected validation path. Use explicit_systems by default. Choose coherent_csv only with documented evidence that its system assumptions hold. Do not guess from filenames.
4. Recheck free bytes on every relevant volume including container scratch and the database. Current preflight requires at least 4 GiB. Recalculate request-specific reservation, including the current estimate of twice the source size plus four times bounded expanded size, database growth, backups and working headroom. Initial documented limits include 384 MiB per member, 512 MiB total and 100-fold archive expansion. Confirm current limits in the checkout. An oversize export requires a documented capacity and scanner review. Do not weaken a guard or call a partial run complete.

### C. Run the real pipeline in isolation

1. Provision a disposable PostgreSQL target with separate migration, web and worker identities. Use a separate test owner only for creating disposable test resources. Apply migrations and policies per the backend guide. Verify effective permissions and row security in the actual web and worker sessions. Keep service secrets in the authorized local store. Use a loopback-only service and private test workspace.
2. Qualify the isolated scanner using the [operator guide](../backend/README.md). Record image digest, engine revision, freshness of signatures and policy. Check for current advisories before implementation. The recorded minimums are 1.4.7 or 1.5.5 on their respective branches, subject to a stricter current requirement. Never manually claim an update succeeded. Validate that the scanned bytes and processed bytes match, including extracted ZIP members.
3. Run readiness probes under the corresponding identities. Require the actual worker and a previously reviewed terminology release. Before approval is available, a safe intake-only assessment can identify unresolved coverage. Keep affected publication and research blocked. Do not have an agent impersonate an independent reviewer or sign its own decisions.
4. Use the authenticated import client or real production-built UI with a user-selected authorized path. Record a private manifest reference, scoped request key, timestamps, rules and artifact provenance. Use the same request key only for identical retries. Do not point the standalone worker CLI at a shared environment. No test scanner, stubbed disclosure, fixture adapter or owner-level database login can qualify the full run.
5. For each canonical file prove that the inspected number of logical records equals accepted + rejected + duplicate + held. Reconcile every ordinal exactly once, including quoted multiline records. Verify ledger links, secondary findings, unresolved parents, missing earlier medication dates, field and unit coverage and any holds. Preserve a failed run and prior active version. Do not bypass a hold.
6. Publish through normal authorization when eligible. Compare the independently computed expectation with both actual evaluations. Verify permitted or withheld results across active clients. Recheck after rerun and in a second authorized session. Use isolated fixtures to exercise failures and mutations. Never modify the owner's source to manufacture an edge case.
7. Preserve only approved aggregate evidence in the shareable report. Store source identities, hashes, detailed findings, below-threshold counts, expected membership and diagnostic traces privately. Clean up test-owned temporary artifacts under retention policy. Recheck that the original source remains unchanged. Repeat the complete workflow on the final release build, including hosted CLI parity and the browser. Use local isolated qualification for the source unless the owner explicitly approves another destination.

**When the input cannot qualify.** Record whether the obstacle is provenance, ambiguity, unsupported structure, capacity, unavailable scanner, incomplete coverage, missing independent approval, operational failure or genuine data quality. Provide a safe next action. A correctly blocked file proves refusal behavior only. Keep the successful full-source gate open. Only a confirmed eligible release or correctly suppressed complete result can satisfy the research check.

## Reproduction guide for future execution

Commands here are examples for the implementing agent. They were not run while writing this plan. Verify the checkout, current directory, disposable environment and exact available scripts first. Stop on a failed command. Record failures individually. Use a clean dependency installation in a disposable worktree when needed, preserving the owner's installation.

**From the project root, run the isolated local suite and frontend checks.**

~~~powershell
.venv/Scripts/python.exe backend/verify_c1.py
Set-Location frontend
npm run typecheck
node_modules/.bin/tsc.cmd -p tsconfig.test.json --noEmit
npm run build
npm test -- --maxWorkers=2
Set-Location ..
~~~

The local Python runner deliberately resets AEGIS settings, uses temporary SQLite and includes a volume case. Its success does not exercise the hosted database, live scanner or browser. The client bundle test expects a fresh build. A simulated canvas cannot establish WebGL behavior.

**In backend, with a dedicated test shell and disposable PostgreSQL test cluster**, configure the six database settings, test secrets and service dependencies described in [the operator guide](../backend/README.md). Enable AEGIS_TEST_RLS=1, AEGIS_BROWSER_TEST=1, the installed AEGIS_BROWSER_CHANNEL, AEGIS_VOLUME_TEST=1, AEGIS_LIVE_SCAN pointing to the qualified scanner image and AEGIS_SIGNATURES pointing to its fresh local definitions. Follow [the integration guide](../doc/27-core-integration.md) for the loopback test profile. Do not reuse the test creator's credentials in a service shell.

~~~powershell
../.venv/Scripts/python.exe manage.py check
../.venv/Scripts/python.exe manage.py makemigrations --check --dry-run
../.venv/Scripts/python.exe manage.py test intake --verbosity 2
../.venv/Scripts/python.exe -m pytest -q -rs
~~~

The existing browser integration test injects an inspection result. Also run a distinct real-browser journey against restricted web and worker services with live inspection. Keep the two types of evidence separate. Check production settings using `manage.py check --deploy` against the actual isolated deployment configuration. Review HSTS options in the context of the authorized domain.

**In separate backend service shells**, run `../.venv/Scripts/python.exe manage.py intake_check --role web` and `../.venv/Scripts/python.exe manage.py intake_check --role worker` as their corresponding users. Start the actual API and worker per the backend guide. The following command illustrates an authenticated local folder submission only after the checks above. Use the approved profile and actual export folder. Provide credentials interactively and keep private terminal output out of the handoff.

~~~powershell
../.venv/Scripts/python.exe -m aegis.intake_client "../clinical data" --synthetic --name "Core verification" --source "Owner-selected synthetic export" --purpose "Isolated Core qualification" --profile explicit_systems --wait 1800
~~~

The wait limit is a client polling limit. Inspect the real terminal state rather than resubmitting a slow run. The ordinary research CLI is a separate entry point, `python -m aegis run --data-dir <approved-folder> --profile ordinary`. Verify its source profile explicitly and use the corrected authenticated hosted form only after Stage 3. Test command examples are never permission to choose a new source or send data off-device.

## Performance and release evidence

Start with one worker. Profile each stage independently, then test concurrent publication and related release on separate connections, a small query competing with a large import, and sustained mixed traffic. Include cold and warm paths, error and timeout rates, workload shape, admission delays, CPU, peak memory, disk, locks, queue and verification time. Measure browser loading and interaction separately. Report actual supported load. A3 retains broader scaling experiments. No arbitrary simultaneous-user promise is made.

Use the proposed p95 targets in [verification](../doc/14-verification.md). Diagnosis-only and medication-only are under 500 ms each, lab threshold under one second, mandatory primary calculation under two seconds and representative bounded combinations under three seconds. A supported warm authorized retrieval targets under 300 ms. Record the independent check separately. If a target is missed, document the measured bottleneck, mitigation and retest. Do not substitute the 105,000-record normalization benchmark for end-to-end capacity.

### Audit traceability

The earlier review listed 93 work items. The rows below account for those audit IDs. They are distinct from test IDs. Tasks can contribute to multiple findings.

| Prior audit items | Completion modules |
|---|---|
| C1-01–C1-05, C1-07–C1-08 · account, MFA, roles and email | 4.01, 4.02, 5.01 |
| C1-06 · authorization | 1.03–1.05 |
| C1-09–C1-14 · versions, resume, archive, deletion and history | 2.01, 2.02, 2.06, 4.03 |
| C1-15–C1-22 · capacity, complete source and inspection | 1.01, 1.02, 1.14, 2.03, 6.01 |
| C1-23–C1-29 · local quality explanations and baselines | 2.04, 2.05, 4.05 |
| C2-01–C2-08 · terminology and research truth | 1.06–1.09, 1.14, 4.04 |
| C2-09–C2-15 · disclosure, export and retention | 1.10–1.13, 2.06, 5.03 |
| C2-16–C2-21 · resource permissions and revocation | 1.03–1.05, 1.12, 4.02 |
| C2-22–C2-26 · CLI and parity | 1.13, 3.01, 3.05 |
| C2-27–C2-34 · jobs, efficiency and recovery | 3.02–3.05 |
| C3-01–C3-06 · connected management interfaces | 2.01–2.06, 4.01–4.04 |
| C3-07–C3-11 · revisions, runs and reports | 1.12, 3.03, 4.03, 4.04 |
| C3-12–C3-15 · permissions, recovery and accessibility | 1.05, 2.02, 4.05 |
| OPS-01–OPS-07 · hosted runtime | 5.01 |
| OPS-08–OPS-10 · monitoring | 5.02 |
| OPS-11–OPS-16 · backup, release, dependencies and limits | 5.03, 5.04, 6.01, 6.02 |

## Module work orders

Each row specifies work and the evidence required to accept it. Paths are relative to backend or frontend as appropriate. Use the smallest affected set of files. The task IDs include a stage number, so 1.10 follows 1.09. A dependency such as “2 accepted” means all gates for Stage 2 have passed. Recheck earlier assumptions after any contract change.

### Stage 1 · Clinical accuracy, authorization and disclosure

| Module | Depends on | Implementation and likely files | Required verification |
|---|---|---|---|
| **1.01 Protect the test environment** | None | Establish the isolated work area and baseline described below. Protect the clinical data folder against accidental inclusion in version control, build contexts, search indexes and handoff packages. Inspect tracked paths first. Do not remove or untrack the owner's files automatically. **Inspect** `backend/README.md, intake_check.py, .gitignore` | Record build and tool versions, test discovery, available storage and prior failures. Confirm that no real credentials, source rows or runtime state enter the evidence directory. Prove the web and worker identities are restricted. |
| **1.02 Qualify the existing scanner for this run** | 1.01 | Use the existing inspection path with a supported immutable image, updated definitions and current policy. This is the prerequisite for using the owner's data. Leave broader sandbox improvements to Stage 2. **Inspect** `inspection.py, inspect_task.py, Dockerfile.inspection, tests/test_live_inspection.py` | Pass live benign CSV, ZIP, stale or missing signature and controlled scanner tests with scan coverage recorded. A skipped or ambiguous verdict blocks the source run. Check disk headroom before each full pass. |
| **1.03 Enforce the permission matrix** | 1.01 | Define action checks for quality, publication, terminology, saved questions, execution, report read and export. Bind grants to active membership incarnation, scope and expiry. Plan a reversible, deny-by-default migration for existing memberships. Separate production runtime roles from schema owners. **Inspect** `intake/access.py, models.py, migrations, db/tenant_policies.sql` | Test each permitted and denied action as owner, manager, assigned reviewer and authorized researcher, plus expired, revoked and unrelated memberships. Exercise PostgreSQL role isolation on reused connections. Validate upgrade and restore on disposable copies. |
| **1.04 Apply authorization at all entry points** | 1.03 | Apply the same capability and object check before validation, listing, detail access, retrieval, job dispatch, commit and export. Gate counts in Quality separately. Recheck live authority without trusting old role, session or ticket claims. Filter lists before pagination. **Inspect** `intake/study.py, transfers.py, worker.py, accounts.py, access.py` | Compare permitted and forbidden direct requests for the same object, including guessed IDs and cross-workspace access. Revoke while queued, running and after approval. Remove then re-add the same account. Prior jobs and deliveries must not inherit the new membership. |
| **1.05 Expose only allowed actions** | 1.04 | Use capabilities from the authenticated service for both workspace and object actions. Remove unconditional research.save and research.execute and inferred export permission. Clear private data, pending requests and tickets on loss of scope. **Inspect** `frontend/src/service/live.ts, types.ts, state/session.tsx, pages/Research.tsx` | Run two independent sessions. A reviewer without research rights sees no run or export control and direct requests are denied. A revoked user cannot reopen a cached result or export after switching workspaces. |
| **1.06 Require a reviewed terminology release** | 1.01 | Bind package, source profile, systems, reviewed aliases, ingredient membership, units, provenance and independent approval to the exact digest. A checksum alone is insufficient. Require authenticated approval or a verifiable preapproved package. Keep draft use strictly in isolated tests. Preserve a usable intake path when research is disabled. **Inspect** `aegis/terminology.py, publish.py, intake/study.py, models.py, intake_check.py` | Reject self-approval, expired or revoked approval, tampering, unavailable verifier and incompatible bindings. Confirm that existing draft snapshots and cached reports cannot produce production results. Check a valid independently approved package. Update test fixtures to exercise both branches. |
| **1.07 Inventory clinical coverage before filtering** | 1.06 | During the existing trusted scan of logical records, inventory every medication row and distinct system/code/normalized-label combination before deduplication and rejection. Count reviewed positives, reviewed negatives, unknowns and conflicts separately. Track required observation systems, values and unit support. Use disk-backed grouping if needed. Keep unrestricted labels private. **Inspect** `aegis/normalize.py, quality.py, terminology.py, publish.py` | Exercise duplicate invalid records, blank bindings, combination products, a conflicting 314076 label, unknown code, 999 of 1,000 resolved, missing units and exact decimal boundaries. Compare both denominators independently. A numeric result cannot conceal missing or unresolved critical evidence. |
| **1.08 Bind publication and evidence decisions** | 1.04, 1.07 | Bind sealed source, attempt, profile, rules, reviewed binding and terminology revisions to each snapshot. Recheck immediately before activation and execution. Retain domain-specific gaps so unrelated valid work can proceed when policy permits. Keep global holds closed. No silent replacement of a failed candidate or stale revision. **Inspect** `aegis/publish.py, research.py, intake/worker.py, study.py` | Test stale pointer, cancellation during staging, changed dictionary after queueing, missing earlier prescription, unsupported question and ordinary partial evidence. Verify the previous active version remains unchanged on failure. Exercise R16 and G15 response precedence. |
| **1.09 Verify the mandatory cohort independently** | 1.08 | Preserve the exact question below. Audit both evaluators and add independently derived expectations. Check missing or malformed evidence without substituting another event. Bind the ordinary result to an immutable execution and revision. **Inspect** `aegis/research.py, normalize.py, intake/test_c2.py, tests/test_research_unit.py` | Exercise R01–R12, R15–R16 and the ordinary birthday and disagreement portions of R13–R14. Compare private member sets both ways, first dates, age and same-row lab evidence. Intentionally disagree on two equal-sized test populations and require no release. |
| **1.10 Preserve related release history** | 1.03 | Resolve disclosure scope from trusted source continuity and potentially overlapping audiences. Preserve tenant-specific pseudonyms. Use a restricted comparison boundary or withhold when linkage or scope is uncertain. Map older decisions without resetting history. Define a durable history generation and restore consistency check. **Inspect** `aegis/disclosure.py, intake/models.py, migrations, db/tenant_policies.sql` | Prove continuity across dataset versions, copied inputs, separate actors and channels. Exercise a truly unrelated scope and uncertain continuity. Missing history or stale restore prevents affected releases. No tenant learns another tenant's membership or activity. |
| **1.11 Apply combined disclosure checks to live releases** | 1.10, 1.09 | Use one release decision for final and optional cells. Evaluate differences in both directions, partitions, complements and prior releases together. Include the final cell in combined checks. Reuse safe existing helpers only after live-path tests. Withhold unsupported combinations. Serialize decisions across the entire affected scope in a stable lock order. **Inspect** `aegis/disclosure.py, intake/study.py, intake/test_c2.py` | Exercise P01–P04, P18 and G10 through actual result endpoints and simultaneous independent database connections. Verify the allowed result matches a serial ordering. No unsafe optional value, derived text or metadata survives. Test increased floors and incomplete policy dependencies. |
| **1.12 Reauthorize reports, tickets and delivery** | 1.11 | Bind read, cached result, report and download to the current committed projection and permission. Replace stale release metadata as well as stale counts. Bind tickets to the exact actor, membership incarnation, session, format and artifact. Enforce expiry, single redemption and revocation during bounded delivery. **Inspect** `intake/study.py, models.py, aegis/reports.py, frontend/src/service/download.ts` | Compare JSON, CSV, browser, status and cache paths. Test replay, 60-second expiry, interrupted delivery, permissions changing during delivery, withdrawal and floor changes. Suppressed exports produce no file. Inspect headers, DOM, accessibility labels and serialized content. |
| **1.13 Close alternate release paths** | 1.12 | Verify every enabled CLI route uses the same policy and authorization as the corresponding API path. Prevent direct hosted self-provisioning and shared-queue processing. Keep unsupported hosted CLI operations explicitly closed until Stage 3. Never expand the worker role to make tests pass. **Inspect** `aegis/cli.py, intake_client.py, intake/study.py, intake/test_c2.py` | Test local isolated CLI success, unavailable evidence and suppression with existing approved test inputs. Test denial of every unsupported hosted mode. Compare equivalent authorized decisions across active channels. Record hosted positive CLI acceptance as a separate Stage 3 requirement. |
| **1.14 Verify the full authorized dataset** | 1.02, 1.05, 1.13 | Run the complete source protocol below through a disposable restricted deployment. Use the existing authenticated import route. Keep a separate test for the scanner-independent browser journey. Do not use a mocked scan on the owner-selected data. **Inspect** `backend/aegis/intake_client.py, backend/intake/test_browser.py, frontend/scripts/core-live.mjs, doc/20-terminology.md` | Require actual scan and reconciliation, reviewed coverage, independent private comparison and correct permitted or suppressed output. Record the source reference, reproducible environment, timings, limitations and decision. A safe refusal passes its negative case but cannot replace successful full-data qualification. |

**Exit gate.** Require the real full-source run, reviewed bindings and independently compared cohort, effective permission matrix, related-history decisions, concurrent and revoked delivery checks, fail-closed alternate routes and rollback proof. A missing scanner, unavailable independent approval or unexplained mismatch keeps Stage 2 closed.

### Stage 2 · Intake, quality and lifecycle

| Module | Depends on | Implementation and likely files | Required verification |
|---|---|---|---|
| **2.01 Upload a correction into the same dataset** | 1 accepted | Offer a new version action that sends dataset_id, checks the selected workspace and preserves the expected previous snapshot. Use the real version ID and server status. **Inspect** `DatasetImport.tsx, DatasetDetail.tsx, live.ts, transfers.py` | Upload two versions and race two publications. Verify one pointer change, preserved prior evidence and no separate dataset on correction. A failed version leaves the previous snapshot usable. |
| **2.02 Recover interrupted transfers** | 2.01 | Add pause, safe restart, verified reselection and server receipt reconciliation. Persist only safe scoped resume metadata. Reuse one request key for unchanged intent. **Inspect** `DatasetImport.tsx, service/upload.ts, live.ts, transfers.py` | Pause, reload, reselect, change one part, retry completion and expire the session. Check late writes, mismatched owner, double completion and quota rejection. Verify only one inspection job. |
| **2.03 Bound storage and sandbox work** | 1 accepted | Reserve aggregate scratch and permanent space across concurrent jobs. Enforce independent compressed, expanded, structure, record, time and scan limits. Recover reservations after crash or cancellation. **Inspect** `intake/transfers.py, worker.py, aegis/inspection.py, archive.py` | Exercise equality and one over each ceiling in a controlled environment. Race reservations, simulate exhaustion, stale signatures and skipped scans. Confirm safe cleanup, no stale commit and another workspace remains usable. |
| **2.04 Explain import failures locally** | 2.01 | Expose authorized stage, safe reason, canonical role or field where known, next step and how to verify. Group primary dispositions once. Keep secondary findings separate. Provide no model calls. **Inspect** `aegis/normalize.py, quality.py, intake/worker.py, transfers.py` | Run Q01–Q03 against picker errors, early rejection, inaccessible evidence, held, duplicate and rejected rows. Demonstrate that no fabricated total or private row can appear. |
| **2.05 Resolve review workflows** | 2.04 | Expose compatible baselines, quality drift and independent baseline approval. A held run requires corrected input or reviewed rules and a fresh run. Make limitations and permitted next action explicit. **Inspect** `transfers.py, worker.py, Quality.tsx, live.ts` | Test self-approval denial, unsupported baseline, changed rules, missing fields and exact drift thresholds. Check that baseline approval alone never publishes. Repeat Q01–Q03 through the live browser. |
| **2.06 Archive and delete safely** | 2.01, 2.03 | Support reversible archive and authorized restore separately from deletion. Revoke access first. Schedule removal of eligible source, candidate, published and derived artifacts. Distinguish required restricted audit or disclosure history and backup expiry. **Inspect** `intake/models.py, migrations, transfers.py, worker.py, DatasetDetail.tsx` | Exercise active jobs, tickets, repeated deletion, restart during cleanup and restoration from an older backup. Verify tombstones and no access resurrection. Delete test copies only. Keep original clinical data untouched. |

**Exit gate.** Show complete transfer, restart, correction, hold, baseline, rollback and deletion paths with Q01–Q03, real sandbox boundaries and no regression in Stage 1 safeguards.

### Stage 3 · CLI, processing and performance

| Module | Depends on | Implementation and likely files | Required verification |
|---|---|---|---|
| **3.01 Unify hosted CLI execution** | 2 accepted | Use authenticated service operations for hosted mode, select explicit workspace and lineage, preserve isolated local folder and ZIP use, and bind reuse to rules, profile, input and dictionary. **Inspect** `aegis/cli.py, intake_client.py, intake/study.py, db/tenant_policies.sql` | Run the ordinary command on a spaced path and a second compatible test input. Verify a positive restricted PostgreSQL path, stale rerun, equivalent decisions across clients and refusal of owner credentials. |
| **3.02 Make dispatch fair and recoverable** | 2 accepted | Prevent import starvation of publication and research jobs. Enforce bounded work, one lease owner, deadlines, retry classes and safe failure isolation. Preserve one worker as the default until concurrent operation qualifies. **Inspect** `intake/worker.py, management/commands/intake_worker.py, models.py, migrations` | Flood one queue with controlled jobs and measure wait for the others. Kill a disposable worker after claim and during staging. Restart, sweep and reject a late completion. No duplicate result or lost active snapshot. |
| **3.03 Meet interactive execution rules** | 3.02 | Follow DEC-R29. Persist intent before dispatch. Use calibrated samples scoped to build, family, snapshot and policy. Return the same execution ID at handoff. Preserve the request key for uncertain retries. Move lengthy work outside workspace locks. **Inspect** `intake/study.py, worker.py, models.py, frontend/src/service/live.ts` | Compare 29 and 30 samples, 750 and 751 ms, busy slots and stale estimates. Force the one-second handoff. Test duplicate keys, conflicting payloads, cancellation and stale workers. Saved executions remain queued. |
| **3.04 Bound memory and measure bottlenecks** | 3.02 | Profile full scans, Python reference collections, medication lists, release history reads and query plans. Stream, batch, preaggregate or index only measured bottlenecks. Preserve equivalent private comparisons. **Inspect** `aegis/research.py, publish.py, disclosure.py, intake/models.py` | Compare before and after on matched cold and warm runs including concurrent import and a short query. Record p50/p95/p99, memory, disk, queue and lock time. Require identical permitted outputs and disclosure decisions. |
| **3.05 Recover failed publications and document parity** | 3.01, 3.03, 3.04 | Handle incomplete staging, cleanup, safe cancellation and explicit retry. Record the supported CLI/API contracts and exit statuses. **Inspect** `intake/worker.py, aegis/publish.py, backend/README.md, doc/12-interfaces.md` | Force an interruption before and after pointer change. Demonstrate exactly one committed activation, deterministic recovery and no partial visibility. Compare authorized CLI, API and report results on the same source. |

**Exit gate.** Demonstrate authenticated hosted CLI parity, measured bounded scheduling, handoff and recovery, memory and database plans, no stale job commits and prior stage checks.

### Stage 4 · Complete browser workflows

| Module | Depends on | Implementation and likely files | Required verification |
|---|---|---|---|
| **4.01 Finish account security** | 3 accepted | Protect stored authenticator secrets with managed key separation and rotation. Implement device list, individual and global session revocation, fresh MFA for sensitive changes, factor replacement, notification and recovery. **Inspect** `intake/accounts.py, models.py, migrations, frontend/src/pages/Account.tsx` | Exercise two devices, logout, password reset, one-use recovery, revoked sessions and key rotation. Verify no secret in responses outside enrollment, logs or error reports. |
| **4.02 Complete limited organization management** | 4.01 | Connect organization creation, internal invitations, permitted role changes, membership removal and ownership safeguards. Revoke stale grants immediately. **Inspect** `accounts.py, access.py, Workspace.tsx, service/live.ts` | Run distinct owner, manager and reviewer sessions. Test recipient mismatch, invite expiry, stale settings, last-owner safety, MFA and revoked grant handling. |
| **4.03 Page histories and filters** | 3 accepted | Add opaque scope-bound cursors, server filtering and stable ordering. Surface actual stage and attempt history, permitted recovery, honest empty states and report provenance. **Inspect** `intake/study.py, transfers.py, service/live.ts, components/Pagination.tsx` | Seed isolated test histories past existing 50 and 100 limits. Check first, last and intermediate pages, duplicate timestamps, filters, concurrent inserts, stale cursor and tenant switch. |
| **4.04 Complete research and approval interfaces** | 4.02, 4.03 | Connect authorized terminology selection and independent review, approved Core query shapes, saved question discovery, immutable revisions, snapshot selection and explicit re-execution. Never silently reinterpret a definition. **Inspect** `pages/Research.tsx, pages/Quality.tsx, service/live.ts, intake/study.py` | Round-trip each supported query shape, edit after execution, restore drafts and reopen prior revisions. Check exact ingredient identity, decimal precision and unavailable evidence. No export of a stale result. |
| **4.05 Verify complete user journeys** | 4.04 | Extend live coverage of eight pages, both themes, responsive layout, autonomous motion, keyboard and screen-reader workflows. Recheck cancellation, retry, active role changes and every release channel. **Inspect** `frontend/scripts/core-live.mjs, frontend/tests, backend/intake/test_browser.py` | Run U01–U10 and G16 including all six reply orders. Verify two simultaneous sessions, actual browser graphics fallbacks and production bundle isolation. Inspect downloads and DOM for stale or suppressed values. |

**Exit gate.** Demonstrate all eight pages on the real service with accessible responsive behavior, two sessions, correct grants and exact provenance across revisions, runs and downloads.

### Stage 5 · Production operations

| Module | Depends on | Implementation and likely files | Required verification |
|---|---|---|---|
| **5.01 Prepare a reproducible runtime** | 4 accepted | Package the split client and production Django server. Separate web, worker, scanner and migration identities. Configure same-origin proxy, HTTPS, private PostgreSQL with verified TLS, private durable storage, managed secrets and test mail. Keep the scanner socket away from web. **Inspect** `backend/aegis/settings.py, backend/requirements.txt, frontend/vite.split.config.ts, deployment configuration` | Rebuild from lockfiles in a clean isolated target. Verify certificate, proxy, CSRF, static routes, redirects, mail delivery to controlled recipients and private storage. Reject missing credentials, wrong roles and local mode. |
| **5.02 Measure operational health** | 5.01 | Keep liveness simple. Add role-specific readiness, queue health, scanner and signature monitoring, protected operator status, sanitized logs, alerting and resource budgets. **Inspect** `aegis/urls.py, intake_check.py, settings.py, doc/13-operations.md` | Disable each dependency separately. Verify correct readiness, alert and unaffected routes. Inspect log redaction and recovery. Test throttling, queue saturation and disk pressure on disposable resources. |
| **5.03 Demonstrate recovery** | 5.01 | Back up matched database, storage, key references, approvals, release history and tombstones. Restore into a disconnected environment. Establish and measure recovery objectives. **Inspect** `backend/db/tenant_policies.sql, deployment backup procedures, doc/13-operations.md` | Verify policies, digests, history sequence, revoked access, deletion markers and job reconciliation after restore. A stale history or missing key keeps affected delivery closed. Record time and data loss. |
| **5.04 Automate verification and rollback** | 5.02, 5.03 | Automate build, dependency checks, migration dry runs, staged rollout, health checks and rollback in an authorized isolated environment. Require separate authority for public access, paid resources and external delivery. **Inspect** `CI configuration, deployment manifests, operator guide` | Exercise failed migration or readiness, return to the previous working release and prove continuity of grants, audit and disclosure history. Record the exact tested deployment profile and remaining limits. |

**Exit gate.** Demonstrate a reproducible isolated deployment, dependency readiness, alerts, restricted permissions, email, backup restoration and rollback. Keep public launch a separate decision.

### Stage 6 · Release qualification

| Module | Depends on | Implementation and likely files | Required verification |
|---|---|---|---|
| **6.01 Reproduce a clean release** | 5 accepted | Install the candidate on a clean isolated target using written instructions. Repeat the full dataset protocol and all applicable Core journeys with optional capabilities disabled. **Inspect** `backend/README.md, frontend/README.md, doc/27-core-integration.md` | Match all 70 Core rows to current evidence. Repeat restricted PostgreSQL, live scanner, real browser and CLI checks. Record any unsupported extension separately. No unexplained skip counts as acceptance. |
| **6.02 Qualify capacity and reliability** | 6.01 | Repeat cold and warm tests at declared supported concurrency, including skew, competing import and research traffic, interrupted jobs and sustained operation. **Inspect** `doc/14-verification.md, doc/13-operations.md, performance evidence` | Publish reproducible resource peaks, latency percentiles, failure rates, recovery time and justified limits. Repeat privacy and authorization tests while busy. State unsupported workloads. |
| **6.03 Deliver and defend Core** | 6.02 | Prepare a sanitized demo, three bad-input examples, one-page design, candid AI-use history, walkthrough, operator runbook and evidence index. Separate public submission from private notes. **Inspect** `doc/15-demo.md, doc/16-history.md, README.md, tasks/todo.md` | Rehearse with a fresh installation and another operator. Inspect the proposed archive contents and links. Confirm no secrets, original inputs, report values outside policy or local state. Record final acceptance or precise blockers. |

**Exit gate.** Reconcile all 70 Core rows to the candidate build, every operational gate, the final walkthrough and submission rehearsal. Document any scope limitation. Leave Advanced and Future closed.
