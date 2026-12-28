# Aegis · Five-part delivery roadmap

[Resume here](../tasks/todo.md) · [Implementation orders](../tasks/plan.md) · [Acceptance register](../tasks/acceptance.md) · [Agent instructions](../tasks/agent-prompt.md) · [Decision record](decisions/014-clinical-questions.md)

## Start here without chat history

**Scope approved for planning on 28 December 2026.** The five parts below govern the entire Core and Advanced upgrade. No coding, import or deployment is authorized by this document. Only the [live checkpoint](../tasks/todo.md) records accepted parts. The [independent review](../tasks/independent-judge-review.md) found that the unchanged folder did not publish. A derived demonstration and prior module checkmarks do not qualify this upgrade.

Read the current checkpoint and last [journal entry](../tasks/journal.md), then the [clinical contract](30-clinical-questions.md), matching work order and test rows. Preserve the existing user-imported synthetic-only design. Keep each accepted build usable independently. A missing dependency leaves its gate open. Do independent work only within the current part. No automatic progression from an earlier checklist.

| Order | User-visible deliverable | Prior scope absorbed | Acceptance boundary |
|---|---|---|---|
| **1 · Trust the import** | An authorized operator can inspect the complete inventory, reconciled findings, reviewed concepts and evidence limits of a protected candidate. | P0.1–P0.2, C1 and terminology foundations | T01–T06 on unchanged input and controlled variants. Preserve ordinary service on the last eligible snapshot. |
| **2 · Ask and verify a question** | Search a term without its code, choose its meaning, preview a supported question and receive a verified answer or a safe reason through the research service. | P0.3, C2 and discovery contracts | T07–T12. Independent membership, sufficient evidence and consistent release checks across API paths. |
| **3 · Deliver complete Core** | Run from a folder in one command and repeat through the built web app. Package, reproduce and defend the release. | P0.4–P0.5, C3, then Priority 1 inside this part | T13–T16 close Priority 0. Only then do T17 submission work. Keep the accepted Core usable with every extension off. |
| **4 · Verify privacy and govern changes** | Switch on individually verified date shifting and membership attestation, assisted mappings, review and collaboration. | Advanced A1 then A2 governance | T18–T20. Verify original and shifted results, tenant isolation, rollout and recovery separately. |
| **5 · Explain quality and scale research** | Enable optional role-specific Quality AI and independently governed temporal queries, comparisons, reports and measured scaling. | Remaining A2 then A3 | T21–T26. Demonstrate qualified provider fallback, faithful output, disclosure, performance and return to Core. |

The part numbers above are the only delivery order. C1–C3 and A1–A3 identify feature areas and historical test allocation. The old six stages are a library of engineering requirements. F1–F3 are deferred ideas outside all five parts. Only the bounded, explicitly reviewed time windows and repeats in the work orders move forward from older Future descriptions. Conversational queries and AI interpretation of research results or insufficiency remain F1. All current research explanations are deterministic.

**Why these boundaries.** Trustworthy evidence is necessary before searching, and verified query behavior before connecting every client. Core must stand on its own for judging. Privacy and mapping governance come before model access. Independent feature switches protect a working release during Advanced qualification. The last part must test all requested Advanced capabilities even though a user can switch them off.

**Change control.** [ADR-014](decisions/014-clinical-questions.md) records all 15 decisions. [Chapter 30](30-clinical-questions.md) governs upgraded clinical behavior. [Chapter 28](28-ai-quality.md) governs Quality AI. [Implementation orders](../tasks/plan.md) govern individual modules. The [test register](../tasks/acceptance.md) owns case results. Update all affected references and the sequential journal with each change. An unexplained conflict requires reconciliation before a pass.

## Reference material from the original roadmap

The remainder preserves the existing component, infrastructure and case specifications. Interpret earlier sequence, status and authorization language as historical. For the current order and test ownership use the table above. Consult [feature integration](25-feature-integration.md), [identity](05-identity.md), [operations](13-operations.md) and [frontend requirements](22-frontend-agent.md) as needed. Never use the old archives as working sources. Preserve other agents' changes and never upload source records, provision paid services or deploy externally without explicit authority.

