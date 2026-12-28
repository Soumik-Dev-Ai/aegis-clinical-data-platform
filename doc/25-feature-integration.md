# Feature implementation and integration guide

> For new work, [chapter 30](30-clinical-questions.md) extends the earlier feature contracts. The [five work orders](../tasks/plan.md) identify implementation files, rollout and tests. Use the [current checkpoint](../tasks/todo.md) for acceptance rather than historical status below.

[Start here](README.md) · [Roadmap and authorization](21-roadmap.md) · [Decision index](17-register.md) · [Test definitions](14-verification.md) · [Latest evidence](24-qualification.md)

## How to use this guide

Aegis imports four user-selected synthetic clinical files, accounts for each record and eventually answers permitted research questions without releasing patient rows. **Current implementation includes local C1, ordinary C2 and a connected C3 client.** See [actual coverage and remaining work](27-core-integration.md). The sections below specify the target behavior and require independent acceptance. This document assigns responsibilities and proposes defaults where earlier chapters left a choice open. It does not authorize implementation. Keep the user's frontend separate through C2.

Start with the feature below. Read its referenced chapter for exact rules, then find its decision IDs and tests in the last table. Compare against the checkout. If the existing endpoint differs from a proposed example, preserve the working contract, document the difference and test the adapter. Never guess an absent field, silently change a clinical definition or treat a design case as a passing test.

### One example from end to end

A manager imports a corrected version of a dataset. Its upload ID identifies the import even after a retry. A reviewer can accept a clean version as a baseline for comparing future quality. That action gives researchers no access. In C2, a separate publication transaction can attach a new snapshot after checking the sealed artifact, evaluation profile, history and expected current version. A researcher who previously saved a question can run that revision against the new snapshot explicitly. The resulting execution has its own ID. A permitted report refers to that execution. A changed source does not change old results in place. If a later review withdraws access, delivery stops even for a previously generated report.

| Reference | Assigned by | What changes it | What must stay fixed |
|---|---|---|---|
| Workspace and membership | Identity service | Joining or leaving changes the grant. Switching workspace invalidates private client state. | The selected workspace is never proof of authority. |
| Dataset and import | Intake API | Corrections create another import in the same lineage. A retry of unchanged bytes reuses the import. | Dataset scope, source manifest and importer grant at reservation |
| Attempt and candidate | Worker | Each claim creates a lease. Only the current successful attempt may attach a candidate. | Inspected digests, ordinal evidence and artifact checksum for that attempt |
| Baseline | Independent reviewer | A later comparable accepted version becomes the next comparison reference. | Existing report and original baseline reference |
| Snapshot | C2 publisher | New source, mapping, rules or processing dependency requires a new identity. | Protected population, provenance and interpretation of prior executions |
| Question revision and execution | C2 research service | Edit to create a child revision. A deliberate rerun creates another execution. | The exact revision and snapshot that ran |
| Disclosure and ticket | C2 release service | Current policy can prevent another delivery. A ticket is short lived and single use. | Committed history survives interruption, withdrawal and rollback. |

## C1 · Current service and the client adapter

Read [operator setup](../backend/README.md), [actual route definitions](../backend/aegis/urls.py), [identity](05-identity.md), [ingestion](07-ingestion.md), [rules](08-rules.md) and [sandbox](09-security.md). All paths below follow `/api/v1`. **W** means `/workspaces/{workspace_id}`. **U** means `W/uploads/{upload_id}`. Expand these before sending a request. Do not send browser page URLs as API requests.

