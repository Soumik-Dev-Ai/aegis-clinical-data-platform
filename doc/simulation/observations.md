# Method and captured experiment output

[Simulation review](README.md) · [Coverage](coverage.md)

**Origin.** Local, one-off, in-memory Python experiments performed on 28 December 2026 IST. No app module was imported. No clinical files were opened. The values below are experiment telemetry and invented numerical edge cases. They are neither clinical results nor live-system tests.

**Baseline.** 32 Markdown files under doc before adding this review. SHA-256 of concatenated relative POSIX paths, each followed by one null byte and that file's raw bytes, in sorted Windows path order: `b6947ae78a20061136666f83e14501694d1a0b55eab4e67cc1ce3924291f91c5`. This is a document fingerprint, not a data identifier. All 138 local documentation links resolved. The first JSON example in [interfaces](../12-interfaces.md) supplied the age and threshold constants. Other grid semantics were transcribed from the specification.

## A · Clinical logic as abstract predicate tests

Cartesian product in order: 4 birth anchors (2000-02-29, 2001-03-01, 2002-06-15, 2003-12-31), 3 first-exposure positions around the eighteenth anniversary (−1, 0, +1 day), 4 diagnosis states (other code, absent, before, after), 5 test lags (−1, 0, 1, 90, 91 days), 4 decimal values (5.69, 5.70, 5.71, 7.01), 2 validity states, 2 refill states, 2 duplication states and 4 common shifts (−180, −30, 30, 180 days). Use March 1 for a February 29 birthday in a non-leap year.

The expected Python membership used construction labels, the unshifted anniversary position and exact decimal comparisons. The SQLite 3.42.0 query used typed integer join keys, earliest exposure, original event age, shifted ordinal days, integer hundredths and same-event existence. A refill was 20 days later and inserted first. All cases also included an earlier high reading and a later low reading to catch split predicates. The validity flag is a proxy for acceptable measurement evidence. No drug terminology, source parser, unit mapper, key service or real API was run.

Five deliberately wrong variants show sensitivity to common mistakes. Extra and lost are **case differences** over the unlimited-window grid, not patient counts. The separate birthday sweep evaluated each birth date in 1990–2019 inclusive at day −1, 0 and +1 relative to the proposed anniversary under shifts ±30, ±90 and ±180. Original event-age eligibility agreed with the anniversary for all combinations. The false inclusions and exclusions in the output are for the intentionally naive shifted-date recalculation.

```text
combinations 30720 window None differences 0
combinations 30720 window 90 differences 0
unsafe shifted age decision flips in grid [2560, 2560]
threshold/window monotone True
age first extra 256 lost 0
>= day extra 512 lost 0
>= threshold extra 768 lost 0
diagnosis earlier extra 0 lost 768
unit ignored extra 1536 lost 0
typed queries s 0.3299969998188317
birthday cases 197226 false inclusions 4650 false exclusions 4348 first example ['1990-01-01', '2008-01-01', 90, '1990-04-01', '2008-03-31', True, False]
```

The query-time line covers a group of in-memory diagnostic queries and comparisons. It is not a per-request latency. In the grid the stricter value and narrower window combinations preserved membership nesting. No claim about every possible definition follows.

### SQLite plan sensitivity

The first full-grid trial with untyped event keys was stopped after more than eight minutes of cumulative waiting without a completed result. It is excluded from the cohort comparison and performance statistics. The completed full-grid membership comparison used consistent integer keys. The bounded comparison below tests both variants at a smaller scale.

The same event key was declared either without a type or as INTEGER to match the person table. Indexes were present in both models. A small control used every 40th member of the 30,720-case grid, 11 executions per shape with the first discarded. These sampled combinations are correlated, so do not extrapolate their timings. The useful observation is the change in access plan. Establish the actual PostgreSQL plans with representative parameters separately.