### Product contract and architecture

- Inputs are patients.csv, conditions.csv, medications.csv and observations.csv selected by the user as a folder or strict ZIP. Never fetch the competition data, assume a location, invent clinical outcomes or insert demo data. Temporary isolated test fixtures are allowed. Treat all source text as inert. No raw rows, credentials or private diagnostics in demos, logs or model context.
- Current code lives under backend. Python 3.12 and Django own authentication, a session and CSRF API under /api/v1, and a durable job queue. PostgreSQL owns control records, transactions and workspace policies. SQLite supports local development and disk-backed private artifacts. A separate worker assembles verified parts and runs a restricted Linux scanner. No Docker access for the web process. Hosted infrastructure in the architecture chapters is a target. Never assume cloud resources already exist.
- Trace an import from aegis/intake_client.py via aegis/urls.py to intake/accounts.py, access.py, http.py and transfers.py. Follow intake/worker.py through aegis/inspection.py, inspect_task.py, archive.py, csv_profile.py, normalize.py and quality.py. Read intake/models.py, migrations and db/tenant_policies.sql together. Preserve immutable identifiers, source digests, rule versions, membership checks and the audit trail.
- A candidate is private. Neither a clean scan nor an accepted quality baseline publishes it. Reconcile every logical record to exactly one primary disposition while preserving all findings. Distinguish pending, blocked, failed, review required, denied and suppressed results. Recheck authority at each operation, worker commit and eventual release. Never infer an answer from missing evidence.
- Backend owns calculations and permitted results. Frontend owns interaction only. Home plus Datasets, Quality, Research, Runs and Reports share a single adapter. Landing and How it works remain separate. Build the frontend once against isolated examples. Connect it in C3 only. Use the [frontend brief](22-frontend-agent.md) and four PNGs in assets. Leave preview untouched.

### Ponytail review across all five parts

Use **Ponytail** as the senior engineering review role for every module, including frontend and automation. Any agent can perform this review without a plugin. Ask in order whether the change is necessary, whether existing code already solves it, then whether the standard library, platform or pinned dependencies suffice. Choose the smallest readable implementation. Prefer one shared correction at the source. Require a demonstrated need and measured benefit for new services, caches and dependencies. Never shorten validation, privacy, accessibility, observability, tests or recovery to save lines. Record what was reused, complexity avoided, measured cost, known limit and trigger for revisiting it. A self-review cannot substitute for an independent clinical or release reviewer.

### Work allocation and automation

1. Assign one owner per module and one integrator for shared contracts, migrations and release decisions. Parallelize non-overlapping work only. A second agent may write independent expectations before seeing implementation results. Share no secrets or source files. Use the current checkout as the source of truth.
2. Pick the relevant case IDs in the allocation table below. Write expected success, refusal, boundary, retry and revocation outcomes first. Reproduce the failure or record the missing behavior. Change the smallest complete path from request through storage to observable result. Keep interfaces compatible and migrations reversible or document a tested recovery.
3. Run the [repeatable checks](24-qualification.md) for every change. Add module-specific regression checks, then affected earlier suites. A test double proves routing only. Report skipped, failed and blocked cases separately. Measure baseline and changed behavior on equivalent inputs. Never invent a target or extrapolate a small fixture to production capacity.
4. At each merge, run the same checks on a clean checkout, test upgrades from the last accepted schema and verify rollback. Use disposable services for integration. Restrict deployment credentials and real uploads to authorized environments. Do not automatically publish results, deploy, advance a gate or approve your own privileged operation.
5. Leave a handoff in the documentation after every module. Include part, revision, changed paths, command and environment, test IDs, expected and observed results, timing, failures, remaining dependencies, recovery procedure, rationale, interview question and next authorized action. Update this checkpoint, the evidence log and affected contracts together. At phase end deliver a complete code walkthrough, demonstration and troubleshooting notes.

### Source map for independent agents