| User action and purpose | Actual exchange and persistence | Visible outcome and recovery |
|---|---|---|
| Establish a session | GET `/session` supplies a CSRF token and a nullable user with email, MFA and enrollment state. Authenticate with the email proof, login and factor operations in the guide. Refresh CSRF after login. | Private routes wait for confirmed MFA. Expired credentials clear private state. One-time recovery codes appear once. Device management and factor replacement need separate implementation. |
| Select an organization | GET `/workspaces` returns items with `workspace_id`, `workspace__name`, `workspace__personal` and `role`. Normalize names once in the adapter. POST creates a limited workspace. | Clear old lists, outstanding searches, selections and results on switch. C1 has owner, data_manager and reviewer. No project, guest or researcher privileges follow from those labels. |
| Invite an internal user | Owner posts email and role to `W/invitations`. Recipient submits the emailed token to POST `/invitations/accept`. Revoke via POST `W/invitations/{id}/revoke`. Delete membership via `W/members/{member_id}`. | Verify intended recipient and inviter authority. Expired links require a new invitation. Last active owner cannot leave. Membership removal prevents delayed approval. |
| Begin a synthetic import | POST `W/uploads` with stable Idempotency-Key, synthetic declaration, source, purpose, name or dataset_id, profile and file manifest. Return id, dataset_id, part_bytes, expires_at and status. | The UI stores only the authorized operation reference and progress. Reuse the key for an identical request. A conflict requires checking the actual selection. Never assume a dataset name is an identifier. |
| Recover an interrupted upload | GET U as original importer. Compare receipts by role, number, length and **digest** to selected bytes. POST `U/parts/authorize` with role, number and **sha256**. PUT exact bytes to `U/parts` with Upload-Authorization. | A receipt proves server storage. Use the server part size. Renew expired part authorization. A missing or changed receipt requires retransmission before completion. Never store the bearer proof in a URL. |
| Start or stop processing | POST `U/complete` queues one job. POST `U/cancel` or `U/retry` only for eligible states. GET U is importer progress. GET `W/datasets/{id}` includes versions for other authorized operators. | Keep pending work distinct from a threat block. Do not invent a universal runs endpoint. Retryable scanner errors retain receipts. Exhausted attempts require operator review. |
| Inspect evidence | GET `W/runs/{upload_id}/quality` returns status, reason, restricted quality and inspection metadata. Compare disposition totals to inspected logical counts. | Display missing metrics as unavailable. Show warnings by safe category. No approved dictionary means no claim of complete medication coverage. An instruction-like text flag is a review signal only. |
| Choose a quality reference | A different reviewer with recent MFA posts confirmation to `W/runs/{upload_id}/baseline`. Only a clean candidate qualifies. | In a personal workspace with no eligible reviewer, absolute tests still run. Never provide self-approval. Baseline is distinct from snapshot activation. |
| Delete a dataset | Owner with recent MFA sends confirmed DELETE to `W/datasets/{id}`. Access disappears before queued physical cleanup. | Stop polling, clear private views and invalidate references. Monitor worker completion separately. A hidden dataset alone cannot prove that retained backups were removed. |

### Intake invariants at module boundaries

1. The client selects the four required files or one ZIP. Required headers, systems, aliases and optional fields are in [schema](06-data-model.md). C1 uses strict profiles. Assisted binding is A2. Never infer a trusted coding system from resemblance to an example.
2. The web role handles sessions, receipts and job metadata. It never runs the scanner. The worker rechecks the grant and lease, assembles parts and validates all digests before invoking isolated inspection. Follow [current readiness](24-qualification.md) before starting the worker.
3. A clean verdict must cover the correct policy, supported engine, all four role digests and record counts. The worker rechecks input before and after parsing. If inspection is incomplete, stop. If content changed, block. Do not let another worker commit a superseded attempt.
4. The patient index resolves parents before event rows. Each file ordinal has one outcome. Exact copies point to the representative, including a rejected representative. A conflict holds affected evidence. Review the ledger, reference checks, restricted gaps and quality thresholds in [rules](08-rules.md).
5. Candidate, review_required and baseline are private outcomes. A hold requires corrected input or reviewed rules and a fresh run. C1 stores a protected local artifact. Any future managed storage migration must preserve access checks, identity, digest verification, cleanup and revocation.

## C2 · Planned publication, research and reporting

Use [data model](06-data-model.md), [clinical logic](11-research.md), [terminology](20-terminology.md), [request and response examples](12-interfaces.md) and [release policy](10-privacy.md). These are design operations. Publish and test an exact schema before binding a production client. Prefer the existing workspace-qualified convention for new operations. Keep session and invitation acceptance global.