```text
3.42.0 create table p(i integer primary key);create table dx(i, code, day);create table med(i,d,age);create table lab(i,d,v,ok);
CO-ROUTINE first
SCAN med USING COVERING INDEX x1
SCAN f
SEARCH p USING INTEGER PRIMARY KEY (rowid=?)
CORRELATED SCALAR SUBQUERY 2
SCAN dx USING COVERING INDEX x2
CORRELATED SCALAR SUBQUERY 3
SCAN med
CORRELATED SCALAR SUBQUERY 4
SCAN lab
3.42.0 create table p(i integer primary key);create table dx(i integer, code, day);create table med(i integer,d,age);create table lab(i integer,d,v,ok);
CO-ROUTINE first
SCAN med USING COVERING INDEX x1
SCAN f
SEARCH p USING INTEGER PRIMARY KEY (rowid=?)
CORRELATED SCALAR SUBQUERY 2
SEARCH dx USING COVERING INDEX x2 (i=? AND code=?)
CORRELATED SCALAR SUBQUERY 3
SEARCH med USING INDEX x1 (i=? AND d=?)
CORRELATED SCALAR SUBQUERY 4
SEARCH lab USING INDEX x3 (i=? AND d>?)
```

```text
768
join key typed True median 10 ms 0.6585500668734312
join key typed False median 10 ms 42.66555001959205
```

## B · Publication and access

The gate truth table combined six scan outcomes (clear, threat, unsupported, timeout, skipped, offline) with twelve binary flags for object match, structure, accounting, unresolved evidence, keys, privacy, verification, approval, current snapshot, authority, valid worker lease and cancellation. The only admitting pattern was clear plus all positive gates true and neither blocking flag set. Outcome priority affects how failures are classified. This is an internal model-consistency check.

The scheduler enumerated the six valid orders of two read-then-commit operations. Both owners try to leave, both candidate jobs expect the same active pointer, or both users request closely nested cohorts. The model compared trusting the initial checks against checking again at a serialized commit. These are independent examples using the same scheduler. A duplicate-ordinal example shows a balanced total with a missing input identity.

The threshold model varied two policy floors, counts 0–24 and binary access, readiness, verification and ledger availability. Its assertion checks minimum compliance of released results. It does not test the public response body. Burst times are idealized arithmetic assuming simultaneous arrivals and a single constant-duration gate.

```text
gates 24576 Counter({'hold': 14336, 'block': 8192, 'cancel': 1024, 'stale': 896, 'review': 127, 'publish': 1})
atomic False failures ['ABAB', 'ABBA', 'BAAB', 'BABA']
atomic True failures []
threshold cases 3600
3-set residual [(20, 20), (0, 21), (0, 21)] 1
account count 3 unique 2
burst 1 in 2s max serialized service in ms at rank 95% 2000.0
burst 5 in 2s max serialized service in ms at rank 95% 400.0
burst 20 in 2s max serialized service in ms at rank 95% 105.26
burst 100 in 2s max serialized service in ms at rank 95% 21.05
```

The permission model combined nine binary conditions (account, session, membership, policy, MFA, role, project, approval and explicit denial) with two three-state grants (absent, active, expired). It compared alternative policy interpretations. The funnel example uses nested groups. The ledger comparison counts are upper-bound cumulative comparisons if each release scans every previously approved one.

```text
authorization states, different due to expiry/deny 4608 2 5
release final alone True all False after mid False omit mid True
three group source floor 10 direct counts 50 48 inferred 2
ledger histories 10 upper pair tests without index for n releases 45
ledger histories 100 upper pair tests without index for n releases 4950
ledger histories 1000 upper pair tests without index for n releases 499500
ledger histories 10000 upper pair tests without index for n releases 49995000
```

The retry model combined cancellation, expired first lease, revoked authority, competing version and verification failure with four interruption positions. Up to three delivery attempts either preserved v1, retained competing v2, or activated v3 once. It does not model partial durability or true database outages. The UI experiment completed three requests for Q, V, Q in each possible order. It records the last response chosen, not actual browser behavior.