| Need | Read in doc/ |
|---|---|
| Challenge, mandatory scope and visual behavior | 01-product, 02-experience, 03-motion, 22-frontend-agent |
| Services, permissions, schema and lifecycle | 04-architecture, 05-identity, 06-data-model, 07-ingestion |
| Parsing, security and permitted outputs | 08-rules, 09-security, 10-privacy |
| Exact research definition, API and reviewed bindings | 11-research, 12-interfaces, 20-terminology |
| Operations, tests, demo and AI disclosure | 13-operations, 14-verification, 15-demo, 16-history |
| Decision rationale, references and gap resolutions | 17-register, 18-references, 19-resolutions |
| C1, C2 and connected Core evidence | 23-core-c1, 24-qualification, 26-core-c2, 27-core-integration, ../backend/README.md |
| Feature integration and optional API-based AI | 25-feature-integration, 28-ai-quality, decisions/012-assistant |

All numbered names above are Markdown files. The roadmap controls sequencing. The numbered specifications control intended behavior. The current code and qualification report describe what actually works. The simulation folder contains design exercises only. Document conflicts and hold the affected release until resolved. Never weaken a privacy or correctness rule to match incomplete code.

## AI scope by capability

[AI quality analysis](28-ai-quality.md) is the implementation contract for the optional service. Read it with [ADR-012](decisions/012-assistant.md). This revision changes design scope only. No model credentials or provider calls are required to run or accept Core. Each optional release must remain removable. Keep all AI research-impact explanation in F1, even when a quality report is addressed to a researcher.

## Feature areas by product tier

| Tier | Feature area | Required behavior |
|---|---|---|
| Core | C1 · Secure intake and protected data | An authorized import produces a reconciled private candidate. An unsafe or incomplete import cannot advance. |
| Core | C2 · Research backend, CLI and API | The backend alone answers the required question, accounts for every row and protects every output. |
| Core | C3 · Frontend integration and delivery | The independently built client works against the real services from sign-in through approved results and reports. |
| Advanced | A1 · Hackathon bonuses | Consistent date shifting and independent population verification produce a defensible certification record. |
| Advanced | A2 · Collaboration, dataset management and AI quality analysis | Add separately switchable API-based explanations to governed review, version management and assisted import. |
| Advanced | A3 · Research comparisons and scale | Approved comparisons, deeper reporting and measured optimizations preserve the original answer and privacy rules. |
| Future | F1 · Research assistance and AI research-impact explanation | Explain only authorized evidence and propose typed questions for human confirmation. |
| Future | F2 · Additional sources and enterprise integration | Explicit adapters and identity providers preserve the original import and access contracts. |
| Future | F3 · Complex analysis and formal privacy | Independently reviewed analytical methods and release policies remain isolated from exact challenge results. |

**Order.** The five delivery parts above control dependencies. The table links older feature IDs to their requirements. Future rows are outside the current implementation plan.

Each accepted part delivers a usable capability with its own setup, verification evidence, documented limits and recovery path. Core must support the complete required journey with all optional features disabled. Each Advanced or Future part must work with its declared prerequisites and leave the previously accepted system usable when disabled. Test the capability alone and rerun affected earlier cases. Stop at any accepted checkpoint and retain a coherent system at that scope.

## Boundaries shared by every part

- **Backend owner** controls Django, PostgreSQL, workers, inspection, permissions, clinical rules, aggregation, verification, release history and downloads. The browser sends a typed question. The server returns only permitted presentation data. The CLI calls the same services.
- **Frontend owner** builds one React application using the [handoff prompt](22-frontend-agent.md). The agent owns routes, components, accessibility, motion, forms, request state, typed adapters and client tests. Reserve the interface for optional capabilities. Avoid dummy pages, hardcoded approvals and repeated redesigns.
- **Contract owner** maintains the [v1 interface](12-interfaces.md) and publishes the agreed schema and sanitized state examples before either side depends on them. Freeze resource names, identity context, actions, error meanings, pagination, units, status transitions and which outputs may be absent. Record changes in one place. Add optional fields compatibly. An incompatible change needs a new contract version and migration check.
- **Integration owner** in C3 switches the single client adapter, validates examples against the live service and owns end-to-end evidence. Missing backend behavior is an integration defect. Never reconstruct it in the browser.

### The handoff before parallel work