### From a private candidate to a published snapshot

1. **Scope.** Introduce the project, snapshot and grant records before permitting research. Associate each dataset with an authorized project context. Existing imports remain private by default. A migrated account must never acquire research or export permission just because it could upload.
2. **Read the candidate.** A restricted publisher locates the committed attempt from database metadata, checks that the dataset is live, validates the artifact checksum, inspected manifest, ledger and processing dependencies, and rejects an expired approval. Accept no user-supplied artifact path. Keep a rejected or incomplete load invisible.
3. **Build staging.** Stream only allowed protected facts into snapshot-scoped PostgreSQL staging tables. Carry person keys, relative days, event age, approved codes, exact values, controlled categories, evidence gaps and restricted event references where needed. Validate parent existence and reconcile each eligible source disposition. Preserve references to excluded evidence privately. Original names, source IDs, dates and descriptions stay outside research tables.
4. **Check capability.** Structural completeness, evidence sufficiency for a specific question, certification and public disclosure are four different decisions. A generic snapshot can support a diagnosis question while an unresolved earlier prescription prevents the reference question. If the artifact cannot establish a required fact, stop that operation and require a versioned reprocessing path.
5. **Activate.** In one short transaction, lock the relevant dataset, recheck the current grant, candidate digest, profile, required approvals and expected prior pointer. Attach the immutable snapshot, update the pointer and audit together. A stale pointer returns a conflict. Preserve the previous snapshot and remove abandoned staging after failure. Rolling back visibility must preserve release history.

### From a question to an approved response

| Operation | Implementation contract | Failure and proof |
|---|---|---|
| Catalog and search | Return only approved concepts for the chosen snapshot and domain. Suggestions update on typing. Store canonical codes only after explicit selection. | Exclude patient frequencies. Changing snapshot forces revalidation. Test late replies and an unsupported unit. |
| Validate and explain | Normalize the typed definition. Validate code systems, units, permitted anchors, time bounds and decimal strings. Derive the explanation from the same definition. | Refuse arbitrary SQL, unsupported operators and ambiguous meanings. No query runs on validation alone. |
| Save and execute | Persist immutable question revisions. Bind operation ID, revision, snapshot, profile, grant generation, rules, approved dictionary and engine build. Use the same evaluator for ad hoc, saved and CLI questions. | Idempotent transport retries return the same operation. Changed parameters require a new execution. Preserve previous results with their original references. |
| Evaluate the reference | Find distinct people with SNOMED CT 44054006 at any time. Resolve all metformin-containing products. Take first recorded START across all ages, then require completed age at least 18. Require one LOINC 4548-4 event in percent strictly above 5.7 on a later written day. | A later adult refill cannot rescue a first exposure at 17. A same-day high and a later low cannot combine. Unresolved evidence capable of changing eligibility blocks the affected answer. |
| Schedule and cancel | Persist the execution first. Apply [interactive and queue limits](12-interfaces.md). Return the existing execution when handing off. Poll status separately from results. | An expired lease cannot commit. A cancelled or superseded execution cannot release. A timeout is never an empty population. |
| Decide disclosure | Check identity, scope, snapshot and computation first. Privately evaluate the proposed cells with effective floor, related releases and complementary suppression. Serialize overlapping release decisions and record permitted cells with history. | Zero through nine share the same withheld response. Ten can still be withheld. A missing history store prevents release. Compare simultaneous requests with the serialized expected outcome. |
| Render and deliver | Supply only the approved presentation object to every channel. Proposed Core format is a minimal downloadable methodology and result report. Issue a short-lived single-use ticket only for permitted delivery. Recheck current scope before and during delivery. | No file on suppression. No hidden values in metadata, filenames, DOM or charts. Retain the decision after an interrupted stream. Revoke outstanding tickets when authority changes. |
| Reproduce via CLI | The future folder command uses local intake, publication, evaluation and release with the same controls. Keep the current C1 uploader distinct. Use an explicit ordinary profile until A1 certification exists. | Test spaces in paths and a different compatible folder. Reject unsupported certification explicitly. Compare CLI, API and downloaded methodology on the same authorized snapshot. |

