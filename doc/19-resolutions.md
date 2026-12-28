# Design review decisions

[Documentation index](README.md) · [105 decisions](17-register.md) · [Acceptance criteria](14-verification.md) · [Original simulation](simulation/README.md)

**Review outcome.** All 17 items marked Gap in the original decision review now have a specified behavior, a responsible role or service, and an acceptance case. The additional gap in the original TEST-R16 is clarified separately. This closes the written decisions. Operational qualification, dictionary approval and integrated testing still require evidence.

The [original coverage table](simulation/coverage.md) and [experiment record](simulation/observations.md) describe the earlier document set. They remain unchanged for comparison. Use the linked chapters below for current behavior and [G01–G17](14-verification.md) for the expected observations. Decision IDs and test IDs use different namespaces.

| Decision | Detailed contract | Decision and rationale | Test |
|---|---|---|---|
| DEC-U02 | [Organization verification](05-identity.md) | Platform reviewers check each expanded privilege and record a separate appeal so creating an account cannot confer institutional authority. | G01 |
| DEC-U05 | [Revocation](05-identity.md) | The delivery broker checks a live grant during transfer because a previously issued link can outlive the grant. | G02 |
| DEC-D03 | [Input compatibility](06-data-model.md) | A versioned header contract and explicit alias confirmation prevent a plausible but incorrect column binding. | G03 |
| DEC-D05 | [Transfer recovery](07-ingestion.md) | The importer resumes against verified receipts and seals the assembled digest so retries cannot silently substitute input. | G04 |
| DEC-D07 | [Rule precedence](08-rules.md) | The rule engine assigns each ordinal once and keeps the first row’s actual disposition, including rejection. Replays use new runs. | G05 |
| DEC-D20 | [Drift](08-rules.md) | Data stewards compare compatible baselines and fixed source denominators so filtering cannot hide a change. | G06 |
| DEC-S09 | [Sandbox resources](09-security.md) | Operations reserves and meters actual resources. A skipped inspection keeps the version quarantined. | G07 |
| DEC-S12 | [Anomaly review](08-rules.md) | Absolute limits catch first-import anomalies. Relative changes trigger independent review. Neither permits automatic deletion. | G08 |
| DEC-S16 | [Linkage continuity](10-privacy.md) | Stewards and key custodians verify continuity across source and key changes to prevent a false match or a fresh disclosure allowance. | G09 |
| DEC-S29 | [Output channels](10-privacy.md) | The disclosure service evaluates final and optional cells together and gives each renderer only approved fields. | G10 |
| DEC-R09 | [Metformin](20-terminology.md) | A terminology steward resolves product ingredients including combinations, with explicit negative and conflict cases. | G11 |
| DEC-R14 | [Dictionary approval](20-terminology.md) | An independent reviewer signs a pinned dictionary. Row and distinct-binding checks reveal rare gaps that high averages can conceal. | G12 |
| DEC-R16 | [Readiness](11-research.md) | Separate structural, evidence, verification and disclosure decisions prevent a ready snapshot from promising every answer. | G13 |
| DEC-R20 | [Certification](11-research.md) | A restricted service checks the sealed candidate before activation without exposing an unpublished snapshot. | G14 |
| DEC-R25 | [Missing evidence](11-research.md) | The evaluator retains the impact of excluded evidence so a missing earlier event cannot promote a later refill. | G15 |
| DEC-R29 | [Execution mode](12-interfaces.md) | Admission uses measured cost and bounded slots. A handoff retains the same execution to prevent duplicate work. | G16 |
| DEC-R31 | [Computation reuse](12-interfaces.md) | Only restricted evidence can be reused. A fresh release decision accounts for current authority and prior disclosures. | G17 |

**TEST-R16** concerns what happens when a supported test has no qualifying records. A complete evaluation yielding zero receives the uniform withheld response. A missing required capability returns an unavailable outcome without a number. Unsupported meanings fail validation. The [interface precedence](12-interfaces.md) also covers permission failures, stale snapshots and service outages. See G13 and G15.

## Walkthrough of one difficult case

An importer reconnects after a partial transfer. The service reuses matching receipts and verifies the completed bytes. Inspection clears the exact version. The rules engine finds two identical prescriptions with no start date and a later dated refill. It rejects the first invalid row and records the second as a duplicate of it. Every ordinal balances.

The missing date could still change age at first exposure. Structural accounting alone cannot settle the question. An ordinary snapshot may support an unrelated analysis after its structural and review gates pass. The challenge candidate stays private and the preceding active snapshot remains available. A corrected submission gets its own version. Only a sufficient and independently verified challenge candidate can activate. A subsequent count still requires a live disclosure decision on each delivery.

## Optimizations and limits of the evidence

| Design choice | Reason and measurement still required |
|---|---|
| Narrow event columns, consistent key types, earliest prescription per person and same-row lab conditions | The [local experiment](simulation/observations.md) favored early filtering and aggregation. Compare full database plans and member sets under real workspace policies. No production speedup is claimed. |
| Brief serialized release transaction | The abstract race model showed stale checks can fail. Compare history outside the transaction and verify its generation inside it. Measure contention without separating related disclosures. |
| Bounded workers, backpressure and private reuse | Limit competing scans and repeated work. Qualify memory, scratch, throughput, scanner coverage and queue latency against the actual environment. |
| Latest-request checks on research and search | Repeating a definition can produce several valid replies. Only the current execution and request may control the screen or export. Test all reply orders and access changes. |

## What remains unproven

The numerical limits for sandboxing, anomalies, worker admission, timeouts and cache lifetime are initial engineering choices. Record measurements and approvals under [operations](13-operations.md) before claiming capacity. The [dictionary](20-terminology.md) specifies review cases and coverage requirements. Actual source vocabulary, independent sign-off and the answer to the challenge are unknown until an authorized user import. The [verification chapter](14-verification.md) defines 75 acceptance cases. This revision records no integrated passes, deployed release or real-patient approval.