Agree the browser routes in [Experience](02-experience.md) and the exact service operations in [Interfaces](12-interfaces.md). Page URLs and service paths serve different purposes. Resolve the following contract details before freezing the first client adapter. These are proposed additions to the illustrative API.

| Needed by | Shared decision |
|---|---|
| Header, guards and session recovery | Propose GET `/api/v1/session` for visitor or signed-in state, safe identity, active workspace, effective actions, session generation and required verification step. Define CSRF initialization, MFA completion, workspace selection and logout behavior. Never send credentials or role secrets in that response. |
| Home, lists and details | Use opaque references, active workspace, authorized actions, page cursor and honest empty states. Distinguish import runs from research executions using a resource type and ID. No inference from ID format. |
| Import and Quality | Agree receipt and progress shapes, exact file roles, stage enums, review state, rule summaries, allowed transitions and retry categories. Publish byte limits as service configuration. |
| Research and Reports | Freeze typed criteria, decimal strings, question revisions, execution references, capability flags, status polling and the suppressed response. A missing numeric field can never default to zero. Define the approved Core report format and ticket redemption contract. |
| Optional modules | Use capabilities derived from the current session, project and snapshot. Separate unavailable, forbidden, pending and enabled states. Unknown actions default to disabled. The backend always rechecks authority. |

Each side tests the same approved, pending, unavailable, suppressed, failed, stale and revoked examples. The frontend agent may prototype visual states immediately. Use an isolated test harness with fictitious interface states only. No patient rows, live accounts, clinical data, fake production runs or fallback success responses.

## Core

### C1 · Secure intake and protected data

See [C1 implementation and verification](23-core-c1.md) for the current service and the remaining exit evidence.

**Backend deliverable.** A user can submit their own four files to a local or hosted intake service. The outcome is a private, reproducible candidate or an explained failure. Research access remains closed at this point.

| Work unit | Implementation responsibility | Check before accepting |
|---|---|---|
| Environment and identity | Establish configuration preflight, locked dependencies, database ownership, authentication, verification, MFA, revocable sessions, personal and limited organization workspaces, roles, grants and audit. | On a clean environment verify required services, pooled-connection isolation, stale membership denial, owner safety and session revocation. |
| Transfer and isolation | Accept files, folders and strictly inspected ZIP. Bind expiring resumable transfers, checksums and immutable object versions to workspace and user. Enforce scan coverage, sandbox budgets, cleanup and safe errors. | Pause, resume, cancel, retry, replace a part, exceed a limit and simulate a skipped scan. Only complete inspected bytes advance. |
| Data integrity | Validate the four schemas, parse complete logical records, handle invalid and duplicate rows deterministically, resolve parents, normalize dates and exact units, and retain evidence gaps. Implement review holds and restricted quality summaries. | Reconcile every file by ordinal, including multiline records. Test a duplicate invalid prescription and a broken reference. No silent row loss or orphan in protected data. |
| Private candidate | Scope pseudonyms and processing jobs, derive ages on original dates, retain only needed event relationships, seal the candidate, track version dependencies and support cancellation, safe retries and deletion. | Inspect protected fields and diagnostics for leaked source information. Replay identical inputs without duplicate records. A failed attempt cannot change the active pointer. |

**Exit evidence.** Sanitized import manifest, per-file reconciliation, inspection evidence, restricted schema review and negative access results. Validate complete input against a user-supplied authorized folder. Without it, label full-file validation blocked. See [identity](05-identity.md), [data model](06-data-model.md), [lifecycle](07-ingestion.md), [rules](08-rules.md) and [sandbox](09-security.md).

**Core explanation checkpoint.** Map trusted intake and rule codes to plain-language stage, reason and next step. Distinguish an unsaved picker failure, a blocked file, incomplete evidence, rejected records, duplicate records and review holds. Verify Q01–Q03 in the backend and repeat through the C3 UI. No AI routing or impact explanation.

### C2 · Research backend, CLI and API

**Entry.** C1 evidence accepted. Use the sealed candidate and approved terminology. No frontend dependency.

