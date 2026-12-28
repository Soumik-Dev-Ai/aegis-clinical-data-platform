# Priority 0 · Supporting engineering notes

The accepted direction is organized under [five delivery parts](../doc/21-roadmap.md). P0.1–P0.2 map to Part 1, P0.3 to Part 2 and P0.4–P0.5 to the Priority 0 gate in Part 3. Use the [current work orders](plan.md), [clinical contract](../doc/30-clinical-questions.md) and [live status](todo.md) over earlier proposal language. These examples grant no execution permission.

## The contract

One documented command on a compatible, authorized synthetic export must inspect it, reconcile every row, publish eligible evidence, execute a selected question, independently verify results, enforce disclosure rules and produce a readable status and permitted aggregate. The same prepared store must support new questions without rewriting the importer. A question's concepts and thresholds are inputs. The organizer question is a versioned example definition outside the engine.

Separate four abilities when describing coverage. Reading a row, identifying its recorded code, mapping its clinical meaning and using it in a temporal comparison require different evidence. A valid code can support exact recorded-code counts when the full identity and relevant source coverage are known. Ingredient or equivalence queries need the extra mapping. When uncertainty could affect the requested answer, explain what is missing and withhold that answer. Do not invent a clinical interpretation or substitute zero.

**Target scope.** Four compatible CSV roles with different patient identifiers, file order, row counts, products, conditions and tests. The safe default is an explicit system column or a documented export profile that establishes the missing system. Unknown layouts, conflicting systems, unsupported semantics and a medication file without the necessary patient evidence get actionable diagnostics. Add new source profiles through reviewed adapters. A CSV extension alone never establishes meaning.

## Proposed execution experience

After documented prerequisites, offer a single root launcher. The following examples are proposed syntax, not commands available today.

~~~text
aegis run --data-dir "clinical data" --question examples/organizer.json
aegis run --data-dir "other folder" --question my-question.json
aegis run --data-dir "clinical data" --serve
~~~

The first command must complete without a previous import, hidden local approval file, hand-edited candidate or manual UI step. A documented default can load the organizer example when the question is omitted. The optional serve mode starts or connects to the same local API and UI under the normal access rules. No hosted superuser credentials. Do not enable anonymous access to an existing workspace.

1. Verify runtime, private writable storage and capacity, disposable or authorized target database, migrations, scanner image and definitions, approved local vocabulary and profile. Package or document reproducible provisioning of legitimately distributable terminology. Avoid online code lookup during judging. Record release, provenance, approval and license for each terminology source. A digest verifies integrity only.
2. Resolve the selected directory unambiguously, enforce quotas, quarantine, inspect the exact bytes, validate logical CSV records and headers, then normalize with the documented profile. Never open an untrusted archive outside its protected inspection workflow.
3. Create a sealed snapshot with a complete private disposition ledger, mapping coverage, evidence limitations, source identity, rules, vocabulary versions and processing metrics. Recheck authority and dependencies at publication. Preserve the last good snapshot after failure.
4. Validate the question against that exact snapshot. Show the plain-language interpretation before interactive execution. Run the same evaluator and disclosure service for the launcher, API, saved questions, reports and browser. Never embed a source path, patient ID, expected answer, fixed inventory size or one-off drug exception in production logic.
5. Return a stable machine-readable outcome and concise human explanation. Distinguish invalid, unsupported, access denied, evidence unavailable, pending, verification failure, withheld and approved. Include provenance and warnings only where permitted. A real zero and all other results below ten are withheld identically. Keep exact private verification results outside logs and public artifacts.
6. On a second question, reuse only a still-authorized and current immutable snapshot with matching source, profile, rules, terminology, engine dependencies and valid inspection evidence. Recheck grant and disclosure state on every read. Changing definitions must not trigger a full CSV reload. Changing source or mappings creates a new version and invalidates affected reuse.

## P0.1 · Separate evidence quality from clinical meaning

**Primary files** — backend/aegis/contracts.py, csv_profile.py, normalize.py, quality.py, publish.py, backend/intake/worker.py.

