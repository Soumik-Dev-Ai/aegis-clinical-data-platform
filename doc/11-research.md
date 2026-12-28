# Research engine and worked examples

> The [upgraded query contract](30-clinical-questions.md#search-query-and-results) governs dynamic single-domain, grouped, anchored and categorical questions. The fixed organizer question is a regression example. Independent ordinary verification precedes Part 4 shifted certification. See T08–T12 and T24.

[Documentation index](README.md) · [Query contract](12-interfaces.md) · [Disclosure control](10-privacy.md)

## What the engine computes

A cohort is a set of people satisfying a versioned definition. The index event is the clinical event used as the time reference. The index date is its written calendar date. An observation window selects a relative interval. Attrition describes how the eligible population changes as criteria are applied. These conventions draw on [OHDSI cohort definitions](https://ohdsi.github.io/TheBookOfOhdsi/Cohorts.html) and [CohortDiagnostics](https://ohdsi.github.io/CohortDiagnostics/articles/WhatIsCohortDiagnostics.html). Aegis does not claim complete OMOP compatibility.

## Precise competition definition

| Element | Required meaning |
|---|---|
| Population | Distinct accepted people within one authorized snapshot |
| Diagnosis | At least one condition with SNOMED CT `44054006`, labelled Diabetes, at any recorded date |
| Exposure | Earliest valid START of any approved metformin-containing prescription in the person's available history |
| Age | Completed calendar years at that earliest exposure, minimum 18 inclusive |
| Lab | Valid numeric HbA1c, LOINC `4548-4`, canonical % |
| Value | Strictly greater than decimal 5.7. Never round before comparing. |
| Timing | Observation calendar date strictly later than the index date. No upper bound. |
| Outcome | A person appears once if at least one observation satisfies all lab conditions together. |

## Evaluation in plain language

1. For a researcher, check authority and pin one published snapshot, question revision, [mapping version](20-terminology.md), rules and applicable policy. Only the certification service uses a sealed candidate as defined below.
2. Resolve the diagnosis and medication concept set. Code system and clinical meaning travel together. Verify mapping coverage before certifying the result.
3. Form the set with a qualifying diagnosis. Require no ordering relative to the prescription. A diagnosis after the prescription still qualifies.
4. For each person find the earliest metformin calendar day across **all** matching rows. Do not remove pediatric prescriptions first. Multiple starts on that earliest day define the same index day.
5. Use the trusted age at that event. Compare the birthday anniversary to the index date, accounting for whether it has occurred that year. The challenge profile uses March 1 for a February 29 birth in a non-leap year. The brief does not prescribe this edge case. Record the convention, test both surrounding days and report whether it affects the result.
6. Look for a single observation meeting the code, numeric validity, unit, date and threshold together. A high test before exposure plus a low test after exposure cannot be combined.
7. Count people with at least one match. Use existence tests or person-grain aggregates to avoid multiplying events. [PostgreSQL EXISTS](https://www.postgresql.org/docs/current/functions-subquery.html).
8. Compare the authorized private populations through the independent verifier and date-shift checks. Send the proposed response through the [release policy](10-privacy.md).

## Worked reasoning without patient data

These are boundary examples. They do not describe the input files or give a research answer.

| Scenario, assuming other conditions hold | Decision |
|---|---|
| First recorded metformin at age 17, refill at 19 | Exclude. The refill cannot replace the first exposure. |
| First exposure on the 18th birthday | Include if there is a qualifying later test. |
| Diagnosis recorded years after the prescription | Eligible under the any-date diagnosis rule. |
| HbA1c 7.1% at 19:00 after a prescription at 08:00 on the same written day | Exclude that test, even though the timestamp is later. |
| HbA1c 7.1% before the index and 5.6% afterwards | Exclude. No single event satisfies both conditions. |
| HbA1c 5.70% followed by 5.71% on distinct later days | Only the second qualifies. Count once. |
| Five qualifying labs, three diagnoses and two prescriptions | Count at most one person. |
| No follow-up | No qualifying evidence. Do not conclude that the value was normal. |
| Unknown first date due to an unresolved potentially earlier record | Flag incomplete evidence and withhold the affected certification. |

### A reusable question

Changing the age to 40, threshold to 7 and window to days 1 through 90 requires only a new definition revision. Day 0 and day 91 fail, days 1 and 90 pass the time test. A value of exactly 7 fails a strict greater-than condition. A person who first started at 39 cannot enter through a later refill.

## General research model

| Operation | Semantics |
|---|---|
| Diagnosis only | Any recorded matching code, distinct people |
| Medication only | At least one verified ingredient occurrence, including supported combination products |
| Lab only | A single valid measurement passing code, comparison and unit |
| Combined | Apply criteria to the same person and bind temporal rules to an explicit event |
| Age | Require a defined age reference with a valid original-calendar derived fact |
| No recorded event | Evidence absent in the available data, not proof of clinical absence |
| Occurrence counts | Explicitly distinguish records, distinct event days and distinct people |

Supported filters are typed and bounded. Refuse unknown fields, raw SQL, incompatible units, contradictory ranges, ambiguous time anchors and unsupported calendar filters. Optional logic such as OR, exclusions, repeat events and grouped statistics requires independent correctness and disclosure coverage. A saved definition must express inclusivity and occurrence selection unambiguously.

Readiness checks distinguish ready, ready with limitations, insufficient evidence, unsupported, restricted and invalid. An approved vocabulary with no matches differs from an unsupported test. Do not reveal rare patient membership through vocabulary suggestions or diagnostic wording.

## Independent verification

The primary evaluator uses PostgreSQL sets, per-person aggregates and existence conditions. The reference evaluator groups permitted records independently in Python, orders exposure days and directly tests event predicates. It must not consume the primary evaluator's first-date table, generated SQL, filtered membership or final count. A local immutable Parquet reader or isolated DuckDB instance may supply input.

Compare restricted sets both ways, first-event identity, eligibility and qualifying-test existence. Also compare original-calendar and shifted populations before deleting protected temporary inputs. Equal cardinality alone can conceal one missing person and one incorrect inclusion. Export only a verification status and methodology. On disagreement block the relevant release and issue a restricted diagnostic reference.

Both paths can share bad assumptions about source mappings. Use separately reasoned boundary cases and key transformation checks. “Verified” means the named checks passed for this version, never a universal guarantee. Require dual verification for the challenge and certified reports. An exploratory count without dual verification must not display that badge.

## Research history and extension boundaries

A project owns question revisions and research notes. A revision pins the coded concept set, operators, anchor, window and units. A run adds snapshot, engine, policy, execution time and verification evidence. Editing produces a draft. Replaying against a newer snapshot creates a separate execution. A report can go through draft, submitted, changes requested, approved and archived states. Sharing grants no underlying data rights.

- **Sensitivity** changes one research parameter with other inputs fixed. **Processing impact** changes a ruleset while holding the question fixed. **Dataset drift** changes the input version. Do not confuse these comparisons.
- **Cohort comparison** considers intersections, unions and differences inside the private boundary. Evaluate any proposed aggregate matrix together before release.
- **Longitudinal analysis** must define baseline and follow-up windows, measurement selection and ties. For example, nearest valid result on days −90 to −1 versus first on days 90–180. Missing baseline or follow-up means insufficient evidence. A lower value cannot establish causality.
- **AI assistance** is outside the core. It could propose a structured definition from approved terminology, ask about ambiguity and require confirmation. Results and permissions always come from deterministic services.

All extension operations remain unavailable until explicitly supported. The core template works without AI or a network model.

## Four independent decisions

**DEC-R16 and DEC-R20.** The same snapshot can support one question and lack the evidence needed for another. Store separate verdicts with reasons and dependency versions in the restricted record.

| Decision | Required evidence | Consequence of failure |
|---|---|---|
| Structurally publishable | Complete approved manifest, reconciled dispositions, no unresolved quarantine or review, valid links and protected schema, preserved date and eligibility invariants | Block activation. Keep prior snapshot. |
| Sufficient for this definition | Supported semantics, approved [terminology](20-terminology.md), available fields and no unresolved evidence that could change this answer | No affected result. Ordinary snapshots can serve unrelated supported questions. |
| Independently verified | Two independent evaluations agree on membership and critical event facts, including original and shifted equivalence | Disagreement blocks the affected result. A pending required check stays pending. Exploratory work without a required check carries no certification. |
| Releasable now | Authorized viewer, permitted purpose and channel, fresh [disclosure decision](10-privacy.md) for the full proposed response | Deny unauthorized access or withhold a privacy-restricted answer. A verification badge grants no release rights. |

**Private certification path.** After structural checks the processing service seals the candidate under a manifest digest. A dedicated service identity receives read-only access to this candidate and the minimum restricted source evidence for the pinned challenge. It executes both paths with separate intermediate results. No researcher access, public count, report, ordinary query cache entry or release-history event is permitted at this stage.

Bind the attestation to candidate, source digest, profile, schema, rules, terminology, key generations, challenge revision, engine and verifier builds and certification policy. Include status and private comparison references. On challenge activation recheck these bindings, reviewer approvals, cancellation, live authority and expected previous pointer in the publication transaction. A stale dependency or failed comparison blocks the switch. Retry only from compatible sealed inputs. The ordinary profile requires structural checks and applicable approvals. The challenge profile additionally requires sufficiency and verification. Never downgrade a failed challenge attempt automatically. An accurately computed small result may pass activation and still be withheld.

## Evidence decisions for a supported question

**DEC-R25.** Evaluate impact inside the private boundary before answering. Keep rejected-row effects by scope, concept and possible impact even when the disposition ledger balances. Do not expose person-specific availability through validation or terminology suggestions.

| Evidence state | Decision |
|---|---|
| Required file or mandatory header absent | Structural failure. No new snapshot. |
| Operation outside the approved catalog or unsupported unit in the request | Refuse the definition. A better dataset cannot fix the syntax or unsupported meaning. |
| Supported question but this snapshot lacks a required fact, trusted mapping or usable capability | Mark unavailable. No numeric answer. |
| Missing date, identity, unit or value could change any person's classification | Keep uncertainty. Require a corrected input, approved mapping or reviewed proof of irrelevance. No affected count or certification. |
| Complete, classifiable domain with no matching records or no qualifying later observation | The recorded-event predicate is false for that person. This says nothing about an unobserved condition. A verified aggregate of zero follows suppression. |
| Another domain has a known issue proven immaterial to the definition | Permit the unaffected analysis with an approved general limitation. Keep detailed evidence restricted. |

For example, an invalid early prescription can change age at the true first exposure, whereas an invalid unrelated measurement with a reliable different test code cannot change the challenge predicate. Treat a missing test code conservatively when it could be the requested test. If relevance itself is sensitive, expose only a coarser capability limitation for the domain and route specific reasons to restricted review. Apply [response precedence](12-interfaces.md) identically to the CLI, API and reports.

## Query shape to benchmark

Project only authorized keys, required codes, event facts and comparison fields. Reduce the diagnosis to a set of people. Select matching prescriptions and compute the minimum date per person across all ages before checking age. Keep tied index events consistent. Filter eligible tests and use an existence check requiring the same row to pass date and value. Avoid joining every diagnosis to every prescription and observation. Preserve snapshot and workspace keys in each step. Measure both skewed and ordinary distributions with the deployed row policies. The [proxy experiment](simulation/observations.md) motivates this strategy without establishing production speed.

## F1 only — AI research-impact explanation

A2 explains import rules. A3 supplies deterministic authorized analyses. Neither provides an AI narrative about effects on a research question. [F1](28-ai-quality.md) must independently authorize the selected execution, its exact snapshot and approved limitations. Explain a dependency in the methodology only when established. Without a separately released comparison never quantify an effect. Withhold unsupported conclusions and patient-level details. Exercise Q15 before F1 and Q16 at F1 alongside F1a–c.
