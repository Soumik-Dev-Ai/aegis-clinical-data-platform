# ADR-014 · Research across unfamiliar synthetic exports

[Decision index](README.md) · [Roadmap](../21-roadmap.md) · [Contracts](../30-clinical-questions.md) · [Tests](../../tasks/acceptance.md)

**Status — Design accepted, 28 December 2026.** The owner approved D01–D15. Implementation, calibration and qualification remain open. Extends ADR-003, 006, 009, 010, 012 and 013. For the upgrade, these rules override example-specific restrictions in older chapters. Preserve stronger identity, security, review, disclosure and retention requirements. The five delivery parts replace the older execution sequences.

## Evidence behind the decision

- **E1 · Original input.** The [independent review](../../tasks/independent-judge-review.md) observed 1,891,032 records. Of 1,480,409 observations, 1,447,927 received OBS-UNSUPPORTED. A hold on 70 reversed medication intervals prevented publication. The local default command lacked terminology approval. These measurements show the old coverage problem. They cannot predict the number of valid records after revised rules.
- **E2 · Scope of prior tests.** The [earlier success](../29-core-e2e-report.md) used a derived candidate. An independent source calculation found 66 for the organizer example. Neither establishes that the unchanged export passes through the application. Equal counts can hide different people. The independent review also found a difference between live pairwise release behavior and the optional multi-cell check.
- **E3 · Interface inspection.** The selected CSV headers carry CODE and DESCRIPTION without a system column. Medication reason fields have a different role from product fields. The reviewed UI adapter constrained domain and time choices. This is inspection evidence, without a new runtime test.
- **R1 · User and organizer requirements.** Users may know a word without knowing its code. Judges may change patients, concepts and questions. Minimize reliance on medical expertise while explaining exactly what the evidence supports.
- **R2 · Product boundaries.** English guidance must work offline. Optional provider-assisted quality explanations are Advanced. Chat and AI explanation of research impact stay in Future. These are product decisions, without a measured model benefit yet.

## Decision register

Each row identifies a reason, a rejected shortcut or cost, and the test that could disprove the design. Test IDs refer to the upgrade register.

| ID | Decision and rationale | Cost or failure avoided | Proof |
|---|---|---|---|
| D01 | Discover file roles, relationships and distinct bindings before filtering. E1 shows how exclusion can hide coverage. | Extra inventory work prevents silent loss behind example-only filters. | T01–T03 |
| D02 | Resolve distinct bindings locally against approved versioned terminology. E1 and E3 require reproducible meaning. | Provisioning and licensing work replace per-row network calls and guessed identifiers. | T04–T06 |
| D03 | Keep restricted source evidence and normalized facts linked for the permitted retention period. E1 shows a bad end can coexist with a useful start. | Additional lineage and deletion controls make rechecks possible without changing originals. | T02–T05 |
| D04 | Scope exact local codes to a documented namespace. Support governed dictionary import and reviewer decisions. R1 includes unfamiliar exports. | Review delays are preferable to merging unrelated local codes. | T04, T19 |
| D05 | Suggest approximate matches only. Require independent evidence for clinical equivalence. E3 cannot establish a coding system from spelling. | Some questions remain unresolved until reviewed. | T04, T07, T19 |
| D06 | Index code, prefix, alias, abbreviation and spelling suggestions locally. R1 requires accessible discovery. | Maintain indexes and measure ranking before adding another service. | T07, T15 |
| D07 | Resolve a term to its clinical role and source field. E3 distinguishes a prescription reason from a diagnosis. | Users may need to choose among several meanings. | T07–T08 |
| D08 | Accept typed composable criteria, separate the organizer example and validate supported shapes. R1 requires unfamiliar questions. | A bounded grammar limits cost and excludes arbitrary SQL. | T08–T10 |
| D09 | Check whether uncertainty could change each answer. E1 exposed both blanket holds and lost evidence. | Track dependencies and refuse uncertain answers even if the remaining rows produce a count. | T03, T09–T11 |
| D10 | Render every outcome through reviewed English templates. R2 makes availability independent of providers. | Maintain wording and accessibility tests for each reason. | T11, T14 |
| D11 | Explain methods, permitted limitations and possible alternatives. R1 requires defensible answers. | Alternatives require a new confirmed question. No silent substitution. | T11, T14 |
| D12 | Offer a single server-selected quality explanation mode with eligible provider fallback. R2 limits its task. | Additional policy, cost and validation gates. Keep local guidance available. | T21–T23 |
| D13 | Reserve conversation and research-impact AI for F1. R2 avoids adding interpretation risk to current work. | Current users use a structured builder. Test absence through Advanced. | T11, T23, T26 |
| D14 | Share one contract, evaluator and release decision across all clients. E2 and E3 show divergent paths. | Version old definitions explicitly. Keep the independent verifier separately implemented. | T10, T12–T14 |
| D15 | Exercise every discovered binding, compare membership and repeat on a changed export. E1 and E2 show why one successful demonstration is weak evidence. | Longer qualification and private evidence management. | T05–T06, T10, T13, T16, T26 |

## Consequences and revision policy

Use the existing Django, React, PostgreSQL and local SQLite boundaries first. The available evidence does not justify a new search cluster, a vector database or an LLM in the execution path. A changed interface, storage choice, clinical rule, threshold or provider policy requires a dated rationale and a before/after test. If the reason is a requirement, assumption or preventive design, identify it as such. If a test exposed a defect, cite the failed run, minimal reproduction, correction and retest. Do not invent a historical failure. Supersede individual decisions explicitly and identify dependent tests to reopen.