### C3 · Connect the single frontend

Use [routes and states](02-experience.md), [motion](03-motion.md) and [frontend acceptance](22-frontend-agent.md). Prove each operation in the live adapter before removing its isolated fixture. Never ship a fixture fallback.

| Surface | Inputs and dependency | Success and invalidation |
|---|---|---|
| Landing, guide and Home | Public copy and motion controls. Get started links to Home. Guide has a shareable URL. Five feature cards use the same destinations as navigation. | No protected data for visitors. Preserve keyboard links when WebGL fails. Test autonomous movement, manual redirection, pause, reduced motion and hidden tabs. |
| Account and workspace | Session, current grants and account actions. A theme toggle sits beside account controls. | On login restore only a permitted internal destination. On sign-out, expiry or workspace switch cancel requests and erase stale private state. |
| Datasets and Quality | Dataset details, upload progress, current version, restricted quality and publication capability. | Show transfer, inspection, review and publication separately. Display baseline and certification only with their specific evidence. |
| Research | Selected snapshot, validated criteria, request generation, saved revision and optional confirmed execution. | Reject old replies even when the user changes A to B and back to A. Edits invalidate displayed approval and export actions. |
| Runs | A typed list of imports and executions with separate references, stage, permitted actions and status. | Route retry to its owner. Never send an execution ID to an upload endpoint. Refresh after a conflict. |
| Reports | Current release decision, methodology, verification scope and allowed actions. | Recheck before opening or downloading. Withheld, expired and unavailable states contain no stale chart or numeric value. |

For each route exercise signed out, authorized, forbidden, loading, empty, failure and recovery states where applicable. Test a narrow phone, desktop, keyboard, zoom, touch, both themes and reduced motion. Measure backend, network, rendering and motion separately. Keep optional features absent when unavailable.

## Upgrades after Core · Integration and recovery

These are proposed implementation boundaries. Each upgrade needs a server capability, explicit prerequisite checks, a test with it disabled and an independent rollback test. The core flow must run with all optional services absent. A feature disabled after use must leave audit and disclosure history intact. Never convert an old certified, withheld or statistical result into a different kind of result during rollback.

### A1 · Shifted dates and independent verification

**Purpose.** Preserve clinical ordering under a privacy transformation and catch a wrong population even when totals match. See [date policy](10-privacy.md) and [verification](11-research.md).

1. Reopen only the exact authorized source and dependency versions under a restricted processing identity. C1 relative days alone cannot reconstruct the source calendar. If required originals have expired, require an authorized new import. Never guess a date from an age.
2. Bind a deterministic nonzero offset to a scoped person and a dedicated shift key generation. Apply it consistently to every retained date including ends and death. Preserve nulls, intervals, ordering and age computed on the original event. On overflow, block the affected certification.
3. Compare the primary SQL evaluator and independent Python evaluator against the same pinned definitions. Keep separate predicate implementations. Compare protected person sets in both directions, first-event choices and qualifying evidence across original and shifted representations. Exercise equal totals with different members, birthdays, cross-midnight offsets and ties.
4. Store an attestation bound to the exact candidate, builds, dependencies and policy. Publish only after a final lease, digest and authority check. Show safe verification scope in Quality, Runs and Reports. A mismatch or changed dependency invalidates the badge and blocks certified activation. Keep the prior safe version. Disabling A1 leaves explicit ordinary operation available and fails any certification request visibly.

### A2 · Institutional controls and assisted dataset management

