# Aegis design review · simulation evidence

**28 December 2026 IST · Independent of the unfinished website**

[Original design](../README.md) · [105 decisions and 58 acceptance cases mapped individually](coverage.md) · [Experiment outputs](observations.md)

## Verdict

The challenge calculation is internally consistent under the defined assumptions. The person-first query strategy is promising. **The full system has not been shown to be correct, secure, fast or deployable.** In particular, no running API, ingestion worker, PostgreSQL policy, malware scanner or browser application was tested.

The original 32 Markdown files and four mockup references were examined against the existing 105 directions, 58 acceptance cases and the proposed API. All 138 baseline local links resolved. The baseline fingerprint and experiment details are in [observations](observations.md). This review adds documentation only. It does not amend the approved design or introduce a roadmap.

### What the numbers mean

| Experiment | Observed | Interpretation |
|---|---|---|
| Cohort membership | 30,720 constructed cases × 2 windows, zero differences | The simplified SQLite calculation matched an independent Python expectation for the grid. These are 61,440 decisions on 30,720 cases. |
| Birthday sensitivity | 8,998 eligibility changes in 197,226 deliberately boundary-heavy combinations | Recomputing age after shifting dates is unsafe. Preserve the original event-age fact as designed. This is not an estimate of frequency in the source. |
| Publication | 24,576 gate combinations, 128 retry scenarios | Only the fully valid gate combination admitted publication. The retry model preserved the expected pointer in every scenario. |
| Races | Four of six two-request interleavings failed under a stale precheck, zero under atomic recheck | The prescribed atomic checks matter for owner removal, publication and privacy history. This is an abstract scheduler, not a database transaction test. |
| Research performance proxy | 1,891,032 narrow integer rows, 3 independent processes per distribution | Filtering and grouping before the laboratory join consistently beat a wider eager join. Production latency and memory remain unknown. |
| UI freshness | 4 of 6 wrong final responses without a guard, 3 of 6 with definition-only matching, 0 of 6 using the last run ID | Returning to a previous query does not mean an old request may replace its new result. |
| App acceptance tests | **0 of 58 executed against an integrated Aegis build** | Partial evidence and unresolved cases are listed separately in the coverage table. |

These experiments use abstract generated values and program states in memory. There was no clinical import, real patient data, organizer answer, network service, deployment or application change. No synthetic clinical dataset was distributed.

## Findings that affect correctness or safe release

Each proposed clarification below is a review suggestion. Where the design already names the control, the experiment shows why it should remain mandatory.

### 1. Separate the final answer from optional intermediate results

[Research](../11-research.md) permits a funnel and [privacy](../10-privacy.md) guards related counts. In a model with nested group sizes 110, 54 and 50, releasing 50 alone passed an empty history. Publishing 54 first blocked the final 50 because the difference is four. The proposed pair of 110 and 50 was permissible under that model.

**Specify the release order.** Evaluate the complete response privately. Prioritize the final answer and drop unsafe optional intermediates, including denominators and chart metadata. Never ignore prior released information to achieve that result. If history already forbids the final count, withhold it. Confirm that independently verified means computationally checked, not necessarily releasable.

### 2. Pairwise checks do not cover all combinations

Under the deliberately simplified overlap check, two known disjoint groups of 20 each and a total of 41 pass individual minimums and pair comparisons. Together they leave a remainder of one. This reproduces a documented residual risk, not a demonstrated vulnerability in deployed software.

**Clarify the supported family of releases.** For known partitions, check all released siblings and totals together. For related snapshots specify lineage, audience, trusted linkability and history retention. Withhold comparisons that cannot be evaluated reliably. Do not market this policy as formal anonymity. See [the existing privacy limits](../10-privacy.md).

### 3. A row rejection can change another row's meaning

A missing earlier medication date can make an adult refill appear to be the first prescription. A superficially complete ledger can therefore coexist with an uncertain cohort. [MED-001](../08-rules.md) recognizes the problem. [Publication](../07-ingestion.md) and [research readiness](../11-research.md) need a single enforceable outcome.

**Proposed distinction.** Keep independent flags for structurally publishable, eligible for this analysis, verified and releasable. Unresolved quarantined rows still block publication. Even after final rejection, retain the affected concept and evidence-gap flag privately. Refuse certification if unresolved evidence could change the answer. Ensure the CLI and API agree about this status.

### 4. Exact date and value semantics deserve executable contracts

The simulation confirmed the birthday hazard. A person born on 1990-01-01 reaches 18 on 2008-01-01. Shifting both by 90 days gives 1990-04-01 and 2008-03-31. Naive recomputation returns 17. Keep age on the original event and enforce the declared leap-day convention. A missing source date is not a birthday approximation problem.

The value 5.7001 exceeds 5.7 but rounds to 5.70 at two decimal places. Specify accepted scale, reject unsupported loss of precision, and bind it consistently through CSV, normalization, reference, database and API. The cohort grid uses hundredths only. The separate Decimal probe tests this additional edge. Validate calendar syntax before extracting the written date. An offset case changed May 12 to May 13 under UTC conversion.

### 5. Current permissions need a deterministic precedence rule

In 4,608 abstract combinations, two outcomes changed if an expired grant was treated as a blanket veto rather than removal of that grant path. Five changed if a grant bypassed an explicit denial. These counts measure policy ambiguity, not observed authorization failures.

