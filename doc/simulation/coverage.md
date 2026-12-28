# Traceability and remaining evidence

[Simulation findings](README.md) · [Experiment outputs](observations.md) · [Original decisions](../17-register.md) · [Original tests](../14-verification.md)

The design register and the acceptance sheet reuse IDs such as U01 and R01. This index uses **DEC-** and **TEST-** to distinguish them. Each row describes evidence or the outstanding dependency. **None of these labels means an integrated application test passed.**

- **Model** — A simplified state or numerical model exercised the central rule.
- **Partial** — A primitive operation, related condition or subset was exercised.
- **Review** — Reviewed by inspection or by tracing the user flow.
- **Gap** — A specific unresolved behavior or contract needs definition.
- **Runtime** — Requires a working component or external environment.
- **Extension** — Outside the requested core scope.

## Design register

Review 20 · Gap 17 · Model 29 · Partial 16 · Runtime 14 · Extension 9

| Reference | Topic | Evidence or limitation |
|---|---|---|
| DEC-U01 | Registration | Review. Verify signup, origin requirements and no workspace before verification. |
| DEC-U02 | Creation | Gap. Define expanded privileges, approval authority and appeal criteria. |
| DEC-U03 | Roles | Model. Independent grant paths and explicit denials have different outcomes. |
| DEC-U04 | Membership | Model. A current-membership bit was exercised. No actual workspace switching. |
| DEC-U05 | External collaboration | Gap. Specify revocation effects on already issued download authorizations. |
| DEC-U06 | Personal access | Review. Same policy floor is coherent. Personal quotas have no numeric budget. |
| DEC-U07 | Approvals | Model. Approval gate tested as a flag. Test conflicting roles and self-approval. |
| DEC-D01 | Source | Review. No clinical dataset was consumed. Inspect actual CLI discovery separately. |
| DEC-D02 | Formats | Partial. CSV quote, BOM and width probes. No actual ZIP or directory parser. |
| DEC-D03 | Compatibility | Gap. Specify exact mandatory headers, aliases and conflict ownership. |
| DEC-D04 | Storage | Review. Logical layers are compatible. A sandbox handoff format is absent. |
| DEC-D05 | Transfer | Gap. Add resume, expiry, checksum mismatch and abandoned-part response semantics. |
| DEC-D06 | Versioning | Model. Existing pointer protected on conflicting writes. No durable manifest store. |
| DEC-D07 | Rules | Gap. Define ruleset migration and precedence for overlapping invalid/duplicate rows. |
| DEC-D08 | Record failures | Model. Equal totals can hide ordinal loss. Check exact source-key coverage. |
| DEC-D09 | Structure failures | Partial. Strict CSV caught broken quoting. A parser still accepted unequal widths. |
| DEC-D10 | Missing values | Review. Optional null differs from missing eligibility evidence. Need source fixtures. |
| DEC-D11 | Duplication | Partial. Exact repeated tuples identified. Similar events need a verified equality key. |
| DEC-D12 | Corrections | Review. New input and new ruleset correctly have different lineage. |
| DEC-D13 | Jobs | Model. Lease expiry, retry and cancellation simulated. No real task queue. |
| DEC-D14 | Activation | Model. Atomic recheck prevents stale publication in six interleavings. |
| DEC-D15 | Approval | Model. Approval bit required. Personal auto-approval requires explicit policy proof. |
| DEC-D16 | Linkage | Review. Linkability boundary is defined. No real keyed service was exercised. |
| DEC-D17 | Replication | Review. Snapshot pinning is clear. Replay after source/key deletion is conditional. |
| DEC-D18 | Ownership | Model. Role and project gates explored. No actual database enforcement. |
| DEC-D19 | Deletion | Runtime. Deletion must reconcile prior versions, derivations, ledger obligations and backup expiry. |
| DEC-D20 | Diagnostics | Gap. Define drift baselines, denominators and action thresholds before automation. |
| DEC-D21 | Adapters | Extension. An adapter must map through the same trusted schema. |
| DEC-D22 | Performance | Partial. Numeric workload measured. Real CSV, ledger, worker and network excluded. |
| DEC-S01 | Security model | Model. Combined prerequisites explored. Real trust boundaries remain untested. |
| DEC-S02 | Upload trust | Review. Inspect raw text and archive boundaries before trusting metadata. |
| DEC-S03 | Quarantine | Model. No non-clear state authorized publication in the gate model. |
| DEC-S04 | Local scanner | Runtime. ClamAV availability, freshness and configured limits not tested. |
| DEC-S05 | Cloud scanner | Runtime. No AWS service, account or verified event connection. |
| DEC-S06 | Scanner failure | Model. Timeout, missing service and skipped scan remained held. |
| DEC-S07 | Sandbox | Runtime. Isolation, disposable filesystem and cleanup need real execution. |
| DEC-S08 | Privileges | Runtime. Restricted network and IAM must be checked on deployed identities. |
| DEC-S09 | Resources | Gap. File, expansion, field, process and time budgets lack measured settings. |
| DEC-S10 | Archive policy | Runtime. ZIP restrictions are specified. No archive safety claim. |
| DEC-S11 | Prompt injection | Review. Instructions remain inert by design. No model execution. |
| DEC-S12 | Data poisoning | Gap. Anomaly handling is sound in principle. Review thresholds are unspecified. |
| DEC-S13 | Provenance | Review. A checksum does not establish permission or provenance. |
| DEC-S14 | Identifiers | Runtime. Need an output schema and log leak test, including failure paths. |
| DEC-S15 | Pseudonyms | Runtime. No actual HMAC service or secret handling tested. |
| DEC-S16 | Continuity | Gap. Define identity continuity when lineage or keys change. |
| DEC-S17 | Date shifts | Model. One offset per abstract case preserved day comparisons. |
| DEC-S18 | Range | Partial. Sampled both signs and endpoints, not all allowed offsets. |
| DEC-S19 | Age | Model. Original age prevented birthday errors exposed by naive recomputation. |
| DEC-S20 | Equivalence | Model. Membership was compared against the original date expectation. |
| DEC-S21 | Encryption | Runtime. TLS, storage, backups and access to keys are untested. |
| DEC-S22 | Secrets | Runtime. Secret isolation, rotation, historical access and recovery are untested. |
| DEC-S23 | Minimum count | Model. Minimum floor combinations exercised. No actual response inspection. |
| DEC-S24 | Workspace policies | Model. Used the maximum of the proposed applicable floors. |
| DEC-S25 | Differencing | Model. Pairwise checking leaves multi-set risk. See finding 2. |
| DEC-S26 | Complementary suppression | Model. Known complementary cells require evaluating the complete response. |
| DEC-S27 | Query execution | Partial. Parsed the documented query example. No real query validator. |
| DEC-S28 | Differential privacy | Extension. No differential privacy guarantee or budget claimed. |
| DEC-S29 | Exports | Gap. Enumerate renderer, chart, export and hidden metadata tests per channel. |
| DEC-S30 | Tenant isolation | Runtime. Logic gates do not establish RLS, cache or queue isolation. |
| DEC-S31 | Monitoring | Runtime. No actual sanitized audit sink or error trace observed. |
| DEC-S32 | Response | Runtime. No incident, restored backup or revocation drill. |
| DEC-S33 | Tests | Review. Acceptance set exists. No integrated suite available. |
| DEC-S34 | AI permissions | Extension. No assistant or AI permissions implemented in this study. |
| DEC-S35 | Claims | Review. Design and benchmark evidence are explicitly separated. |
| DEC-S36 | Data scope | Review. Tests used abstract values only. No approval of a supplied clinical file. |
| DEC-R01 | Engine | Model. One exact template and a 90-day variation evaluated. |
| DEC-R02 | Representation | Partial. Example JSON was parsed. Revision serialization requires implementation. |
| DEC-R03 | Methodology | Model. Boolean membership and temporal predicates combined in a grid. |
| DEC-R04 | Population | Model. Duplicate matching events did not multiply protected selections. |
| DEC-R05 | Index | Model. Tested a medication anchor only. |
| DEC-R06 | Challenge index | Model. Age-first selection admitted 256 extra cases. |
| DEC-R07 | Age | Model. Birthday edges and March 1 convention checked under six offsets. |
| DEC-R08 | Diagnosis | Partial. Exact diagnosis flag tested. No clinical terminology expansion. |
| DEC-R09 | Medication | Gap. Need an approved ingredient dictionary and conflict fixtures. |
| DEC-R10 | Observations | Partial. Validity flag simulated. No clinical unit conversion tested. |
| DEC-R11 | Timing | Model. Written day and bounded-window edge behavior exercised. |
| DEC-R12 | Logic | Partial. Tested conjunction and existence, not arbitrary nested conditions. |
| DEC-R13 | Precision | Partial. Exact hundredths in SQL, separate precision counterexample. |
| DEC-R14 | Terminology | Gap. Dictionary content, version and coverage need validation. |
| DEC-R15 | Ambiguity | Review. Reject ambiguities instead of filling absent clinical meaning. |
| DEC-R16 | Readiness | Gap. Disentangle dataset publishability from question-specific sufficiency. |
| DEC-R17 | Primary evaluator | Runtime. SQLite is a reasoning proxy only. PostgreSQL not executed. |
| DEC-R18 | Reference evaluator | Partial. Python expectation used construction labels. No independent source parser. |
| DEC-R19 | Verification | Model. Both time windows matched the expected membership. |
| DEC-R20 | Certification | Gap. Define the restricted prepublication candidate evaluation path. |
| DEC-R21 | Explanation | Model. Releasing an intermediate count first can block the intended final answer. |
| DEC-R22 | Sensitivity | Extension. Monotonicity exercised. No sensitivity result release service. |
| DEC-R23 | Comparison | Extension. Abstract overlap checks only. |
| DEC-R24 | Longitudinal analysis | Extension. Baseline selection, ties and follow-up coverage remain untested. |
| DEC-R25 | Missing evidence | Gap. Clarify unclassifiable records versus negative evidence. |
| DEC-R26 | Templates | Partial. Definition example is parseable. No interactive template runner. |
| DEC-R27 | Question history | Review. Immutable revisions specified. Storage and replay need enforcement. |
| DEC-R28 | Replay | Review. Include key, policy and mapping versions in replay evidence. |
| DEC-R29 | Modes | Gap. State when a request returns immediately or becomes a job. |
| DEC-R30 | Optimization | Partial. Early filtering benchmark supports this design. Confirm real query plans. |
| DEC-R31 | Caching | Gap. Separate computation cache authorization from fresh release approval. |
| DEC-R32 | Output | Model. Tested gates, exact differences and serialized decisions, not every channel. |
| DEC-R33 | Consistency | Partial. Tested threshold and window monotonicity for the generated grid. |
| DEC-R34 | Interpretation | Review. Descriptive claims and source limitations remain appropriate. |
| DEC-R35 | Statistics | Extension. Exact-count controls do not authorize numeric statistics. |
| DEC-R36 | AI interpretation | Extension. No AI-assisted interpretation was included. |
| DEC-R37 | AI permissions | Extension. Any tool request must pass existing validation independently. |
| DEC-R38 | Benchmarking | Partial. Repeated proxy latency and peak process memory. No live load. |
| DEC-R39 | Interview | Review. The documented interview exercise is feasible as a design walkthrough. |
| DEC-R40 | Documentation | Review. Baseline links and identifiers checked, including overlapping ID names. |