| Capability and purpose | Integration and ownership | Failure, rollback and acceptance |
|---|---|---|
| Verify an institution | Add scoped privilege requests to workspace settings. A separate reviewer verifies affiliation, authority and the particular privilege. Record expiry and decision evidence privately. | A pending request confers nothing. Route appeals to a different reviewer. Suspend dependent access after a material change. Test denial, appeal and expiry. |
| Teams, projects and ownership | Resolve membership, project, snapshot, allowed action, explicit denies and expiry on every operation. Transfer ownership with fresh authentication and atomic acceptance. | Revoke by increasing authorization generation and closing stale sessions or deliveries as applicable. Race two changes and preserve at least one eligible owner. |
| External review | Use the [guest policy](05-identity.md). Default read-only access expires in seven days. Each approval is bounded by 30 days and the parent grant. Require separate delivery authority. | Recheck at ticket issue, redemption and each bounded chunk. Refuse a second redemption, expiry at 60 seconds and revoked streams. Disabling guest support stops guest access immediately. |
| Assisted mapping | Inspect headers first. Propose approved aliases, show the mapping to an authorized steward and persist explicit confirmation against a header fingerprint and profile version. Reuse the strict parser after binding. | Refuse duplicate target fields, stale headers and an unconfirmed alias. Assessment-only jobs can produce quality evidence but never update a publication pointer. Disable assistance and preserve strict imports. |
| Version impact and drift | Extend C1 absolute and compatible baseline checks. Compare same-source reprocessing separately from changed-source drift. Pin both versions, denominators, rules and terminology. | Incompatible profiles suppress delta claims. A preview cannot clear holds or activate a snapshot. Keep the previous baseline available. |
| Key migration | Separate a wrapping-key change from a changed linkage identity. Establish continuity privately before changing generations. Bind prior disclosure history to overlapping populations. | A failed continuity assessment blocks comparison and release. Restore the former generation only when its access, artifacts and history agree. Never reset the privacy history. |

#### A2 · Explain import quality

Follow [the complete report contract](28-ai-quality.md). The trusted intake worker derives bounded primary issue groups. The authorization service selects a single role-specific presentation and approves a minimal external projection. The optional routing worker discovers and qualifies API models, reranks healthy candidates on eligible failures and validates a complete plan of explanation choices. Quality renders approved facts locally. Use scoped job reads, preset questions and protected delivery. Never couple import completion to model availability. Repeat with a provider outage and a revoked grant. Q04–Q15 cover this integration.

### A3 · Sensitivity, comparisons and measured scale

- **Sensitivity** answers how a result changes when one criterion moves. Clone an immutable revision, modify one allowed parameter and pin all other inputs. For example, compare a later-day window of 1–90 days with 1–180 days. Store child execution references. Refuse a second changed parameter in this mode.
- **Comparison** fixes the question for a source-version change or fixes the source for a processing change. Label which dependency changed. Only compute intersections and differences when identity continuity is supported. Do not present these changes as causal effects.
- **Attrition and reports** submit the final population, optional stages, totals, complements and differences to one disclosure decision. A visible 54 and 50 can reveal a group of four. Use the [history examples](10-privacy.md). Never emit an unsafe difference, tooltip or chart geometry. Render all supported formats from approved fields only.
- **Optimization** begins with an uncached run and query plan. Measure cold and warm latency, queue wait, lock contention, memory and scratch at each tested concurrency. Reuse only restricted computation under the full [cache key](12-interfaces.md). Reevaluate permission and disclosure on every hit. Test a tighter floor during a cache hit. Remove a change if results differ or resource use regresses. Turning off comparison or cache must leave ordinary counts available.

### F1 · Optional AI assistance

**AI research-impact explanation is exclusive to F1.** Research and Reports require a separate permission, matching run and snapshot, approved quality limitations and a current release decision. Omit unsupported effects. Reuse only qualified routing infrastructure, never the private Quality payload or its cache. Run [Q16](28-ai-quality.md) separately from the A2/A3 test for absence of this feature.

Input is an authorized user's question and the supported vocabulary. Send only approved context through a separate adapter. Return a candidate typed definition, unsupported concepts and unresolved ambiguities. Show the proposed changes in Research. Require explicit user confirmation and submit through the same validation, authorization, execution and disclosure services. The assistant cannot approve its own suggestion, see uploaded text or private events, issue SQL, or bypass policy. Evaluate explanations only against approved outputs.

