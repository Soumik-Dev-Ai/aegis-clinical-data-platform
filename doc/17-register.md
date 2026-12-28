# Architecture discussion register

> [ADR-014](decisions/014-clinical-questions.md) adds D01–D15 to the earlier discussion register. It supersedes the earlier deferral of Advanced for planning. Execution remains gated by the [live checklist](../tasks/todo.md).

See the [implementation and acceptance cross-reference](25-feature-integration.md#traceability-from-design-to-acceptance) for the part, integration point and test evidence required for each decision. Use DEC- and TEST- prefixes when discussing a shared identifier.

[Documentation index](README.md) · [Decision rationale](decisions/README.md) · [Interface decisions](02-experience.md) · [Motion](03-motion.md) · [17 review decisions](19-resolutions.md)

This is a cross-reference for the 105 discussion items, not a count of implemented features. Identity, dataset and security decisions were approved as design direction. Scope is constrained by the owner's subsequent decision to concentrate on ordinary core behavior and defer upgrades. See the separate website references for the final navigation and motion changes. The original approval counts describe broad choices. Detailed review rules, numeric settings and terminology examples are engineering recommendations awaiting the evidence specified in the [review record](19-resolutions.md).

## [Accounts and organizations](05-identity.md)

Seven user-approved choices.

| ID | Topic | Direction |
|---|---|---|
| U01 | Registration | Public personal signup, extra checks for organizational privileges |
| U02 | Creation | [Organization verification](05-identity.md) · Platform reviewers check each expanded privilege and record a separate appeal so creating an account cannot confer institutional authority. |
| U03 | Roles | Fixed roles plus scoped grants, no arbitrary role editor in core |
| U04 | Membership | One account can hold multiple independent workspace memberships |
| U05 | External collaboration | [Revocation](05-identity.md) · The delivery broker checks a live grant during transfer because a previously issued link can outlive the grant. |
| U06 | Personal access | Same core analysis and privacy rules, smaller quotas |
| U07 | Approvals | Automate safe routine queries, review elevated grants and restricted actions |

## [Dataset architecture](07-ingestion.md)

Twenty-two user-approved design decisions. Also see [schema](06-data-model.md) and [rules](08-rules.md).

| ID | Topic | Direction |
|---|---|---|
| D01 | Source | User-imported synthetic data only |
| D02 | Formats | CSV, folder and strictly inspected ZIP |
| D03 | Compatibility | [Input compatibility](06-data-model.md) · A versioned header contract and explicit alias confirmation prevent a plausible but incorrect column binding. |
| D04 | Storage | Quarantine, approved source, protected clinical layer and research views |
| D05 | Transfer | [Transfer recovery](07-ingestion.md) · The importer resumes against verified receipts and seals the assembled digest so retries cannot silently substitute input. |
| D06 | Versioning | Immutable source manifests |
| D07 | Rules | [Rule precedence](08-rules.md) · The rule engine assigns each ordinal once and keeps the first row’s actual disposition, including rejection. Replays use new runs. |
| D08 | Record failures | Explicit row-level dispositions and reasons |
| D09 | Structure failures | Block publication |
| D10 | Missing values | Field-specific rules, no invented evidence |
| D11 | Duplication | Remove exact duplicates, preserve uncertain distinct events |
| D12 | Corrections | New source version or new run according to what changed |
| D13 | Jobs | Asynchronous bounded workers and validated checkpoints |
| D14 | Activation | Atomic change of the active snapshot pointer |
| D15 | Approval | Automatic for eligible personal imports, configurable organization review |
| D16 | Linkage | Stable within lineage, separated across unrelated datasets |
| D17 | Replication | Bind research to a verified snapshot |
| D18 | Ownership | Workspace ownership with project-specific access |
| D19 | Deletion | Dependency checks, restricted cleanup and backup tracking |
| D20 | Diagnostics | [Drift](08-rules.md) · Data stewards compare compatible baselines and fixed source denominators so filtering cannot hide a change. |
| D21 | Adapters | Parquet input, FHIR and external connectors remain extensions |
| D22 | Performance | Measure resource usage and enforce correctness gates |

## [Security and privacy](09-security.md)

Thirty-six user-approved decisions. Also see [disclosure](10-privacy.md) and [operations](13-operations.md).

| ID | Topic | Direction |
|---|---|---|
| S01 | Security model | Verify requests, minimize privilege, use independent safeguards |
| S02 | Upload trust | Treat all files and metadata as untrusted |
| S03 | Quarantine | Mandatory before main processing |
| S04 | Local scanner | ClamAV with monitored signature freshness |
| S05 | Cloud scanner | GuardDuty Malware Protection for S3 target |
| S06 | Scanner failure | Preserve quarantine |
| S07 | Sandbox | Fresh disposable restricted environment |
| S08 | Privileges | No production credentials or arbitrary internet |
| S09 | Resources | [Sandbox resources](09-security.md) · Operations reserves and meters actual resources. A skipped inspection keeps the version quarantined. |
| S10 | Archive policy | Validate ZIP members, paths and expansion bounds |
| S11 | Prompt injection | Untrusted text stays inert, model tools isolated |
| S12 | Data poisoning | [Anomaly review](08-rules.md) · Absolute limits catch first-import anomalies. Relative changes trigger independent review. Neither permits automatic deletion. |
| S13 | Provenance | Separate declarations from independently verified evidence |
| S14 | Identifiers | Protected field allowlist, exclude direct identifiers |
| S15 | Pseudonyms | Versioned HMAC-SHA256 using separate protected linkage secret |
| S16 | Continuity | [Linkage continuity](10-privacy.md) · Stewards and key custodians verify continuity across source and key changes to prevent a false match or a fresh disclosure allowance. |
| S17 | Date shifts | One deterministic offset per scoped person |
| S18 | Range | Proposed configurable magnitude 30–180 days, either direction |
| S19 | Age | Derive event eligibility on original calendar dates |
| S20 | Equivalence | Compare actual protected member sets before and after shifting |
| S21 | Encryption | Protected transport, data and backups |
| S22 | Secrets | Separate identities, purpose-specific versioned keys and rotation controls |
| S23 | Minimum count | Suppress zero through nine under the platform floor |
| S24 | Workspace policies | Can strengthen, never weaken the floor |
| S25 | Differencing | Check relevant previous releases and supported overlaps |
| S26 | Complementary suppression | Protect inferable totals, visible differences and hidden output channels |
| S27 | Query execution | Validated typed definitions only |
| S28 | Differential privacy | Separate extension requiring formal accounting and evaluation |
| S29 | Exports | [Output channels](10-privacy.md) · The disclosure service evaluates final and optional cells together and gives each renderer only approved fields. |
| S30 | Tenant isolation | Services, database, object store, caches and workers |
| S31 | Monitoring | Restricted, sanitized security audit |
| S32 | Response | Contain, diagnose, recover and verify |
| S33 | Tests | Automated privacy and security regression requirements |
| S34 | AI permissions | No direct raw records or database access |
| S35 | Claims | Only describe independently supported capabilities |
| S36 | Data scope | Competition-authorized synthetic material exclusively |

## [Research engine](11-research.md)

Forty research proposals preserved under the user's core-first direction. The set was not individually ratified. Extensions are outside the core. Also see [interfaces](12-interfaces.md) and [tests](14-verification.md).

| ID | Topic | Direction |
|---|---|---|
| R01 | Engine | Deterministic modular clinical computation |
| R02 | Representation | Structured immutable definition revisions |
| R03 | Methodology | Cohort selection using explicit clinical predicates |
| R04 | Population | Distinct patients |
| R05 | Index | Explicit clinical reference event |
| R06 | Challenge index | Earliest recorded metformin start |
| R07 | Age | Completed calendar years at the event |
| R08 | Diagnosis | Codes and reviewed concept sets |
| R09 | Medication | [Metformin](20-terminology.md) · A terminology steward resolves product ingredients including combinations, with explicit negative and conflict cases. |
| R10 | Observations | Code, numeric type, unit and comparison |
| R11 | Timing | Explicit calendar-day boundaries |
| R12 | Logic | Bounded conjunctions, conditional support for more complex predicates |
| R13 | Precision | Finite decimal comparisons |
| R14 | Terminology | [Dictionary approval](20-terminology.md) · An independent reviewer signs a pinned dictionary. Row and distinct-binding checks reveal rare gaps that high averages can conceal. |
| R15 | Ambiguity | Require explicit interpretation |
| R16 | Readiness | [Readiness](11-research.md) · Separate structural, evidence, verification and disclosure decisions prevent a ready snapshot from promising every answer. |
| R17 | Primary evaluator | PostgreSQL set-based calculation |
| R18 | Reference evaluator | Independent Python event logic |
| R19 | Verification | Compare membership as well as totals |
| R20 | Certification | [Certification](11-research.md) · A restricted service checks the sealed candidate before activation without exposing an unpublished snapshot. |
| R21 | Explanation | Deterministic methods and safe attrition |
| R22 | Sensitivity | Extension with controlled parameter variation |
| R23 | Comparison | Extension with overlap and release controls |
| R24 | Longitudinal analysis | Extension with explicit baseline and follow-up |
| R25 | Missing evidence | [Missing evidence](11-research.md) · The evaluator retains the impact of excluded evidence so a missing earlier event cannot promote a later refill. |
| R26 | Templates | Challenge definition through the same engine as other queries |
| R27 | Question history | Version revisions and preserve executed definitions |
| R28 | Replay | Bind all relevant inputs and rule references |
| R29 | Modes | [Execution mode](12-interfaces.md) · Admission uses measured cost and bounded slots. A handoff retains the same execution to prevent duplicate work. |
| R30 | Optimization | Selective filtering, existence checks and measured indexes |
| R31 | Caching | [Computation reuse](12-interfaces.md) · Only restricted evidence can be reused. A fresh release decision accounts for current authority and prior disclosures. |
| R32 | Output | Central privacy enforcement |
| R33 | Consistency | Contradiction checks and metamorphic tests |
| R34 | Interpretation | Descriptive associations, no causal claims |
| R35 | Statistics | Extension requiring suitable additional disclosure policy |
| R36 | AI interpretation | Optional structured definition proposal |
| R37 | AI permissions | Optional controlled tools, always deterministic execution |
| R38 | Benchmarking | Record latency, memory, throughput and concurrency |
| R39 | Interview | Explain and vary supported research logic live |
| R40 | Documentation | Preserve rationale, assumptions, verification and limitations |

## Supplemental quality decisions

These decisions extend the original 105 without renumbering them. See [ADR-012](decisions/012-assistant.md) and [the feature specification](28-ai-quality.md). The role mapping and numeric operating defaults are engineering proposals.

| ID | Decision | Verification |
|---|---|---|
| AQ01 | Core explains known diagnostics without AI | Q01–Q03 |
| AQ02 | A2 assigns one role-based presentation after authorization | Q04–Q05 |
| AQ03 | Use minimal external facts and validated, locally rendered guidance | Q06–Q07 |
| AQ04 | Discover, qualify and rank API models dynamically | Q08–Q09 |
| AQ05 | Bound retries, fail over safely and preserve the ordinary report | Q10–Q12 |
| AQ06 | Provide approved languages, checklists, preset follow-ups and authorized downloads within A2 | Q13–Q15 |
| AQ07 | Only F1 may explain research impact with AI | Q15–Q16 |