## Acceptance cases

Runtime 13 · Review 11 · Partial 14 · Model 19 · Gap 1

| Reference | Topic | Evidence or limitation |
|---|---|---|
| TEST-I01 | Folder with spaces, renamed parent and different patient IDs | Runtime. No executable CLI to run on another folder. |
| TEST-I02 | Missing file or duplicate required role | Review. Manifest role invariants documented, no importer. |
| TEST-I03 | Reordered columns, BOM, quoted comma, multiline field | Partial. Quoted multiline and BOM inputs exercised. Reordering not executed. |
| TEST-I04 | Truncated quoted field with ambiguous boundaries | Partial. Strict parser rejected truncated quotes. No publication gate integration. |
| TEST-I05 | Impossible date and blank optional STOP | Partial. Invalid date rejected. Optional STOP handling not executed. |
| TEST-I06 | Unknown PATIENT reference | Review. Referential constraints documented. No patient join service. |
| TEST-I07 | Duplicate exact event and distinct same-day event | Partial. Duplicate tuples and repeated matches tested. No disposition service. |
| TEST-I08 | Conflicting identities under one source key | Review. Dependent rows must remain held until conflicts resolve. |
| TEST-I09 | Incompatible HbA1c unit, invalid numeric result or non-finite number | Partial. Decimal and validity-bit probes. Real unit mapping untested. |
| TEST-I10 | Verified unit synonym and approved categorical result | Runtime. Need the canonical dictionary and controlled categorical vocabulary. |
| TEST-I11 | Reordered rows or retried job | Model. Attempt replay checked, no full CSV permutation test. |
| TEST-I12 | Failure during activation | Model. Crash and conflicting-pointer cases protected prior activation. |
| TEST-I13 | Two findings on one record | Model. Duplicate ordinal counterexample shows why totals alone are weak. |
| TEST-I14 | Changed mapping on same source | Review. Same-source mapping revision identified. Persisted new lineage untested. |
| TEST-R01 | Exact 18th birthday / day before | Model. Age cases include day before, birthday and day after. |
| TEST-R02 | First prescription at 17, second at 19 | Model. First at 17 followed by adult refill included as a negative case. |
| TEST-R03 | Diagnosis after exposure | Model. Both diagnosis directions exercised. |
| TEST-R04 | Similar description with another diagnosis code | Partial. Another code excluded. No description mapping involved. |
| TEST-R05 | 5.70% / 5.71% | Model. Tested 5.70 and 5.71 using integer hundredths. |
| TEST-R06 | Same day later clock time / following day | Model. Index day and following day exercised. |
| TEST-R07 | Offset timestamp would cross day if converted to UTC | Partial. Python written-day versus UTC example only. |
| TEST-R08 | Earlier high test and later low test | Model. Every fixture included an early high and a late low distractor. |
| TEST-R09 | Repeated qualifying tests and diagnoses | Partial. Multiple observations and refill exercised, no repeated diagnosis rows in grid. |
| TEST-R10 | Combination prescription with a verified metformin ingredient | Runtime. No validated combination-drug dictionary. |
| TEST-R11 | Unresolved earlier treatment date | Review. Certification rule exists, cross-service status needs definition. |
| TEST-R12 | Day 0, 1, 90 and 91 in a days 1–90 query | Model. Tested days 0, 1, 90 and 91. |
| TEST-R13 | Leap-day birth and both adjacent anniversary dates | Model. Tested leap-day and neighboring dates under declared convention. |
| TEST-R14 | Equal counts, different protected sets | Model. Equal cardinality with unequal sets demonstrated. |
| TEST-R15 | Different versions with identical clinical question | Review. Separate version identity specified, no persisted executions. |
| TEST-R16 | No relevant measurements versus missing test capability | Gap. Define unsupported scope, unavailable evidence and withheld response precedence. |
| TEST-P01 | Actual sizes 0 through 9 | Partial. Count gate evaluated. No response, chart or side-channel measurements. |
| TEST-P02 | 10 under floors 10 and 20 | Model. Minimum 10 and stricter 20 checked. |
| TEST-P03 | Related counts isolating one person or revealing a hidden table cell | Model. Nested groups and disjoint sibling residual tested. |
| TEST-P04 | Two simultaneous related releases | Model. All six two-request interleavings, no database isolation test. |
| TEST-P05 | Query through CLI, chart, report, cache and API | Runtime. No running HTTP, CLI, rendering or export integration. |
| TEST-P06 | Reused source identity across files, versions and unrelated scopes | Runtime. No real keys or scoped linkage tested. |
| TEST-P07 | Shift every retained date including optional ends | Partial. Shifted events and ages compared. Optional ends and nulls need instrumentation. |
| TEST-P08 | Unexpected identifying column, source values in parser error | Runtime. No actual sanitizer, logging sink or failure response test. |
| TEST-P09 | Revoked user revisits cached report or pending job | Partial. Abstract revocation blocked publish. No cached URL retrieval. |
| TEST-P10 | Tenant switch using same database connection, cache and worker pool | Runtime. Real pooled connection, queue and cache required. |
| TEST-P11 | Expired invite, MFA missing or final owner leaving | Partial. Owner interleavings modeled. MFA and invite races not integrated. |
| TEST-P12 | Paused scanner, stale signatures or unsupported archive | Model. Non-clear scanner states held. Signature age not checked against scanner. |
| TEST-P13 | Controlled scanner signal or mismatched inspected version | Model. Version mismatch and threat flags blocked approval. |
| TEST-P14 | Over-limit archive or malformed structure | Runtime. No real resource limit or sandbox process exercised. |
| TEST-P15 | Instruction-like text in filename or description | Review. Data-as-text boundary described. No model or tool execution. |
| TEST-P16 | Formula-like text in exportable metadata | Runtime. Needs generated artifact and spreadsheet verification. |
| TEST-P17 | Arbitrary SQL, patient ID search, unsupported operator | Runtime. No live parser or endpoint exercised. |
| TEST-P18 | Missing disclosure history or stale restore | Partial. Missing-history gate modeled, stale restore drill outstanding. |
| TEST-U01 | Get started, How it works, Home cards, header links and Back | Review. Route and card names checked. No working site to navigate. |
| TEST-U02 | Visitor, member, owner and sign-out | Review. Header states specified, authentication never exercised. |
| TEST-U03 | Type quickly, erase, use keyboard and delay a search response | Partial. Out-of-order response risk modeled. No keyboard/browser test. |
| TEST-U04 | Edit criteria after an approved run | Model. Repeated-definition race exposed stale response risk. |
| TEST-U05 | Leave landing page untouched for several target intervals | Review. Autonomous drift requirement present. No rendered animation test. |
| TEST-U06 | Redirect by drag, release, pause, adjust manually, reset | Review. Priority of pause over resumed movement specified. |
| TEST-U07 | Reduced motion, hidden tab, graphics loss | Model. Abstract motion state priority only, no actual rendering. |
| TEST-U08 | 320–1440 px, zoom, keyboard, screen reader and both themes | Runtime. Device, zoom, screen-reader, contrast and layout checks outstanding. |
| TEST-U09 | Slow network, empty account and server errors | Runtime. No throttled-network UI, error or skeleton behavior measured. |
| TEST-U10 | Theme change and route transitions | Runtime. No real theme persistence, rendering or GPU cleanup trace. |