Inventory all rows before exclusion or deduplication. Preserve one primary outcome per logical ordinal and independent secondary findings. Reconcile accepted + rejected + duplicate + held to the inspected logical count per file. Capture duplicate links and reasons even when the original is invalid. Keep dates as written for ordering and derive age before privacy transformations. Do not equate a blank STOP, an invalid STOP and a known ongoing treatment.

| Evidence | Proposed treatment under a reviewed, versioned rule | Verification |
|---|---|---|
| Valid START and contradictory optional STOP | Preserve the valid prescription start where independently trustworthy. Mark the end invalid, retain the original restricted finding and exclude it from trusted interval facts. | An ever-prescribed or first-start query can use that start. Duration or overlap must remain unavailable when the end could change the answer. |
| Missing or impossible START | Retain uncertainty about the earliest possible exposure. | A later adult refill cannot stand in for an unknown first start. |
| Invalid unit or result | Preserve a legitimate event's existence separately from numeric comparability where supported. | Affected numeric questions cannot treat a missing value as a negative result. |
| Missing parent, identity conflict or contradictory system | Quarantine affected evidence and dependent facts. | No orphan, guessed identity or inferred coding system. |
| Security failure, broken source integrity or unreconciled file | Block affected import and preserve prior published data. | No queryable partial candidate or fabricated totals. |
| Event after a recorded death | Flag chronology explicitly. Distinguish actual event dates from planned end dates. | Establish reviewed event-specific handling. No silent dropping or changing dates. |

The observed 70 reversed intervals motivate a general rule. Do not filter those specific rows by number, product or identity. Confirm the rule on unrelated medications and on an otherwise eligible target medication. Reapprove the policy before removing an existing global hold. If the validity of START itself is uncertain, keep the dependent question blocked.

## P0.2 · Resolve the entire vocabulary

**Primary files** — backend/aegis/terminology.py, normalize.py, publish.py, research.py, backend/intake/models.py and governed release metadata.

Build a versioned concept catalog and inventory all distinct source bindings. Key by system, code and terminology version. Preserve source profile, normalized label conflict state, mapping evidence, review, aliases and retirement history. Resolve the small set of distinct bindings once, then join locally to events. No patient data or free text goes to an external service. Keep frequency, raw labels and rare-code presence out of unrestricted search results.

| Domain | Required distinction | Acceptance evidence |
|---|---|---|
| Medications | Exact product, generic clinical drug and ingredient are separate choices. Preserve strength, formulation, route when supported, and all active ingredients. Use a many-to-many product-to-ingredient mapping. | Exercise every discovered product. Test ingredients shared by multiple products, brand aliases, combinations, obsolete codes and contradictory descriptions. One prescription remains one event. |
| Conditions | Match the specified coding system and exact diagnosis code. A broader category or descendants requires an explicit reviewed concept set and terminology edition. | Enumerate all distinct diagnoses. Similar display names cannot silently expand membership. Distinguish historical diagnosis from a condition active on a date. |
| Observations | Resolve concept, measurement type, unit or value set, and applicable specimen or method. Separate numeric, categorical, ordinal, boolean and unsupported text. | Inventory every code/type/unit combination. Exercise numeric predicates, exact categorical values, valid unitless findings and conflicting units. Never expose raw narrative values. |

**Medication coverage.** Replace target-specific positive/negative flags with verified concept relationships. A drug unrelated to metformin still needs its own generic identity. An empty ingredient list is not proof that a product contains no relevant ingredient. Record unresolved code, ambiguous mapping, missing field, conflicting label and verified binding separately. A trusted exact-code query may still be valid when generic classification is unavailable. An ingredient query must account for every potentially relevant unresolved product. Never limit lookup to products in the example.

**Laboratory coverage.** Define a canonical unit per compatible measurement, not a global unit per display name. Keep exact decimal arithmetic and avoid rounding before comparison. Allow reviewed conversion formulas with explicit analyte, context, direction and units. Do not infer a formula from matching labels or similar units. Preserve qualitative answers in a controlled vocabulary. A valid nonnumeric result is not an invalid decimal. Flag censored values such as less-than limits and use only proven comparisons. Keep unsupported types in restricted evidence with reasons and coverage metrics.