**Future acceptance F1a–c.** An ambiguous request produces a clarification with no execution. An unsupported suggestion or instruction-like input creates no tool action. A provider timeout leaves the manual form usable and unmodified. Test that a suppressed answer stays withheld in an explanation. Disable the provider and repeat the ordinary journey.

### F2 · Additional import formats and enterprise identity

**Source adapters.** Require a user-selected source and an approved adapter version. Quarantine the original artifact before decoding. Map validated fields to the same four logical roles with explicit systems, units, parent references and source ordinals. Record source version, mapping revision, conversion dispositions and canonical digest. Apply the full canonical validation and inspection contract. For remote sources never fetch arbitrary URLs from file content. Connector credentials remain service-side and scoped to the selected resource.

**Identity provider.** Bind an approved provider and stable subject to an existing verified account through confirmed linking. Reevaluate local membership, MFA and permissions after authentication. Never infer organizational grants from a matching email domain. Disable the connector and invalidate dependent sessions on deprovisioning.

**Future acceptance F2a–c.** Compare equivalent supported inputs against CSV through the ledger and permitted result. Block missing fields or changed resource versions. Test account collision, provider loss and removal during an active session. Disable one adapter without disabling CSV or an unrelated account.

### F3 · Extended methods and formal privacy

Define each method as a versioned extension of the typed question. Document eligible population, reference event, window boundaries, ties, repeated-event counting, missingness, denominator and output cells before implementation. Require an independent reference calculation on approved cases. Distinguish descriptive analysis from inference. A grouped statistic needs a release check on all groups, residuals and totals together.

A formal privacy mechanism requires a separately reviewed threat model, protected unit, contribution bounds, mechanism, budget, composition rule and interaction with existing exact releases. Reserve and record approved consumption atomically. A retry cannot silently generate repeated independent releases. The method and parameters are intentionally undecided. Keep the capability off without review. Never substitute a statistical estimate for the exact challenge answer.

**Future acceptance F3a–c.** Exercise window edges and ties, small complementary groups, concurrent budget requests, exhaustion and restored accounting state. Block the method if history is missing. Disable it and confirm unchanged ordinary semantics and continued protection of previous disclosures.

## Implementation choices that still require evidence

| Decision | Current safe behavior | Evidence needed before enabling |
|---|---|---|
| C1 readiness | Stop on the current scanner mismatch. Use the [latest qualification checklist](24-qualification.md). | Patched image and signatures, actual storage, user-selected source, full integration tests, operational and restore evidence |
| C2 scope and clinical dictionary | Proposed ordinary mode only. Never classify ingredients from free-text resemblance. | Approved dictionary, critical coverage, confirmed project/role migration, candidate schema review and explicit CLI profile syntax |
| C2 and C3 contracts | Preserve actual C1 names. Keep optional controls absent. | Freeze OpenAPI, grant matrix, list envelopes, job states, report format, client examples and acceptance expectations in one reviewed version |
| Hosted service | Local controls and hosted target remain distinct. | Authorized environment, scan provider, encryption, role tests, service budgets, monitoring, backup and rollback drill |
| Optional providers and methods | Keep capabilities absent until individually accepted. | Provider choice, scoped data-flow review, resource budgets, test evidence and independent approvals where required |

## Traceability from design to acceptance

The second column refers to [discussion decisions](17-register.md). The fourth refers to [test cases](14-verification.md). For example, **decision R01** describes the engine while **test R01** checks an age boundary. They are different namespaces. Each row gives the primary integration point and relevant checks. A mapped test is not proof that it passed. Future checks F1a–F3c above are proposed additions outside the original 75. Repeat shared checks wherever a change affects earlier behavior.