```text
publication retries 128 {'v3': 8, 'v1': 56, 'v2': 64}
100 simultaneous queries, serialized gate ms 1 p95 gate response ms 95 max throughput per second 1000.0
100 simultaneous queries, serialized gate ms 5 p95 gate response ms 475 max throughput per second 200.0
100 simultaneous queries, serialized gate ms 10 p95 gate response ms 950 max throughput per second 100.0
100 simultaneous queries, serialized gate ms 25 p95 gate response ms 2375 max throughput per second 40.0
100 simultaneous queries, serialized gate ms 50 p95 gate response ms 4750 max throughput per second 20.0
wrong response after 6 orderings {'unguarded': 4, 'definition only': 3, 'latest run': 0}
same count True same set False
```

## C · Parser, decimal and display controls

The Python standard CSV reader in strict mode processed short, nonclinical strings containing multiline quoting, an unmatched quote, header collision after case normalization, a wide row and repeated rows. Width and header checks are separate from CSV parsing. The timestamp probe exercised an offset crossing midnight, an impossible date and an invalid clock time. Decimal probes compared full precision against premature two-place rounding.

The motion table covers six Boolean inputs (visibility, WebGL availability, reduced motion, pause, drag and explicit play). Poster and suspension take precedence, manual inspection is allowed, and explicit pause blocks autonomous movement. This is a proposed priority model. No rendering or interaction was measured. Route strings were extracted from the two interface documents for manual review.

```text
logical 2 physical 3 dup header False width True dup records 0
reject unexpected end of data
logical 1 physical 1 dup header True width True dup records 0
logical 1 physical 1 dup header False width False dup records 0
logical 2 physical 2 dup header False width True dup records 1
written vs UTC 2020-05-12 2020-05-13
bad date
bad date
decimal vs rounding [('5.70', False, False), ('5.7001', True, False), ('5.71', True, True), ('NaN', False, False), ('Infinity', False, False), ('-Infinity', False, False)]
product of 5 dx,20 med,100 lab 10000
motion Counter({'poster': 32, 'suspend': 16, 'manual': 8, 'still': 5, 'autonomous': 3})
asset bytes {'home.png': 1861679, 'landing.png': 1754369, 'research-dark.png': 1152729, 'research-light.png': 1279558}
logical section names
02-experience ['/how-it-works', '/home', '/datasets', '/quality', '/research', '/runs', '/reports', '/login', '/signup', '/verify', '/recover', '/invitations/accept', '/datasets/import', '/datasets/{id}', '/runs/{id}', '/research/{id}', '/reports/{id}', '/account', '/settings/workspace']
12-interfaces ['/api/v1', '/auth/signup', '/auth/login', '/auth/verify', '/auth/recover', '/auth/logout', '/workspaces', '/workspaces/{id}/invitations', '/uploads', '/uploads/{id}/complete', '/datasets', '/datasets/{id}/versions', '/datasets/{id}/capabilities', '/runs/{id}', '/runs/{id}/quality', '/runs/{id}/cancel', '/runs/{id}/retry', '/snapshots/{id}/publish', '/concepts', '/research/validate', '/research/explain', '/research', '/research/{id}/versions', '/query/count', '/research/{id}/execute', '/executions/{id}/result', '/executions/{id}/verify', '/executions/{id}/report', '/executions/{id}/reproducibility']
```

## D · Throughput proxy, raw timings

Windows 11, Python 3.12.0, Polars 1.41.2, NumPy 2.4.6, 12 logical processors reported, four Polars threads. The test process lacked a machine name in `platform.machine()` and Polars raised `unknown feature flag: 'sse3'`. After `sysconfig.get_platform()` identified win-amd64, setting the process-local architecture to AMD64 restored import with normal library CPU validation. The installation and global environment remained untouched.

For each fresh process initialize NumPy default_rng with seed 4007. Use random int32 keys on 3,539 entities, 35,874 category rows, 371,210 anchor rows and 1,480,409 observation-like numeric tuples. Integer domains in call order are entity eligibility cutoff [0,10000), category key and selector [0,25), anchor key, day [0,10000) and selector [0,80), measurement key, day [0,10000), value [0,1000) and selector [0,150). All keys sample [0,3539). In the concentrated variant replace the first floor(n/5) keys of each related array with fresh draws in [0,40) immediately after drawing that array. This consumes additional random numbers. Comparisons between distributions are indicative only.