| Work unit | Implementation responsibility | Check before accepting |
|---|---|---|
| Eligibility and vocabulary | Implement approved code, product and ingredient bindings, coverage checks, exact decimal comparison and explicit evidence sufficiency. | Confirm positive, negative, combination and conflicting products against [the dictionary contract](20-terminology.md). Unknown relevant evidence blocks the affected result. |
| Research engine | Implement distinct-person diagnosis, medication, age, lab and timing criteria. Select earliest exposure before age filtering. Require all lab predicates on one observation. Keep the saved question and snapshot immutable. | Test the required template and variations against independently reasoned expectations. Check birthdays, leap years, same-day tests, refills and duplicate events. Compare membership privately, including equal-sized wrong sets. |
| Publication and disclosure | Apply ordinary publication gates, current permissions, minimum floor 10, complementary suppression, atomic history, safe outputs, report tickets, revocation and deletion. | Run simultaneous publication and disclosure attempts. Withhold zero through nine identically. Verify missing evidence, suppression and failed processing remain distinct. |
| CLI, jobs and API | Provide the one-command folder path, inspection status, quality, publication, vocabulary, validation, counts, saved revisions, execution status, basic reports and protected downloads. Enforce bounded scheduling, idempotency and cancellation. | Run from a clean environment with a path containing spaces and a second compatible folder. Compare CLI and API decisions. Validate retries, stale state and revocation. Test endpoints directly before C3. |

**The mandatory question.** Count distinct people with SNOMED CT `44054006` at any recorded date, age at least 18 at the first recorded metformin-containing prescription, and a LOINC `4548-4` measurement strictly above 5.7% on a later written calendar day. No answer, source location or expected row count is hardcoded. Use [the precise semantics](11-research.md).

**Core and bonus boundary.** The [product brief](01-product.md) describes the final certified target. For this proposed split, Core runs the same required definition explicitly under the ordinary profile. The matching CLI option and explicit profile label in the UI must be agreed before C2 sign-off. The completed system retains the challenge default described in the [CLI contract](12-interfaces.md). During Core, derive day relationships on a private per-person timeline and event age inside trusted processing. Keep original dates out of research outputs and protected publication. Use one timeline abstraction for both profiles. If a required protected fact cannot be represented safely, block the affected operation. Core still needs independent correctness tests. A1 adds the operational second evaluator, shifted-date representation and certification. A request for the challenge certification profile must remain unavailable until every [certification gate](11-research.md) passes. Never silently downgrade it.

**Exit evidence.** CLI transcript with private details removed, independent expected-versus-observed results, authorization and privacy matrix, API schema and contract results, job and recovery traces, baseline performance and a safe report. An unapproved dictionary or failed coverage assessment blocks affected claims. No claim of completed bonus certification.

### C3 · Frontend and backend integration

**Entry.** C2 backend checks passed and the frontend agent has delivered an independently tested client with both themes and all eight principal pages. The final Core part is integration.

1. Replace the isolated test adapter with the live v1 adapter. Verify authentication, CSRF, redirects, workspace switching, expiry, MFA, error handling and authorized account menus. Confirm production cannot load test providers.
2. Exercise Landing → Home → Datasets → Quality → Research → Runs → Reports with user-supplied synthetic files. Test the separate guide, direct URLs, refresh, interrupted upload, saved drafts and a second dataset version. Confirm the same execution and snapshot on screen, via API and in the approved report.
3. Test delayed searches, repeated Q → V → Q, cancellation, retry, two browser sessions, changed workspace, revoked grants and concurrent disclosure. Inspect rendered and hidden output channels. No stale result, unauthorized download or suppressed number may survive.
4. Check keyboard, touch, screen reader, responsive layout, themes, motion fallbacks and performance using [the client acceptance criteria](22-frontend-agent.md). Measure backend latency separately from network and rendering. Test an import competing with a small query.
5. Verify a clean local installation and the hosted configuration in an authorized isolated environment. Check HTTPS, private storage, real scanner verdicts, secrets, health, monitoring, backup restoration and rollback. Public deployment requires the actual environment and authorization. Record blocked hosting separately. Do not label a local run web-ready.

