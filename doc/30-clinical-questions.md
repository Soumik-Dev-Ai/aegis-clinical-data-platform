# Clinical questions across datasets · Upgrade contract

[Five parts](21-roadmap.md) · [Decision rationale](decisions/014-clinical-questions.md) · [Implementation orders](../tasks/plan.md) · [Acceptance](../tasks/acceptance.md)

**Target behavior, no execution claim.** Apply this chapter to the existing [integration guide](25-feature-integration.md). It replaces a single-question vocabulary, fixed three-domain UI and blanket rejection of unfamiliar observations. Keep the ordinary and shifted profiles distinct. Only user-selected, authorized synthetic MITRE Coherent input and permitted derivatives are in scope for this qualification. A compatible folder may have completely different patients and concepts. Unverified layouts need a reviewed profile. Never ingest real patient records.

## From a folder to a trusted snapshot

1. Resolve exactly one source, check actor and workspace, enforce quotas, quarantine, scan and verify the actual bytes. Fail closed on ambiguous selection, expired inspection, corrupt assembly or changed bytes. No file content becomes instructions. Preserve [intake](07-ingestion.md), [sandbox](09-security.md) and [privacy](10-privacy.md) protections. A previous active snapshot stays available under its existing grants.
2. Select a versioned source profile from required header sets and declared provenance. Accept permitted BOM and column order variation. Bind patients by Id and events by PATIENT through a private scoped identity map. Never merge by name or address. Require an explicit supported system or a documented profile guarantee for each field. An unexpected explicit system overrides no guarantee silently. Block affected interpretation. Missing files produce a list of required roles. A medication file alone cannot establish a linked population.
3. Stream logical CSV records in bounded batches. Before filtering, inventory distinct roles, systems, versions, codes, label variants, types, units, methods where available and missingness. Record private input identity, logical ordinal, primary disposition, linked duplicate ordinal, secondary findings and evidence usability. Exact and conflicting duplicates need separate rules. Reconcile each file against the inspected record count, including malformed and held rows. Never count a secondary finding twice.
4. Resolve distinct bindings once, join outcomes back to events, store indexed normalized facts and restricted evidence separately. Capture chronology on written calendar dates before transformations. Keep original bytes and identifiers only within authorized retention. Use scoped pseudonyms outside the restricted linkage area. No direct identifiers, raw values, hashes or small-cell counts in logs, prompts, search previews or public reports.
5. Seal immutable versions of source manifest, profile, ledger, mapping package, evidence rules, facts and dependencies. Verify permissions, reconciliation and candidate identity immediately before atomic activation. Global failure includes unsafe input, broken identity integrity, unreconciled rows, stale dependencies and unresolved mandatory holds. A rule allowing trustworthy partial evidence must be reviewed, versioned and tested before it can narrow an existing hold. No direct ledger edits.
6. An ordinary snapshot can expose only supported unaffected work. Mandatory organizer success requires a verified answer on the unchanged source. The shifted profile additionally requires its own pre-activation comparisons. Changes create a new candidate. Withdrawal, revocation or corrected mappings invalidate dependent approvals, cached results and downloads. Preserve audit and disclosure continuity.

### Logical records and ownership

| Record | Required fields and invariant |
|---|---|
| Source profile | Role, header fingerprint, field meanings, allowed systems and aliases, date convention, value types and version. Strict Core uses approved layouts. Assisted changes require independent review. |
| Source binding | Source namespace, role, system, code as text, release, relevant label/type/unit variants, status and evidence reference. Preserve punctuation and leading zeros. Private raw references are retention-bound. |
| Standard concept | Versioned system and code, preferred name, approved aliases, domain, active or retired state and references. Product, ingredient, indication and measurement are different concepts. |
| Relationship | Source, target, relationship type, scope, release, evidence, reviewer and validity. Product-to-ingredient is many-to-many. Never infer verified absence from an empty list. |
| Event and finding | Scoped person and event identity, normalized facts, date and value validity, reason, affected operations and uncertainty. Preserve a single event for combination products. |
| Question revision | Workspace, snapshot, language version, typed criteria, anchors, canonical representation, explanation version, owner and parent. Every change creates a revision. |
| Execution and release | Revision, dependency versions, actor scope, status, verification reference, release decision and permitted report fields. Internal members and proposed counts stay in restricted verification storage. |

### What a word means in a table