**Specify:** account, membership, permission and explicit restrictions are mandatory gates. For ordinary independent positive grants, discard expired paths and accept any remaining valid path. Removing the team grant must not silently remove a valid direct grant. Explicit deny always wins. Preserve a safe explanation of access sources. Test against the actual database role and pooled connections.

### 6. Pin asynchronous results to an execution

For successive drafts Q → V → Q, the original Q response shares the final definition fingerprint. Three of six reply permutations ended on the older Q when only the definition was checked. Bind the visible response to the active workspace, snapshot, revision and most recent execution/request ID. Ignore superseded responses and disable export until the displayed result matches the current run and authorization. Also scope typeahead requests independently.

### 7. Tie reconciliation to actual logical ordinals

A three-record source with outcomes assigned to ordinals 1, 1 and 3 balances by total, yet record 2 was lost. Enforce the existing uniqueness constraint plus equality with the expected ordinal set per file and completeness of parsing. Define duplicate precedence for identical invalid rows. One defensible policy records the first row's invalid outcome and links the duplicate to that rejected original without implying acceptance. Keep both issue reasons separate from disposition counts.

### 8. The page contract exceeds the API examples

[Website](../02-experience.md) and [interface contract](../12-interfaces.md) cover different levels of detail. The HTTP table lacks explicit collection and mutation semantics for run listing, report listing, invitations accepted or revoked, workspace policy edits, ownership transfer, grant renewal, member removal, dataset archive/deletion, and upload resumption. Specify whether each uses an API, framework account route or authorized server action. Also define a safe mapping between pipeline run IDs and research execution IDs, status polling, 409 retries and revocation during pending downloads. The current table is illustrative. Absence from it does not prove a broken endpoint.

### 9. Scope publication verification without a circular dependency

[Architecture](../04-architecture.md) requires verification before activation, but [research](../11-research.md) normally selects an already published snapshot. Explicitly allow only an internal certification service to evaluate private staged candidates. Do not give ordinary researchers early access or emit a release from that internal calculation. A blocked challenge certification must preserve the previous active pointer.

## Performance and efficiency

### Measured local proxy

Values in milliseconds are nearest-rank percentiles within each 40-run warm sample. Each row below is the **median of the three process-level measurements**, not a pooled percentile. Environment and all individual timings are in [observations](observations.md).

| Synthetic integer workload | First call | Warm p50 | Warm p95 | Warm p99 |
|---|---:|---:|---:|---:|
| Uniform, narrow early filters | 5.77 | 2.658 | 3.268 | 4.020 |
| Uniform, wider eager join | 50.30 | 26.874 | 40.088 | 43.682 |
| Concentrated IDs, narrow filters | 6.22 | 2.863 | 3.673 | 3.912 |

The narrow variant was approximately **12.3× faster by median warm p95** on this model. The comparison combines several changes, including eager versus lazy execution, filter placement, projection and person-level grouping. No single change gets sole credit. In a sample of 40, the nearest-rank p99 is the maximum and should be treated cautiously.

- On the uniform keys an entirely unfiltered event join would yield **1,574,081,241** intermediate rows. Concentrating a fifth of each event stream onto 40 keys raised the estimate to **113,702,738,623**. These products were computed from frequencies. Neither enormous join was materialized. Even the measured wider baseline already filtered diagnosis and medication.
- Keep person-grain selection, verified codes, early projections, earliest exposure and same-event checks. Benchmark actual PostgreSQL query plans with matching key types and tenant policies. An SQLite diagnostic on 768 cases took median 0.66 ms with consistent keys versus 42.67 ms with untyped event keys. The query planner switched from searches to scans. Do not assume that ratio transfers to PostgreSQL.
- The integer arrays occupied about 27.14 MiB, far smaller than full CSV text and ledger artifacts. Peak process working sets were 202–218 MiB for combined uniform tests and about 106 MiB for narrow-only skew tests. These are not per-query allocations or worker sizing figures.
- The local Polars import initially failed because the process returned a blank machine architecture. Confirming win-amd64 and supplying the matching architecture **in the benchmark process only** restored the normal CPU check. No dependency, safety check or machine setting was changed. Include an actual import-and-small-operation check in runtime preflight.
- For 100 simultaneous requests sharing one serialized privacy gate, 25 ms of constant service per request already puts the 95th completion at 2,375 ms before any other work. This is queue arithmetic, not a load test. Keep analytical scans outside the lock, revalidate the history version and current grants inside the atomic decision, and measure contention by disclosure scope. Do not split a shared risk boundary for speed.
- The landing and Home reference PNGs are approximately 1.75 MB and 1.86 MB respectively. They are design evidence, not web payloads. Reserving the stage area and deferring GPU work are sensible. No LCP, INP, CLS, frame time, reduced-motion behavior or mobile fit was measured.

## Limits of the review

The calculations do not measure CSV ingestion, exact duplicate handling at scale, clinical mapping accuracy, actual key management, browser rendering, persistent roles, network cost, repeated-user load, scan coverage, backup restores or production release safety. In particular the local proxy cannot establish compliance with the performance targets in [the test specification](../14-verification.md). The verdict is evidence for some design choices, with unresolved contracts and explicit test gaps.