**Exit evidence.** Browser and CLI parity, real end-to-end run, release-channel inspection, visual captures, accessibility and performance findings, restore exercise, known limits and a clean submission rehearsal. Include three bad-input cases, a short demo, one-page explanation, setup instructions and an honest AI-use log under [the demo guide](15-demo.md). Complete a code walkthrough from a user action to the database decision and back. Core must function with every optional capability disabled.

## Advanced

### A1 · Date shifting and original verification feature

- **Build.** Add a nonzero deterministic date shift for each scoped person across every retained date. Preserve the original age fact. Introduce the independent Python evaluator alongside the PostgreSQL calculation. Compare actual private members, first events and qualifying tests across original and shifted representations. Bind the attestation to a sealed candidate and every dependency. Expose only approved verification evidence in existing Quality, Runs and Reports views.
- **Verify.** Test non-leap anniversaries, age-boundary shifts, null endpoints, tied starts, interval equality, equal counts with different people and a stale or cancelled candidate. Verify member sets both ways. A disagreement must preserve the former active snapshot. An accurate small result remains withheld.
- **Exit.** Record reproducible comparisons on the authorized input and the challenge-mode CLI and web results. Demonstrate both bonuses, update the demo evidence and explain why two equal counts can conceal different memberships. Keep the Core profile functional. No certification badge without matching evidence.

### A2 · Collaboration, dataset management and AI quality analysis

- **Build.** Add institutional verification, delegated review, guest invitations, expiry, renewal, appeals, teams, governed sharing and organization policy management. Extend strict import with reviewed aliases, saved mappings, assessment-only runs, compatible drift comparisons, controlled key migration and deterministic operational previews of version changes. Keep strict import and personal use independent.
- **Verify.** Exercise invitation races, explicit deny versus a valid grant, reviewer independence, last-owner transfer, download revocation during transfer, changed header fingerprints, incompatible baselines, reused source IDs and failed key migration. Test with two organizations and distinct users.
- **Exit.** Demonstrate authorized collaboration and revocation without residual access. Show audit and rollback evidence. Enable each optional action only where supported. Core access control, anomaly holds and revocation always remain mandatory.

#### A2 optional Quality report

Deliver the following within A2. Each step has its own verification and can remain disabled without affecting the rest of A2.

1. **Evidence and policy.** Derive version-bound primary issue groups from finalized intake evidence. Apply audience and external-processing checks. Use existing role values to assign owners Simple, data managers Technical and assigned reviewers Researcher. A future researcher needs an explicit quality grant. No mode selector. Verify Q04–Q07 and repeat Q01–Q03.
2. **Routing.** Configure approved API providers, secrets, policy and budgets outside source. Discover account-visible models asynchronously, qualify and rank them by task, locale, usefulness, reliability, latency and cost. Freeze eligible evidence per request. Recover from an interrupted response with a fresh complete attempt on another eligible route. Enforce policy stops, bounded cost, cancellation and a local fallback. Verify Q08–Q12, including two independently approved providers before claiming multi-provider readiness.
3. **Integration.** Add optional Quality capabilities, scoped background jobs, grouped guidance, reviewed languages, preset questions and protected download. Keep the ordinary page functional throughout. Verify Q13–Q15, repeat Core with the feature off and demonstrate rollback. Record a code walkthrough and measured usability, throughput, latency, spend and safety results. If results do not justify model use, retain the local experience.

**Exit evidence.** Apply [the full Q-series checks](28-ai-quality.md) to the delivered scope. An unavailable provider must never block a user import. Label unqualified integrations disabled and incomplete. No study, patient-count or research-impact inference belongs in A2.

### A3 · Research comparisons and measured scale

- **Build.** Repeat Q15 with AI research-impact explanation absent. Add governed deterministic single-parameter sensitivity, safe attrition, cohort and version comparisons, richer approved report formats and reproducibility packages. Optimize measured bottlenecks with suitable indexes, bounded cache reuse, worker allocation and queue tuning. Retain one backend source of truth for every aggregate.
- **Verify.** Change one parameter at a time. Test nested groups, complements, previously disclosed cells, permissions changing during a cache hit and concurrent related releases. Benchmark cold and warm runs with ordinary and skewed workloads, including 1, 10 and 100 concurrent users. Compare correctness, p50/p95/p99, error rate, memory, disk, queue time and lock contention against C3.
- **Exit.** Accept only measured improvements with unchanged permitted membership, permissions and disclosure results. Disable any comparison or renderer whose output cannot be assessed safely. Record tested capacity and rollback results. A 100-user experiment is not a capacity guarantee.