| Feature and part | Decisions | Integration point and detailed specification | Tests or additional proof |
|---|---|---|---|
| Accounts, roles and access · C1/C2 | U01, U03, U04, U06, U07 | [Session, workspace and scoped authorization](05-identity.md) | P10, P11, U02, P09 |
| Expanded privileges and guests · A2 | U02, U05 | [Independent approvals, appeals and stream revocation](05-identity.md) | G01, G02 |
| Input contract · C1/A2 | D01–D03, S02, S13, S36 | [Header binding, profile and source identity](06-data-model.md) | I01–I04, G03 |
| Transfer and lifecycle · C1/C2 | D04–D06, D12, D13, D19 | [Receipts, runs, corrections and erasure](07-ingestion.md) | I11, I14, G04, expired lease and deletion recovery |
| Dispositions and drift · C1/A2 | D07–D11, D20, S12 | [Parent identity, deduplication and anomaly rules](08-rules.md) | I05–I10, I13, G05, G06, G08 |
| Activation · C2 | D14, D15, D17, D18 | [Publication, ownership and previous pointer](04-architecture.md) | I12, G13, G14 |
| Extra sources · F2 | D21 | [Common intake lifecycle](07-ingestion.md) | F2a–c |
| Sandbox · C1/C3 | S03–S10 | [Inspection envelope and hosted target](09-security.md) | P12–P14, G07, provider failure rehearsal |
| Identity continuity · C1/A2 | D16, S14–S16 | [Scoped linkage and key changes](10-privacy.md) | P06, P08, G09 |
| Date facts and independent verification · C1/A1 | S17–S20, R18–R20 | [Original age and shifted membership](11-research.md) | R13, R14, P07, G13, G14 |
| Security and recovery · all parts | S01, S21, S22, S30–S33 | [Isolation, keys, monitoring and recovery](13-operations.md) | P10, P18, restore and revocation drills |
| Suppression and reports · C2/C3/A3 | S23–S26, S29, R21, R32 | [Shared disclosure decision and renderer checks](10-privacy.md) | P01–P05, P09, P16, G02, G10 |
| Typed questions and cohort logic · C2 | S27, R01–R08, R10–R13, R15, R17, R26, R33 | [Predicates, anchors, exact comparison and templates](11-research.md) | R01–R09, R12, P17, metamorphic tests |
| Evidence and vocabulary · C2 | R09, R14, R16, R25 | [Ingredient mapping and approval](20-terminology.md) | R10, R11, R16, G11–G13, G15 |
| Revisions, replay and jobs · C2 | R27–R29 | [Execution identities, retry and scheduling](12-interfaces.md) | R15, G16 |
| Capacity and reuse · C1/C2/A3 | D22, R30, R31, R38 | [Performance and concurrency](14-verification.md) | G07, G16, G17, cold/warm comparison |
| Variation and interpretation · A3 | R22, R23, R34 | [Sensitivity, drift and comparisons](11-research.md) | P03, G10, one-variable and version controls |
| Deterministic messages and optional Quality AI · C1/C3/A2 | S11, S34, AQ01–AQ06 | [Report and routing requirements](28-ai-quality.md) | Q01–Q15, repeat Q15 in A3 |
| Research impact · F1 only | AQ07 | [Separate research release](28-ai-quality.md) | Q16 |
| Assistant · F1 | S11, S34, R36, R37 | [Untrusted text and model access](09-security.md) | P15, F1a–c |
| Extended statistics · F3 | S28, R24, R35 | [Release boundaries](10-privacy.md) | F3a–c |
| Evidence and interview · all parts | S35, R39, R40 | [Demo](15-demo.md) and [history](16-history.md) | Rehearse three failures and trace one user action to its data decision |
| Website · C3 | Separate design brief | [Eight pages and supporting flows](22-frontend-agent.md) | U01–U10, P05, P09, P16 |

### Keep the documentation synchronized

For every new feature, record the actor, purpose, entry point, required grant, input schema, persisted identity, transition, visible output, denial behavior, retry, audit event, rollback and test references. Add the interface change, decision, evidence and current status in the same review. Keep unfinished operations marked proposed. Do not edit historical counts to imply a new build passed. Recheck links, decision and test coverage, package contents and archive integrity before sharing a replacement handoff.