Select zero-valued category, anchor and measurement selectors. Require an eligibility cutoff at or before the earliest matching anchor, a later measurement and value above 570. Narrow execution uses a semi-join, early category and value filters, per-key minimum anchor, projection and distinct keys. The eager baseline joins already-filtered category and anchor records to a wide measurement table before reducing to matching measurements. A Python set calculation on the same arrays cross-checked both. This proxy does not implement birthday or real laboratory semantics. Unfiltered join size is the sum of products of per-key frequencies, never a materialized table.

Each uniform trial alternated query order, one initial and 40 warm calls per shape. Each concentrated trial ran the narrow query only to bound resources. The three uniform processes and three concentrated processes made 369 total measured calls, each agreeing with its own reference. The first line of machine statistics reports runtime versions, CPU count, worker count and available memory in GiB. Array size and process working set are different metrics. The local machine was not isolated from background load.

### Uniform

```text
win-amd64
AMD64
3.12.0 Windows 11 1.41.2 2.4.6 12 4 1.4
base 51.9
arrays MiB 81.4 27.138107299804688
unfiltered join size 1574081241
narrow first ms 23.37 rss MiB 98.2
wide first ms 50.3 rss MiB 129.3
narrow nearest-rank p50/p95/p99 2.661 3.268 3.897
wide nearest-rank p50/p95/p99 25.703 38.126 43.003
final rss MiB 192.7 peak MiB 202.1 runs agree 82
```

```text
win-amd64
AMD64
3.12.0 Windows 11 1.41.2 2.4.6 12 4 1.4
base 51.8
arrays MiB 81.2 27.138107299804688
unfiltered join size 1574081241
narrow first ms 4.33 rss MiB 98.1
wide first ms 44.44 rss MiB 133.0
narrow nearest-rank p50/p95/p99 2.658 3.223 4.02
wide nearest-rank p50/p95/p99 26.874 40.448 43.682
final rss MiB 199.0 peak MiB 217.8 runs agree 82
```

```text
win-amd64
AMD64
3.12.0 Windows 11 1.41.2 2.4.6 12 4 1.4
base 51.8
arrays MiB 81.2 27.138107299804688
unfiltered join size 1574081241
narrow first ms 5.77 rss MiB 98.4
wide first ms 55.91 rss MiB 130.6
narrow nearest-rank p50/p95/p99 2.561 4.071 4.924
wide nearest-rank p50/p95/p99 27.829 40.088 43.857
final rss MiB 184.8 peak MiB 215.1 runs agree 82
```

### Concentrated

```text
win-amd64
AMD64
3.12.0 Windows 11 1.41.2 2.4.6 12 4 1.2
base 51.8
arrays MiB 81.6 27.138107299804688
unfiltered join size 113702738623
narrow first ms 4.25 rss MiB 98.3
narrow nearest-rank p50/p95/p99 2.495 3.194 3.912
final rss MiB 101.6 peak MiB 105.8 runs agree 41
```

```text
win-amd64
AMD64
3.12.0 Windows 11 1.41.2 2.4.6 12 4 1.5
base 51.7
arrays MiB 81.4 27.138107299804688
unfiltered join size 113702738623
narrow first ms 6.22 rss MiB 98.0
narrow nearest-rank p50/p95/p99 2.863 3.673 3.777
final rss MiB 101.4 peak MiB 105.8 runs agree 41
```

```text
win-amd64
AMD64
3.12.0 Windows 11 1.41.2 2.4.6 12 4 1.4
base 51.9
arrays MiB 81.6 27.138107299804688
unfiltered join size 113702738623
narrow first ms 6.49 rss MiB 98.3
narrow nearest-rank p50/p95/p99 4.802 5.995 6.304
final rss MiB 101.4 peak MiB 105.9 runs agree 41
```

No results here cover actual file decoding at scale, PostgreSQL, authentication, malware inspection, persistent logs, concurrency, network latency or a deployed website. The experiments were ephemeral. This document preserves the inputs, method and observations without adding implementation scripts.
