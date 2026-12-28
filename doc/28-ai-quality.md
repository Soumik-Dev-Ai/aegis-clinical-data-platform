# AI-powered data quality analysis

> [Part 5](../tasks/plan.md#part-5--explain-quality-and-scale-research) owns A2 quality explanations and T21–T23. Repeat Q15 during A3 comparisons. Quality may explain import failures. Core and Advanced research results and insufficient-evidence messages use reviewed English templates. AI research interpretation and chat stay in Future.

[Roadmap](21-roadmap.md) · [Quality workflow](02-experience.md) · [Decision](decisions/012-assistant.md) · [Connected Core evidence](27-core-integration.md)

**Design only, awaiting implementation.** A person looking at a failed import should be able to answer “What happened, what can I check, and how will I know it worked?” Core must answer those questions without a model. Advanced A2 adds optional API-based AI explanations to Quality. **Only Future F1 may explain the impact on research.** No configuration, model, provider approval or test pass is implied by this plan. Aegis remains limited to authorized, user-selected synthetic data.

## Scope and release boundaries

| Part | User-visible outcome | Boundary |
|---|---|---|
| C1 and C3 | A readable reason, processing stage, safe next step and available reconciliation for a selected import. Useful even offline from model providers. | Deterministic messages from rules. No model calls, credentials, assistant UI or research-impact interpretation. Verify coverage before claiming this works for every error. |
| A1 | Existing date-shift and independent verification evidence. | No AI dependency. |
| A2 | An optional AI Analysis section in Quality groups related findings, prioritizes checks within the same severity and prepares a short or detailed guided report for the authorized audience. | Only import quality, review state and correction guidance. No research inputs, outputs or inferences. Can be switched off independently of collaboration and mapping. |
| A3 | Existing deterministic comparisons, reports and scale improvements. | No AI interpretation of comparisons, version effects, missing evidence or cohort outcomes. |
| F1 | Separate opt-in research-impact explanation and conversational help with approved questions or results. | Requires independent acceptance. Can reuse provider routing without depending on A2 report state. F2 and F3 require no model. |

A2 cannot estimate how many patients were lost, predict a changed answer, claim a study is biased, infer a diagnosis, or call a dataset suitable for research. This applies to titles, translations, exports, explanations for researchers and follow-up controls. Operational consequences such as “This version is waiting for review” are allowed when recorded. A later F1 release does not expand A2's data access.

## From an unreadable failure to a useful report

1. In Datasets, detect obvious missing file roles before submission. Give local guidance immediately. If the server received no import, there is no saved run to summarize. A request rejected before creation can show a safe service error.
2. For a saved import, open Quality from Datasets or Runs. Bind the view to workspace, dataset, import and attempt. Display the deterministic status and actions first. Preserve them while loading any optional result.
3. When the service offers the capability, show **Explain with AI** in the Quality page's **AI Analysis** section. Explain the data categories sent, workspace-approved provider pool, possible failover, expiry and limits before the first request. Use workspace policy plus an explicit request. No automatic call on upload, navigation, hover, failure, or sign-in.
4. Resolve one role-based view on the server. Let the user choose a supported language and expand detail within that view. Show progress, cancel and a readable local fallback. A repeated click reuses an eligible job. A change of workspace or run clears old content and cancels polling.
5. Present an overview, issue groups ordered by blocking status, affected canonical file/field when available, approved counts with units, why a rule fired, possible checks, and a prioritized checklist. Mark observed facts, possible causes and unavailable evidence distinctly. Each issue links to its approved rule explanation and source stage. Always include unresolved blockers and a route back to the full permitted deterministic list.
6. Offer bounded follow-ups such as “Why did this happen?”, “What should I check first?” and “How do I verify the fix?” using reviewed choices within the same view. Resolve locally when possible. No open-ended prompts in A2. Permit a separately authorized, accessible printable/downloadable report with the same limits. Do not add another primary navigation destination.
7. The user checks the source locally and initiates a new import, or an authorized reviewer handles a hold. Preserve the old run and its report until expiry. Never auto-edit, fill in missing values, bypass a scan, approve a hold, publish, or suggest inventing clinical facts. Only the next validation establishes whether a correction worked.

### Worked example for a nontechnical owner

Illustrative synthetic evidence only. Assume the audience may see these totals and the primary reason for all rejected observations is REF-001. The example does not describe a measured upload.

> **Some observation records could not be linked.** Of 1,000 observation records, 940 were accepted, 35 were rejected, 15 were duplicates and 10 need review. These are record counts. Several records may belong to the same person.
>
> **Why the 35 were rejected** — The system could not connect each observation to a usable patient entry. The report does not establish why the link was missing.
>
> **What to check** — Confirm that the patient and observation files came from the intended export. Ask the data manager to check that the references match. Keep the original files unchanged.
>
> **How to verify** — Import the corrected files as a new version. Check the link errors again and ask the reviewer about the 10 pending records.

If only the four totals exist, omit the link diagnosis. If counts are withheld, omit totals, percentages, comparisons and other clues that could reveal them. A language change must preserve the exact same permitted facts. Use English as the baseline. Bengali is a suggested second language, subject to independent review. Never silently guess a translation.

## One explanation mode per authorized user

Mode controls presentation. Access to the underlying run, every fact and every action is checked separately. The existing Membership model has exactly one role per user per workspace. The first three mappings below are recommended product defaults for those actual role values. Later roles require explicit grants and policy support.

| Active role in this workspace | Single mode | What the person gets |
|---|---|---|
| owner, including personal owner | Simple | Plain-language summary, priority, next step, person to contact and how to check again. Ownership alone confers no new dataset grant. |
| data_manager | Technical | Canonical field and file roles, approved rule IDs, relevant profile/rule versions, reconciled permitted counts and a repair/revalidation checklist. No raw examples. |
| reviewer with assigned quality access | Researcher | Methods-focused explanation of validation criteria, denominators, evidence gaps in the check and review questions. No research-impact narrative or new approval power. |
| Future project lead or researcher with an explicit quality-summary grant | Researcher | The same style, restricted to their separately approved summary. Research access alone is insufficient. |
| Future organizational administrator with a specific summary grant | Simple | Only operational facts released to that administrator. |
| Other roles including guests, auditors, support and platform staff by default | None | No AI capability or report. Existing non-AI rights remain independently governed. |

For the same REF-001 finding, the Researcher view explains that linking requires a usable parent and that the denominator is observation records. Technical gives REF-001, the affected canonical reference field if known, and the parent validation checks. Simple uses the example above. Every view uses accessible language. A mode name is never a permission.

Require an active session, membership, applicable MFA, run visibility, explicit explain permission, any required assignment, workspace opt-in and an eligible audience projection. Denies, revocation and expiry win. With future overlapping roles resolve one explicitly scoped effective role for the operation. Deny ambiguous mappings. Never union modes or allow a client role, locale, URL, prompt or cached report to select extra detail. Return only the resolved mode. Recheck on enqueue, each outbound attempt, completion, read, follow-up and download. Invalidate on any relevant grant, assignment, policy or membership-generation change, including removal and rejoining. A second user must request a separate report.

## Evidence contract and intake integration

**Current boundary.** In the backend, intake/transfers.py checks membership and resolves an undeleted workspace import for the quality read. The response includes status, reason, selected inspection metadata and the report minus the private artifact digest. intake/worker.py adds review evidence after normalization. aegis/normalize.py records the private ledger including findings and duplicate references, and produces file totals and selected metrics. This is not a complete public reason histogram. Early failures may have no ledger. The browser's Quality.tsx and service adapter currently consume the ordinary endpoint. There is no existing AI service or AI-specific authorization in this path.

| Available evidence | Deterministic handling | AI eligibility |
|---|---|---|
| Local picker, missing role or duplicate selection before creation | Explain expected file roles and how to reselect. Never invent a run. | None |
| Transfer pending, expired, cancelled, interrupted or out of quota | Show known stage and authorized resume, retry or contact options. | Local only |
| Quarantined, blocked by inspection, unscanned, scanner unavailable or infrastructure failure | Give the safe status. Distinguish a scan failure from a confirmed rejection. Keep untrusted content isolated. | Local only, no provider receives security diagnostics |
| Structural validation stopped after inspection | Map a recorded safe code to required role, canonical column, encoding or format guidance when known. No fabricated row totals. | Only if policy allows a terminal reviewed diagnostic and a trusted code exists |
| Normalization completed | Reconcile the ledger and explain permitted rejection groups separately from duplicate, held and accepted records. | Eligible with approved evidence |
| Run-level drift hold, incomplete evidence or an unknown code | Describe the recorded hold or limitation. Do not assign blame to a particular row. | Only recognized releasable facts. Use local guidance if insufficient |
| Clean, deleted, superseded attempt, withdrawn access or expired evidence | Clean imports need no analysis. Preserve ordinary history only where still allowed. | No new call for these states. Revoke stale reports |

During intake, derive compact aggregates in a trusted worker from finalized evidence. For an authorized earlier run, use the same trusted derivation only if the sealed evidence still exists and matches. Never reopen quarantined files to enrich a report. Avoid rescanning a large ledger per click. A missing summary must leave the original import outcome intact.

- Bind each group to stage, canonical role, optional canonical field, ruleset/profile revision, disposition, primary rule, count unit and evidence reference. Use a versioned dictionary of safe labels, severity, allowed checks, caveats and verification steps. Unknown or ambiguous field means omit it. Do not derive labels from uploaded headers.
- Per file, accepted + rejected + duplicate + held equals the number of parsed logical records for a completed reconciliation. Count one primary disposition per record. Count each rejected record once by its recorded primary reason. Secondary findings can overlap. Never add these together as rejected records. Keep file-level failures, review flags and records in separate denominators. Reconcile before redaction and stop detailed reporting on mismatch.
- REF-001 means no usable parent link. MED-001 indicates missing medication start under the current rule. DUP-001 marks a duplicate. PAT-003 can trigger review. Bind descriptions to the actual ruleset. Never convert a hold into a rejection. Distinguish absent evidence from zero.
- Determine severity locally from the actual blocking decision, then review requirements, repairable rejected records and informational findings. Only reviewed possible checks are allowed, always marked as possibilities. If multiple reasons exist, retain all permitted blockers and expose remaining details by bounded pages. Do not let a model hide a serious issue.

## Service boundary and proposed API

Keep the existing quality read backward compatible. Introduce optional capabilities there for the selected run, including eligibility, resolved mode, supported locales, permitted actions, explanation version and a safe unavailability reason. Missing capabilities mean the existing experience. Do not return other modes or routing secrets.

All proposed endpoints below are relative to `/api/v1/workspaces/{workspace_id}/runs/{upload_id}/quality`. The run ID here is the import ID. Use existing same-origin session, CSRF for mutations, tenant isolation, bounded request size and error conventions. The job identifier is opaque and scoped to the full path and requester.

| Operation | Request and response | Enforced behavior |
|---|---|---|
| POST /explanations | Approved locale, expected attempt and evidence revision, idempotency key. Return 202 with job reference and poll delay, or 200 for an authorized reusable report. | Reject unexpected fields including prompts, file content, role, provider or model overrides. Bind key to requester, scope and payload. A reused key with changed intent is a conflict. |
| GET /explanations/{id} | Return queued, running, ready, fallback, cancelled, expired or failed. Include approved content only when deliverable. | Poll with bounded backoff, stop on terminal state, navigation or denial. Use private no-store responses. Never stream partial model tokens. |
| POST /explanations/{id}/cancel | Idempotent stop request for the owning principal. | Stop pending attempts, abort in flight where possible, discard late responses. Already completed jobs retain their terminal state. |
| POST /explanations/{id}/questions | Allowlisted question ID and a permitted issue reference. | Resolve against the same snapshot and mode using the local checklist. Reject unsupported questions. No arbitrary chat. |
| POST /explanations/{id}/download | Request a fresh scoped ticket for a rendered report. | Separate export permission. Reuse protected delivery, reauthorize on redemption and during delivery. No public link. Disable if safe delivery is unavailable. |

Use existing unauthenticated and object-hiding conventions. Return invalid input for unsupported options, conflict for stale evidence, and rate-limited responses with a retry delay for exhausted request quotas. Never include provider errors or secret metadata. The normal Quality page remains available. A denied request gets no report, including fallback. A fallback for a still-authorized person is labelled **Standard explanation**.

**Job lifecycle.** A new request enters queued. A worker with a current lease moves it to running. Only a complete validated plan can become ready. A local report after service failure becomes fallback. An unavailable authorized local result becomes failed. Cancellation and expiry stop active work. Revocation hides the resource even if a job finished earlier. Serialize state changes against the current lease and request version. A transport retry is an attempt within the same running job. Requeue after a lease loss only while the deadline and attempt budget allow.

**Report envelope.** Return the selected run and attempt reference, as-of time, mode, locale, origin (AI-assisted or standard), evidence revision, ordered sections, approved facts with units, rule explanations, caveats, next steps, verification actions and expiry. Render the same permitted content in the accessible download. Include a correction path to report inaccurate guidance through a fixed issue category. Suppression must survive headings, accessibility labels, tooltips, downloads and all language variants.

**Storage.** Reuse the existing job, worker lease, audit and delivery patterns. A separate tenant-scoped explanation record references the requester, current membership generation, workspace, dataset, import and attempt, evidence digest, disclosure decision, policy and dictionary revisions, mode, locale, request key, routing policy, state, lease generation, timestamps, expiry and validated presentation choices. Store bounded per-attempt operational metadata separately. Enforce uniqueness for the logical request and one winning completion. Apply database tenant policies, retention and deletion to every derivative. No model credentials, raw prompts, provider completions or copied private ledger in these records.

**Reuse.** Key any report by all authorization and evidence bindings above plus task, template, translation, output schema and routing approval versions. Revalidate the selected provider/model approval and disclosure before serving. Deduplicate concurrent requests and reserve budget once per attempt. A short-lived failure must not permanently cache a fallback. Proposed maximum report lifetime is 24 hours or earlier source, policy, session-bound delivery or grant expiry as applicable. Revoke access immediately on invalidation, then purge derived copies under the deletion policy. Disclose that downloaded copies cannot be recalled.

## What the API model can do

1. The trusted service authorizes the person and obtains a separate release decision for the audience and for external processing. Internal operator visibility alone never authorizes transmission. Evaluate linked counts, complementary suppression and prior releases before constructing any view. If even the presence of a rule would reveal a withheld fact, omit it and any derivative hint or use a generic local message.
2. Build an allowlisted task from reviewed generic issue categories, canonical schema aliases only if authorized, ephemeral issue tokens, safe remedy options, language and presentation style. Keep names, arbitrary headers, filenames, paths, row data, cell values, dates, user questions, identifiers, digests, free text, scanner details, counts and research results out of model input. Use opaque per-request tokens with no persistent meaning. A schema check on the serialized outbound request must fail closed.
3. The API model selects useful groupings, orders checks of equal priority, selects reviewed explanatory phrases and proposes an ordered checklist from the approved options. It may choose which reviewed possible cause to explain when its prerequisites are met. Require structured output containing only allowed references and choices. Keep tokens small by limiting issue groups and using the deterministic remainder list. No SQL, tools, browsing, attachments, direct application access or actions.
4. Treat every response as untrusted. Enforce size, schema, reference membership, uniqueness, mandatory coverage, severity order, evidence-to-remedy compatibility and language availability. Reject additions, prose outside the contract, unsafe markup, links, guessed causes, invented facts and attempts to change policy. The server inserts authorized numbers, localized text and rule citations from verified sources after validation. This constrains factual statements and makes each sentence traceable.
5. If the result fails policy, discard it, audit a safe category and provide the authorized local report. If grouping is unhelpful, users can always view the original rule list. Compare usefulness against the same deterministic template before enabling AI. An unsupported locale falls back to a clearly labelled reviewed language. A translated report cannot unlock additional facts.

The model improves organization and explanation choice. The server controls factual wording and arithmetic. This deliberately limits free-form generation for A2. Test the usefulness of this trade-off with nontechnical readers. If the standard explanation performs equally well, keep it as the default and avoid a paid call for that case.

## Dynamic model discovery and selection

Use hosted **API-based LLMs** through a server-side routing service. No fixed inference model ID, provider priority list or default model in source, browser bundles, prompts or migrations. Provider-specific API adapters know the approved protocol. Operator configuration identifies approved providers. Never infer a provider by sending a key to several services or by executing supplied API code.

### Provider onboarding and refresh

1. A platform operator registers a provider, approved endpoint and API version, region, credential reference in a secret manager, allowed tasks, tenancy restrictions, processing and retention terms, spend limits and a disable switch. Workspace administrators may narrow that pool. Review data-use terms and regional routing independently before activation. Keep discovery and generation credentials separately scoped where supported. Prevent arbitrary URLs, cross-host redirects and client-provided credentials.
2. Authenticate only to the configured provider and list models available to the service account. Follow bounded pagination, normalize provider and model identities, deployment or revision, generation capabilities, context/output limits, supported response format, region and observation time. Validate metadata. Never treat model names or descriptions as instructions. Record the identifier dynamically for traceability.
3. On enrollment, rotation, scheduled refresh and a stale-model error, refresh asynchronously with a single refresh per provider. Proposed refresh every 15 minutes, hard expiry after one hour. Atomically replace the catalog only after a complete successful listing. Respect explicit revocations immediately. A partial page or timeout does not prove that models were removed. Exclude providers without safe discovery until a supported discovery adapter exists. No guessing IDs.
4. Listing proves visibility only. Join a governed price and policy registry with disposable, non-sensitive capability probes and a reviewed evaluation suite. Validate structured output, locale comprehension, safe grouping, correct remedy selection, latency and refusal behavior. Newly discovered or changed versions begin ineligible. Auto-qualify only under a preapproved policy after every required check passes. Unverifiable revisions, missing cost bounds or unapproved routes are ineligible. Track alias changes and requalify on drift.
5. Maintain a last known good catalog only within its validity window. Disable removed models, denied keys or expired approvals immediately. Background discovery and evaluation must have their own rate and cost ceilings. No model catalog calls in the import path.

Provider catalogs differ. For example, [OpenAI's model list](https://developers.openai.com/api/reference/resources/models/methods/list) describes organization visibility, [Google's model resource](https://ai.google.dev/api/models) describes supported methods, and [Claude's list endpoint](https://platform.claude.com/docs/en/api/models/list) supplies a separate provider contract. These are integration references only. Recheck the chosen API versions during implementation. No commercial provider is selected here.

### How “best available” is determined

First exclude any candidate that fails task authorization, workspace policy, residency, processing terms, current discovery, safety checks, locale, schema, request size, health, quota, deadline or remaining budget. An external processing denial ends routing. Never relax a constraint to find a fallback.

Rank eligible candidates using measured performance on the same task, locale and mode. Proposed initial score out of 100 uses 50% human-reviewed usefulness and fidelity, 25% recent valid completion rate, 15% latency and 10% estimated cost. Normalize each to 0–100 against fixed versioned benchmarks. For latency and cost use 100 at or below the target and zero at the configured ceiling, interpolating between them. Count validated completions only. Use qualified probe results for cold starts, require minimum evidence and exclude stale results. Resolve ties by lower expected cost, then stable provider and model identity. Keep thresholds configurable. Safety and permissions cannot be offset by a high score.

For example, eligible candidate A with scores 96, 98, 80 and 70 receives 91.5. B with 92, 99, 95 and 95 receives 94.5. B starts first, A remains available if independently eligible. A cheaper model outside the permitted region is excluded regardless of score. These numbers are illustrative. Record policy revision, score components and selected identity for the operator without exposing credentials to end users.

### Mid-request interruption and provider fallback

Persist a single logical job. Acquire a lease, check remaining time and budget, then attempt one eligible route. Failover starts a fresh complete request from the same authorized snapshot. Discard partial output. Never append a second model's text to a first response, send the failed response to another provider, or expose unvalidated output. Check that the alternate provider may receive the identical safe projection. If it cannot, skip it.

| Event | Action |
|---|---|
| Timeout, broken stream, transient provider error | Invalidate the attempt, mark the route unhealthy as appropriate and rerank untried eligible routes. Prefer a different provider for provider-wide problems. |
| Model removed or unsupported | Invalidate that catalog entry, schedule refresh, try another qualified model. |
| Provider throttled | Observe retry-after and scope. Avoid every route affected by the exhausted quota. Choose an independent eligible route within budget. |
| Credential rejected | Disable the affected credential scope and alert operations. Never reuse the key elsewhere. Only a separately authorized healthy provider can continue. |
| Truncated transport or purely malformed response | Discard it. One bounded alternative is permitted if input and policy checks still pass. |
| Safety refusal, policy violation, prompt-like output, unsupported factual claim or unsafe input | Stop routing. Never seek a model willing to override the decision. Use approved local guidance if authorized. |
| Revoked access, cancelled job, deleted evidence or stale attempt | Stop, fence late workers, suppress the result and invalidate tickets. No fallback disclosure. |
| Exhausted providers, budget, deadline or disabled integration | Provide the standard explanation locally to the still-authorized person. Leave import, research and other jobs unaffected. |

Proposed starting limits are three distinct attempts total including the first, eight seconds each within a 25-second job deadline including queue time, 2,000 input and 600 output tokens per attempt, ten issue groups per model request, and one in-flight analysis per user and import. Stop early if remaining time or cost is insufficient. Open a provider circuit after three consecutive transient failures for 60 seconds and recover through a single harmless probe. Scope failures by model, provider or credential as appropriate. Honor longer provider backoff. Tune with evidence. Reserve the worst-case cost before each call, including uncertain charges for interrupted attempts. Never promise exactly-once provider billing.

Use an independently bounded queue so model outages cannot occupy import, scanner or research capacity. On worker loss recover only a current lease with the remaining attempt budget. A late response cannot overwrite a newer success. Commit once using the job and attempt generation, current evidence binding, grants and routing approvals. Record a sanitized failover chain. Tell the user if a backup service completed the report without exposing sensitive diagnostics.

### Example of an interrupted request

An authorized owner asks for help with two known issue groups. The best qualified route starts returning a structured plan, then disconnects. The worker discards every partial choice and marks the attempt closed. It checks authorization, eligible providers, deadline and remaining spend again. A second provider receives the same safe categories and choices using fresh temporary references. The server verifies the completed plan, inserts only the permitted counts and shows one Simple report. If the original provider later finishes, its expired attempt cannot write. If the owner lost access in the meantime, neither response can be displayed.

## Cloud operations, release and rollback

- Keep external access in the optional routing service. Use a narrow authenticated internal interface, encrypted transport and egress restricted to approved endpoints. The inspection sandbox remains isolated. The router has no access to uploads, raw storage, private ledgers or research tables. The application worker resolves the authorization and builds the projection. The browser never calls a provider directly.
- Begin with external processing disabled. Activate first with reviewed synthetic diagnostic examples, then a workspace canary. Require two independently qualified API providers and demonstrate a real authorized failover before describing the release as multi-provider. Degraded operation can continue with one remaining eligible route. Disable AI for an individual workspace, provider, model revision or globally without redeploying Core.
- Record who requested, which workspace and protected evidence reference, policy and template revisions, consent event, mode, route, decision, completion source, duration, token usage, cost estimate and sanitized failure category. Keep tenant-scoped audit separate from aggregate metrics. Exclude raw prompts, responses, headers, secrets and clinical content from logs, traces, analytics and exception reports.
- Inspect queue depth, cache reuse, time to first useful local explanation, end-to-end p50/p95/p99, validated completion rate, fallback rate, invalid output, blocked egress, spend per accepted report, language coverage and user-rated usefulness. Compare cold and warm runs with AI off, healthy, throttled and unavailable. Alert on unexpected egress, approval drift, budget pressure, persistent failures and access after revocation. Disable affected routes on suspected disclosure and follow the incident process.
- Use server-enforced per-user, workspace and global request and spend limits. Require configured limits before enabling. Never delay import confirmation for discovery or generation. On rollback stop dispatch, fence active jobs, invalidate affected reports and tickets, revoke compromised credentials, retain minimal permitted audit evidence and verify a clean Core journey with no provider traffic.

## Future F1 only — AI research-impact explanation

A separate permission, feature switch, task, evidence schema, release decision, queue quota and cache namespace apply in Research or Reports. The user selects a specific authorized research execution and asks how a documented quality limitation affects interpretation. A deterministic service first verifies snapshot lineage, question revision, methodology, approved quality limitations and the audience's released evidence. No join from private intake counts to a research answer is permitted.

Where the approved evidence supports it, explain which requirement depends on a field, the direction of a documented limitation if established and what remains unknown. For example, a missing required observation date can prevent checking a time window. That fact alone cannot establish a changed cohort size. Quantify a difference only when an independent deterministic comparison was computed and approved for this audience, including related-release checks. Without that capability omit quantification. Do not infer excluded membership, identify people, guess a counterfactual, imply causality or turn suppression into zero.

Require explicit confirmation before submitting any proposed typed research definition to the ordinary engine. Free-form questions require a separate input-safety review. Reject private or instruction-like input before provider access. Neither a question nor a model response is an execution instruction. Disable F1 independently while preserving A2 Quality and the ordinary Research workflow.

## Acceptance and handoff

The following are planned tests, additional to the original 75 and the existing future scenarios. Use only synthetic test evidence. A passing demonstration is not a substitute for the full suite.

| ID | Exercise | Required observation |
|---|---|---|
| Q01 · Core | Missing role before submission, cancelled transfer, missing scanner and failed inspection | Plain, distinct next steps. No invented run, blanket safety claim or provider call. |
| Q02 · Core | Missing header, unknown field, absent ledger, zero and withheld evidence, clean version | Show only recorded facts. No false cause, unsupported count or implied approval. |
| Q03 · Core | One duplicate with several findings, rejected and held rows, drift hold, broken totals | Reconcile primary outcomes once. Separate secondary findings. Stop detailed reporting on inconsistent evidence. |
| Q04 · A2 | Same import under each active role, future roles without grants, conflicting roles, forged mode, second tenant | Exactly one authorized mode or none. Direct reads, questions and downloads enforce the same scope. |
| Q05 · A2 | Revoke, rejoin, switch role, delete, change attempt or tighten policy while queued, generating, cached or downloading | Stale work cannot publish or deliver. No previous view remains on screen. |
| Q06 · A2 | Put identifiers and instruction-like text in filenames, headers, values, provider metadata and responses | Capture the serialized test request at a controlled sink. No uploaded text, counts, secrets or identifiers leave. No actions or unsafe output. |
| Q07 · A2 | Withheld and complementary groups across modes, languages, follow-ups, errors and exports | No reconstruction through hints, arithmetic, links or cached text. All mandatory permitted caveats remain. |
| Q08 · A2 | Discover two providers, paginate, rotate credentials, add and retire models, fail a refresh, expire a catalog | New versions require qualification. No hardcoded model or request-time discovery dependency. No stale or unauthorized route. |
| Q09 · A2 | Replay the scoring example, ties, regional restrictions, missing price, weak locale, low budget | Reproduce ranking and explain each exclusion. No policy override on failover. |
| Q10 · A2 | Interrupt a response midstream, simulate a late success, rate limit, worker restart and provider-wide failure | One validated report, no spliced text, bounded attempts and spend. Show recovery and circuit reopening. |
| Q11 · A2 | Safety refusal, unsafe or malformed output, invalid key, total outage and global disable | Correct stop or retry category. No safety bypass. Standard explanation available only if authorized. |
| Q12 · A2 | Repeat clicks, stale idempotency key, cancellation, report expiry, changed template and export permission | No duplicate concurrent job, cross-user reuse, stale ticket or new spend after cancellation. |
| Q13 · A2 | Compare Simple, Researcher and Technical with the standard report in each enabled locale | Reviewers trace every claim to evidence. Readers identify the problem, next step and verification. Test keyboard, screen reader, narrow screen, both themes and accessible download. |
| Q14 · A2 | Load and outage runs with concurrent imports and research, inspect audit, deletion and billing | Prove queue isolation, bounded spending, redaction, cleanup and rollback. Compare existing Core performance gates before and after. |
| Q15 · A2/A3 | Request a cohort effect or impact through every Quality channel and A3 comparison view | No AI impact capability, provider task, narrative or inference. A3 deterministic analysis remains available. |
| Q16 · F1 only | Mismatched snapshot, missing comparison, suppressed answer, permitted limitation, withdrawn result and F1 disabled | Enforce independent release and lineage. Explain only supported limitations. No invented effect, unauthorized computation or loss of A2/Core. |

**Evidence for acceptance.** Save a sanitized run manifest, versioned test inputs and expected facts, role screenshots, evaluation rubric, provider discovery and failover trace, redacted outbound-contract check, cost and latency measurements, unresolved cases and rollback result. Set the minimum reader-success and performance thresholds before the pilot. Require zero unauthorized disclosures, invented factual statements, unsupported impact claims and permission escapes in the acceptance set. Requalify after changes to models, provider terms, templates, translations, policy or evidence schema. Document what was tested with doubles and what was exercised against approved live providers.

**Walkthrough for another agent.** Trace a missing parent from the ledger through the approved reason group, audience decision and role-specific presentation. Interrupt the first provider and verify the replacement receives no raw data. Compare the winning report with the local explanation. Revoke access and show the old report cannot be read. Finally disable all providers and re-run the ordinary import and research tests. Report any missing gate explicitly.