**Unknown input strategy.** Resolve against the full approved local release, including codes absent from the host folder. A new known code should work automatically. An unknown concept becomes a review request, with source context and suggested mappings only in restricted review. Approve an exact mapping version before use. No fuzzy matching or model-based automatic clinical decision. Rebuild affected evidence under the new release. Display both row coverage and distinct binding coverage, plus unknown and conflict counts by authorized scope.

**Reference sources for mapping work.** [Synthea CSV dictionary](https://github.com/synthetichealth/synthea/wiki/CSV-File-Data-Dictionary) for the export contract, [NLM RxNorm overview](https://www.nlm.nih.gov/research/umls/rxnorm/overview.html) and [RxNorm concept relationships](https://lhncbc.nlm.nih.gov/RxNav/APIs/api-RxNorm.getRelatedByType.html) for drug identity, [SNOMED CT logical model](https://docs.snomed.org/snomed-ct-practical-guides/snomed-ct-starter-guide/5.-snomed-ct-logical-model) for clinical concepts, [NLM LOINC overview](https://www.nlm.nih.gov/research/umls/loinc_main.html) for observation identifiers and [UCUM](https://ucum.org/ucum) for units. Verify actual releases and distribution rights independently. These references do not certify any specific mapping.

## P0.3 · Make research independent of the demonstration

**Primary files** — backend/aegis/research.py, cli.py, disclosure.py, backend/intake/study.py, frontend/src/service/live.ts, service/types.ts and pages/Research.tsx.

Use one versioned, typed query definition across clients. Reuse the existing validator and safe operators. Parse, resolve concepts, check evidence and complexity, compile approved operations, verify privately, then release. No raw SQL or unbounded queries. Preserve existing saved definitions and reject unsupported revisions explicitly. Reopening a complex question in a simpler editor must never silently drop criteria.

| Question family | Example of what a user must be able to specify | Expected interpretation |
|---|---|---|
| Single domain | One diagnosis, one drug or one lab criterion | Other domains are optional. Count distinct people. |
| Product versus ingredient | Product X, any product containing ingredient Y, or Y in a combination | Resolve the selected concept kind explicitly. Count people once, regardless of repeats. |
| Numeric or categorical lab | A threshold in a supported unit, or a reviewed answer category | Code, result, unit and timing apply to one observation. |
| Multiple criteria | Diagnosis A or B, medication X and test Y | Explicit grouping and parentheses. Match events within one person. Prevent join multiplication. |
| Timing | Age at first exposure, lab 1–90 written days after, or prior lab | Define the anchor, event selection, timezone convention and boundary inclusivity. Select first before filtering age. |
| Ambiguous request | “After treatment” or “on drug X” | Clarify first start versus any exposure, ordered versus active, and whether same-day events count. Never guess silently. |

Prioritize independent domain counts, product/ingredient lookup, numeric and categorical filters, small explicit AND/OR groups and anchored time windows. Cap predicate count, depth, elapsed time and result shape. Defer arbitrary negation, causal claims, dosage adherence, unrestricted cohort statistics and unsupported temporal sequences. “No recorded event” never implies a clinical absence. A requested fact without data support must return an explanation.

Use indexed person-level existence checks for each predicate and group qualifying event sets by person. Keep first-event ordering and repeated-event semantics explicit. Verify results using an independently written implementation and test expectations derived separately from the source. Do not share the production mapping resolver or its filtered input as the only reference. Compare member identities privately in both directions. Evaluate disclosure for each supported output, including combined releases, and document residual limitations.

## P0.4 · One-command integration and reproducibility

**Primary files** — root README, backend/aegis/cli.py, intake_client.py, backend/README.md, backend/verify_c1.py, frontend adapter and packaging manifest.

Keep local and hosted identities separate. Share authorization, required evidence, query semantics and release decisions. Ship a clean-install checklist and a preflight command with actionable failures. Publish an example question file and a second unrelated example, with no source identifiers or expected counts. The operator's reviewed package must be verifiable on a clean machine. Reject absent credentials and unavailable scan or privacy services safely. No trust booleans in uploaded manifests. Preserve existing ordinary-profile functionality.

Before packaging, build the current frontend, include current migrations and applicable source documentation, then extract a new source-only archive into a clean directory. Exclude original and derived data, secrets, credentials, private ledgers, database files, evaluation output and stale archives. The older integrated ZIP is unsuitable. Test the exact extracted artifact, not just the working tree.

## P0.5 · Verification and stop conditions

All checks below are **planned and unexecuted for the revised system**. Run focused tests after each module, update the owning chapters and record results in the existing [checklist](todo.md) and [register](acceptance.md). Capture build, artifact and terminology versions, sanitized input reference, environment, commands, expected and observed outcomes, timing, peak resources, failures, rollback, rationale and an interview explanation. Do not reset prior evidence.

| Check | Pass condition |
|---|---|
| Original folder from clean install | One command completes a real scan, reconciles all rows, publishes eligible evidence and returns a verified permitted result without editing the host export. Compare against the independent reference of 66 for this exact source. Investigate discrepancies rather than adjusting answers. |
| Exhaustive concept sweep | Generate cases from the private inventory. Check all 161 observed medication codes, 155 observation codes and every discovered diagnosis, plus their distinct bindings. Every item has a proven meaning or an explicit documented limitation. Compare exact product and ingredient sets independently. No silent skips. |
| Coverage integrity | Require every original product to support valid exact-code requests and every verified ingredient to be queryable. If coverage is partial, report the actual fraction. Do not claim universal support. No valid lab may be discarded simply because it is outside the example. |
| Alternative compatible inputs | Use authorized derivatives with different IDs, order, paths, duplicates, missing columns, unidentified concepts and reviewed combinations. Exclude known concepts from the first import and exercise them in another folder. Demonstrate independence from the first folder's inventory. |
| Independent correctness | Compare per-person sets, anchors, dates, ages, units and qualifying observations privately. Use a batched independent reference for all concepts, then live API and browser checks. Include exact cutoffs, leap days, temporal ties, repeated events and deliberately equal totals with different members. |
| Quality and safety | Reproduce wrong unit, impossible date, unlinked patient, duplicate, bad STOP, missing START, unknown mapping, contradictory label, failed scanner and stale mapping. Confirm precise dispositions, explanations, protected output and safe prior snapshot. |
| Disclosure | Exercise 0–9, exactly 10, tighter floors, protected reports, sequential and concurrent related releases, replay and revoked access. Use private comparisons before suppression. Never use public counts to deduce a withheld answer. |
| Client parity | Compare selected question, snapshot, vocabulary, permissions and outcome across CLI, API, live browser and downloads. Test both approved and suppressed results. Repeat after changing a single input, mapping or criterion. |
| Performance | Repeat cold intake and warm questions. Record p50 and p95 with sample sizes, queue, inspection, CPU, memory, disk, DB and verification separately. Test a concurrent import and a small query. Use the existing performance targets and justify exceptions. Never skip safety checks to improve timings. |
| Handoff | Reproduce from the newly extracted archive on another clean setup. Document setup, scope, review dependencies, test evidence, limitations and fallback. Verify no dataset or credentials are present. |

**Stop before Priority 1.** A blocked original import, unverified mappings that can change the mandatory answer, unexplained row loss, incorrect or unverified answer, disclosure failure, manual data fix, unavailable mandatory query family or failure of the extracted package keeps Priority 0 open. Do not equate a passing refusal test with successful full-data qualification.

## Advanced work after Priority 0

1. **Priority 1** — Demonstrate new questions and bad inputs, deliver the one-page design and AI log, rehearse the live change, finish judge-facing materials.
2. **A1** — Add consistent per-person date shifting, preserve original event ages, compare pre/post eligibility and independently verify the same patient sets. Keep the ordinary pipeline available.
3. **A2** — Add assisted mappings with explicit review, governed collaboration and optional role-specific AI explanations. The model cannot approve mappings, calculate results or change access.
4. **A3** — Add richer temporal patterns, repeated-event criteria, governed comparisons and performance improvements with separate release and accuracy tests.
5. **Future F1** — Natural-language question proposals and research-impact explanations remain separately authorized. Require explicit confirmation of a typed question and use only approved evidence.