## Future

| Part | Optional implementation and dependency | Verification required before enabling |
|---|---|---|
| F1 · AI assistant | Only F1 may add AI research-impact explanation. Bind an authorized execution to its snapshot, approved limitations and independent release decision. Use Research or Reports. Offer conversational support and typed definitions with human confirmation. Keep this task and permission separate from A2. | Run Q16 and F1a–c. Test ambiguous requests, misleading uploaded text, unavailable model and unsupported concepts. No raw records, credentials, direct SQL, autonomous execution or privilege change. Disable the model and rerun Core unchanged. |
| F2 · Interoperability and enterprise identity | Add individually approved FHIR, Parquet or external source adapters, and optional institutional SSO. Keep user-initiated imports and existing quarantine, lineage and account controls. | For each adapter compare equivalent authorized cases with CSV, test lost fields, version changes and unauthorized sources. Verify account linking, membership removal, logout and provider outage without granting unintended access. |
| F3 · Advanced methods and privacy | Consider longitudinal windows, repeated-event rules, grouped statistics and independently reviewed formal privacy methods. Keep exact challenge results on their existing policy. | Document assumptions, selection and tie rules, missingness and limits. Require reference calculations, statistical review and separate disclosure evaluation. Formal mechanisms need their own contribution and budget evidence. Disable unsafe methods without affecting ordinary counts. |

Future capabilities need their own acceptance records before activation. They do not justify collecting real patient data or enabling new data sources by default.

## Verification ledger

The [16 supplemental quality and AI cases](28-ai-quality.md) are tracked separately from the historical table. C1/C3 own Q01–Q03, A2 owns Q04–Q15 with Q15 repeated in A3, and F1 alone owns Q16. Continue to run the existing F1a–c scenarios. No new test pass is claimed.

The following groups assign a primary acceptance checkpoint to all [75 existing cases](14-verification.md). A case can be exercised earlier and repeated later. Each range is inclusive. Advanced checks supplement the existing suite.

| Checkpoint | Primary cases | Count |
|---|---|---:|
| C1 | I02–I11, I13–I14, P06, P08, P10–P15, G03–G08 | 26 |
| C2 | I01, I12, R01–R12, R15–R16, P01–P04, P17–P18, G11–G12, G15 | 25 |
| C3 | U01–U10, P05, P09, P16, G02, G10, G16 | 16 |
| A1 | R13–R14, P07, G13–G14 | 5 |
| A2 | G01, G09 | 2 |
| A3 | G17 | 1 |
| Total | Original 58 plus 17 design-review cases | 75 |

During Core exercise the applicable portions of later cases, including original-calendar leap days, independent expected membership, disabled certification and safe behavior with no cache. Repeat cross-phase cases when their optional capability becomes available. In particular, exercise the ordinary profile of G13 at C2 and complete it at A1, G02 after A2, and G10 and G16 after A3. A partial exercise has no full-case pass.

### Common acceptance rule

For each part, record the build, authorized input reference, environment, dependency versions, required cases, expected and observed outcomes, restricted evidence links, unresolved defects and reviewer. Each case is unexecuted, passed, failed or blocked. Missing access, files, service configuration or review counts as blocked. Never count it as passed.

Advance only when required behavior is demonstrated and earlier applicable checks still pass. Stop on incorrect membership, unexplained row loss, unsafe release, broken isolation, stale authorization, impossible recovery or a required journey that does not work. Keep the last accepted version available. Disable new capabilities and verify rollback without erasing disclosure or audit history.

After each module, document its purpose, data flow, key decisions, alternatives, errors, tests, measured performance and one interview question. After each phase, walk through the complete working path and update the [evidence history](16-history.md). Keep public demonstration material separate from private diagnostics and study notes.