| Source | Search role | Permitted interpretation |
|---|---|---|
| conditions.CODE and DESCRIPTION | Recorded diagnosis | Exact verified concept by default. Any recorded date differs from active on a date. Reviewed groups require explicit selection. |
| medications.CODE and DESCRIPTION | Prescription product | Exact product, reviewed generic drug or ingredient. Preserve strength, formulation, route where supported, and combination membership. A prescription does not establish consumption. |
| medications.REASONCODE and REASONDESCRIPTION | Recorded indication | A separate reason filter only where supported. Never substitute for a diagnosis. |
| observations.CODE and DESCRIPTION | Measurement or finding | Match the concept, type, compatible unit and applicable specimen or method. VALUE, UNITS and TYPE belong to the same event. |
| patients.BIRTHDATE and event dates | Age and ordering | Compute completed age privately at the selected event. Suppress birth dates from research output. Flag post-death events separately from scheduled stops. |

Use [terminology rules](20-terminology.md) for the organizer example. Resolve all products and conditions using reviewed, legitimately available offline releases. Record version, license, provenance, integrity check, independent approval and retirement behavior. A digest proves file identity only. Provision a reproducible permitted package or documented prerequisite. Never assume permission to redistribute a vocabulary. References for maintainers include the [Synthea dictionary](https://github.com/synthetichealth/synthea/wiki/CSV-File-Data-Dictionary), [RxNorm](https://www.nlm.nih.gov/research/umls/rxnorm/overview.html), [LOINC](https://www.nlm.nih.gov/research/umls/loinc_main.html) and [UCUM](https://ucum.org/ucum). Never submit source text to online lookup.

### Mapping states

| State | What may proceed |
|---|---|
| Verified | Approved concept operations within the matched release and evidence scope. |
| Source verified | Exact scoped recorded-code requests with proven identity and sufficient evidence. No implied generic or ingredient relationship. |
| Candidate | Authorized reviewers may see suggested matches and reasons. No standardized query via that candidate. |
| Ambiguous | Present allowed meanings or require review. User selection disambiguates intended meaning, never approves source mapping. |
| Conflict | Record disagreement, block dependent interpretation and show authorized review guidance. |
| Unresolved | Preserve the finding. Request source documentation or a reviewed mapping. |
| Unsupported | Explain missing capability without claiming the concept or event is absent. |

In Advanced, accept a reviewed local dictionary through the same quarantine controls. Require namespace, source release, role, code, target system/code, relationship and supporting reference. Reject duplicate contradictory keys, missing targets and stale approval. Stage a dry-run difference, independent reviewer decision, immutable release and revalidation of affected facts. Reverting selects the last eligible version and rechecks grants and release history. Never silently rewrite a prior study.

## Evidence sufficiency

Track whether each fact supports existence, identity, start, end, age, interval, numeric comparison or category. Apply findings to the requested predicates, person linkage and time bounds. Test whether plausible resolutions of uncertain evidence could change membership or the chosen first event. If invariance cannot be demonstrated, refuse the affected answer. Conservative refusal is safer than silently dropping possible matches. Do not report a count over known records as if it covered the original question.

| Finding | Usable evidence | Required restriction |
|---|---|---|
| End earlier than start | A separately trusted start under an approved rule | End invalid. Duration and overlap unavailable when affected. If start is suspect, also block first-start work. |
| Blank end | Valid recorded start if established | Unknown end does not prove continuing treatment. |
| Missing possible earliest start | Independently verified unrelated facts | Never substitute a later adult refill. |
| Unknown ingredient relationship | Proven exact local identity where sufficient | Block ingredient answers that could change, including combinations. |
| Incompatible unit, non-finite value, missing measurement | Verified event existence where supported | Restrict numeric filters. Convert only via reviewed concept-specific rules with precision, rounding and source retained. |
| Categorical, boolean, ordinal or narrative observation | Approved category, boolean or ordered value set where supported | No lexical numeric comparisons or free-text disclosure. Preserve unsupported evidence for reconciliation. |
| Orphan, changed patient identity or conflicting code | Restricted audit finding | No guessed patient link or concept. Escalate identity integrity failures. |

## Search, query and results

**Discovery.** Reuse Datasets, Quality, Research, Runs and Reports. Preserve Home, theme, responsive layout and keyboard controls. Show a dataset explorer with permitted concept categories, definitions, method references, supported operations and review routes. General terminology suggestions must not reveal which rare concepts occur locally. Apply release policy to dataset-specific presence, frequencies, suggestions, disabled controls, error text and exported metadata. Restrict raw source labels to authorized review. Do not use row counts to rank public suggestions.

**Search.** Resolve exact system/code first, then exact preferred names and aliases, prefixes, token matches and spelling suggestions. Rank within role and break ties by stable identifier. Case-fold names only. Preserve numbers, strength and meaningful punctuation. An abbreviation with multiple meanings prompts selection. Show a concept card with match reason, role, verified definition source, version, matching options, unit and limitations. Unsupported operations explain why. Use indexed local lookup, bounded pages, 150–250 ms debounce, cancellation and context checks on late responses. Scope caches by access, snapshot, catalog and policy. Clear on scope changes.

**Definition.** Use one versioned typed question in CLI, API, saved studies, browser and eventually F1. Keep existing supported definitions readable using an explicit version adapter. Reject lossy migrations. A question contains one snapshot, distinct-person output, at least one supported clinical predicate and a bounded AND/OR tree. Each leaf declares role, exact concept or reviewed set, match mode, event selector, optional value and relative date conditions. Age requires an event anchor. Validate permitted fields, valid ordered bounds, compatible dimensions, finite decimal strings, named anchors, depth, count, cost and time limits. Reject unknown properties, missing or cyclic anchors, unsupported negation, causal claims, arbitrary SQL and unbounded result shapes. Record concrete configured bounds and boundary tests before release.

**Semantics.** Resolve anchors before age and dependent comparisons. Use person-level existence sets, intersection for AND and union for OR. Require all constraints of a single measurement on the same event. Distinguish any from first. Use calendar-day differences, explicit inclusive or exclusive bounds, stable tie handling and one person per result. Branches cannot borrow an undefined anchor. Show an English preview of group structure, product versus ingredient, date inclusivity, age reference, units and count basis. Editing any selection invalidates old validation and execution display. A suggested alternative requires a new confirmation.

**Organizer regression.** Store the example separately. Require diagnosis SNOMED CT 44054006 at any date, first recorded prescription containing verified metformin including combinations, completed age at least 18 then, and LOINC 4548-4 strictly above 5.7 percent on a strictly later written calendar day. Use March 1 in non-leap years for a February 29 birthday as the documented project convention. Never assume a required diagnosis precedes the prescription. No example filter, count or dataset inventory belongs in engine defaults.

### Integration contract

Extend the existing workspace routes under /api/v1/workspaces/{workspace_id}. Freeze request/response examples and failure tests before UI wiring. These are planned extensions, not evidence that fields are live.

| Boundary | Input and allowed output | Failure and retry |
|---|---|---|
| Intake and terminology | Existing run, package and approval operations bind the reviewed manifest and findings. | Idempotent completion, no activation after cancellation, version conflict requires refresh. |
| snapshots/{id}/concepts | Role, search text, cursor and match options return authorized opaque selections and capabilities. | No raw rows or hidden existence hints. Cancel obsolete results and never retry under a different scope. |
| research/validate | Typed definition returns normalized preview, safe capability and reason, permitted alternatives. | Invalid definitions cannot execute. Recheck sufficiency against sealed evidence at execution. |
| research, versions and execute | Persist revision, pin dependencies, return one execution reference per authorized idempotent request. | Reauthorize, reject stale scope and prevent late workers committing. query/count follows the same service. |
| executions, reports and downloads | Return only current released fields, English explanation and permitted methodology. | Recheck withdrawal, related releases, history and grants on every retrieval, export and ticket redemption. |
| Quality AI in Advanced | Explicit scoped job against finalized permitted quality evidence. | Local guidance on outage, revoke access immediately, no automatic retry outside policy. |

### Outcome language and safeguards

Return a stable status, safe reason, allowed next action, explanation version and only authorized details. Derive plain English locally from reviewed templates. Use one renderer contract for UI, CLI and reports. A missing translation falls back to reviewed English. Unknown reasons produce a safe reference for support. A failure must never fabricate a saved run or a cause.

| Outcome | Example of safe wording or behavior |
|---|---|
| Released | Show the permitted distinct count, counting basis and method. |
| Released with limitations | State the precise confirmed scope and limitations that cannot change that answer. |
| Clarification or invalid definition | Ask which meaning or comparison was intended. Preserve valid choices. |
| Insufficient evidence | Explain the missing requirement, such as reliable treatment end dates. Offer a supported first-prescription question separately. |
| Unresolved terminology | Explain that an ingredient mapping needs review where disclosure permits. |
| Unsupported | Explain the unsupported operation, such as inferring actual consumption from a prescription. |
| Pending or cancelled | Give current stage and available action without provisional counts. |
| Verification failed | Block delivery, preserve previous snapshot, issue a safe diagnostic reference. |
| Withheld | Use the same protected response for zero through nine and all other protected results. No hints, count, division, complementary totals or alternatives that reveal membership. |
| Access denied or withdrawn | Clear cached content and return a generic denial without resource existence details. |

A released methodology includes question, authorized snapshot version, concepts and relationships, time anchors, units, inclusion rules, counting basis, permitted limitations, independent verification status, privacy treatment and reproducibility references. Restrict private evidence. Apply authority and disclosure before generating any public narrative. Keep [Quality AI](28-ai-quality.md) separate. F1 may eventually propose a typed question for confirmation and explain approved research evidence. No AI invocation in Core or A3 comparisons.
