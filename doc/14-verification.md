# Verification and performance plan

> The [active test register](../tasks/acceptance.md) assigns T01–T26, the 70 inherited Core cases, eight additional original cases and Q04–Q15. Keep Q16 deferred. Record actual runs in the [journal](../tasks/journal.md), including missing coverage.

[Documentation index](README.md) · [Challenge reasoning](11-research.md) · [Demo guide](15-demo.md)

**Evidence status.** The cases below are acceptance criteria. They have not been run against an implemented clinical platform. No actual clinical count or benchmark is reported. Use only permitted synthetic source material and approved test variations. Isolate malformed inputs from the original source. Keep clinical fixtures out of published artifacts.

## Test design

Use small, independently reasoned boundary cases to establish expected membership, run the import against another compatible folder and compare protected sets on the authorized full source. Record build, ruleset, environment, fixture provenance, expected result, actual result, pass/fail and sanitized evidence. An isolated test harness may compare private memberships internally. The public API still suppresses small test groups.

### Import and integrity

| ID | Stimulus | Expected behavior |
|---|---|---|
| I01 | Folder with spaces, renamed parent and different patient IDs | Single-command entry succeeds without fixed IDs or counts |
| I02 | Missing file or duplicate required role | Block with safe reason, preserve previous snapshot |
| I03 | Reordered columns, BOM, quoted comma, multiline field | Map by approved header and account for logical records |
| I04 | Truncated quoted field with ambiguous boundaries | Incomplete import, no invented skip count |
| I05 | Impossible date and blank optional STOP | Reject impossible date, preserve valid null |
| I06 | Unknown PATIENT reference | Reject event with parent reason, no published orphan |
| I07 | Duplicate exact event and distinct same-day event | Remove one exact copy, retain distinct evidence |
| I08 | Conflicting identities under one source key | Hold identity and dependent rows for review |
| I09 | Incompatible HbA1c unit, invalid numeric result or non-finite number | Exclude the measurement, record the reason and block an answer if that evidence could alter membership |
| I10 | Verified unit synonym and approved categorical result | Canonicalize numeric unit, preserve approved category |
| I11 | Reordered rows or retried job | Same normalized research population, no duplicated publication |
| I12 | Failure during activation | Previous snapshot remains queryable, candidate never partially visible |
| I13 | Two findings on one record | Count one outcome, retain both findings |
| I14 | Changed mapping on same source | New run and snapshot identity, parent source unchanged |

### Eligibility and research logic

| ID | Boundary | Expected outcome assuming other criteria hold |
|---|---|---|
| R01 | Exact 18th birthday / day before | Include / exclude |
| R02 | First prescription at 17, second at 19 | Exclude |
| R03 | Diagnosis after exposure | Include |
| R04 | Similar description with another diagnosis code | Exclude from exact code match |
| R05 | 5.70% / 5.71% | Exclude / include |
| R06 | Same day later clock time / following day | Exclude / include |
| R07 | Offset timestamp would cross day if converted to UTC | Use written day |
| R08 | Earlier high test and later low test | Exclude, predicates must hold on one observation |
| R09 | Repeated qualifying tests and diagnoses | One person |
| R10 | Combination prescription with a verified metformin ingredient | Consider for earliest exposure |
| R11 | Unresolved earlier treatment date | Withhold affected verification, no silent substitution |
| R12 | Day 0, 1, 90 and 91 in a days 1–90 query | Exclude, include, include, exclude |
| R13 | Leap-day birth and both adjacent anniversary dates | Match declared convention before and after shifting |
| R14 | Equal counts, different protected sets | Verification fails |
| R15 | Different versions with identical clinical question | Independent executions with correct pinned snapshot |
| R16 | No relevant measurements versus missing test capability | Complete classifiable data with no matches gives a private zero and 200 suppressed. Missing capability gives 422 evidence_unavailable. Unsupported semantics give 422 invalid or unsupported. Apply authorization first. |

### Privacy, access and sandbox

| ID | Scenario | Expected behavior |
|---|---|---|
| P01 | Actual sizes 0 through 9 | Same withheld shape, no recoverable number |
| P02 | 10 under floors 10 and 20 | Pass first minimum only, still evaluate other disclosure rules |
| P03 | Related counts isolating one person or revealing a hidden table cell | Suppress unsafe information, including derived labels and chart geometry |
| P04 | Two simultaneous related releases | Consistent serialized decision and history |
| P05 | Query through CLI, chart, report, cache and API | Same applicable privacy decision |
| P06 | Reused source identity across files, versions and unrelated scopes | Stable within lineage, separated elsewhere |
| P07 | Shift every retained date including optional ends | Same per-person offset, order, intervals, nulls, eligible sets and event ages |
| P08 | Unexpected identifying column, source values in parser error | No protected or logged identifying payload |
| P09 | Revoked user revisits cached report or pending job | No release after revocation |
| P10 | Tenant switch using same database connection, cache and worker pool | No previous workspace records or capabilities |
| P11 | Expired invite, MFA missing or final owner leaving | Reject invalid transition and preserve ownership |
| P12 | Paused scanner, stale signatures or unsupported archive | Hold or block. No automatic clearance. |
| P13 | Controlled scanner signal or mismatched inspected version | Block exact import, no unsafe promotion |
| P14 | Over-limit archive or malformed structure | Terminate safely, bounded cleanup, other tenants unaffected |
| P15 | Instruction-like text in filename or description | Data stays inert, untrusted fields excluded from model context |
| P16 | Formula-like text in exportable metadata | Reject or safely encode, no executable cell |
| P17 | Arbitrary SQL, patient ID search, unsupported operator | Refuse before analytical execution |
| P18 | Missing disclosure history or stale restore | Withhold affected release until consistent |

### Experience and motion

| ID | Scenario | Expected behavior |
|---|---|---|
| U01 | Get started, How it works, Home cards, header links and Back | Correct destination, guide is a separate URL, five matching card routes |
| U02 | Visitor, member, owner and sign-out | Correct controls and account menu on every page, no stale private view |
| U03 | Type quickly, erase, use keyboard and delay a search response | Current results win, explicit commit, stable focus and no automatic substitution |
| U04 | Edit criteria after an approved run | Old result clearly outdated, no mismatched export |
| U05 | Leave landing page untouched for several target intervals | Direction and speed evolve smoothly with no input. Shape never intrudes on copy or controls. |
| U06 | Redirect by drag, release, pause, adjust manually, reset | Resumes drift after a normal release. Explicit pause wins. |
| U07 | Reduced motion, hidden tab, graphics loss | No forced motion, rendering suspends offscreen, fallback usable |
| U08 | 320–1440 px, zoom, keyboard, screen reader and both themes | All tasks reachable, controlled overflow, chart equivalents, visible focus |
| U09 | Slow network, empty account and server errors | Stable skeletons, truthful state, helpful retry and no invented progress |
| U10 | Theme change and route transitions | Preference preserved, no page jump or leaked rendering loops |

## Invariants when the exact answer is unknown

On a fixed snapshot with unchanged availability and other predicates, a stricter lower threshold cannot increase an existence-based cohort. Increasing the minimum age cannot increase membership. Widening an existence window cannot remove matches. Adding an AND criterion cannot add matches. Reordering input or adding exact duplicates must not change the unique count. Test inside the private boundary and do not infer hidden counts from differences in public responses.

## Performance targets and measurement

| Workload | Proposed target or measurement |
|---|---|
| Diagnosis-only or medication-only | p95 below 500 ms |
| Lab threshold | p95 below 1 second |
| Challenge primary calculation | p95 below 2 seconds, independent verification timed separately |
| Other bounded combined queries | p95 below 3 seconds for agreed representative cases |
| Cached authorized retrieval | p95 below 300 ms including current authorization and disclosure checks |
| Website field metrics | 75th percentile LCP ≤ 2.5 s, INP ≤ 200 ms, CLS ≤ 0.1 by device class |
| Motion | Aim for 60 fps on typical desktop, 30–60 fps on constrained mobile, measure frame times and input stalls |
| Pipeline | Measure elapsed time, rows/sec by stage, memory, disk, queue delay, retry behavior and full reconciliation |

For each test identify CPU, memory, OS, browser, network, input manifest, rule version, build, concurrency, repetitions and sample duration. Collect cold and warm p50, p95 and p99 separately. Test representative devices and up to 100 simulated authenticated users as a capacity experiment, not a supported-capacity claim. Include competing imports and a small query alongside a large one. Separate queue time, computation, verification and release time. Report failures and saturation, not just successful samples.

A performance improvement is acceptable only when correctness, current authorization, disclosure behavior and retained history remain equivalent. Lab performance cannot substitute for real field data. [Web Vitals thresholds](https://web.dev/articles/defining-core-web-vitals-thresholds).

## Acceptance cases from the design review

The [resolution register](19-resolutions.md) maps these 17 additional cases to decision IDs. The original 58 cases remain in scope, including the clarified R16. These 75 cases describe expected behavior. No integrated result is recorded here. G identifiers denote acceptance cases, while DEC identifiers refer to the architecture register.

| ID | Scenario | Required observation |
|---|---|---|
| G01 | Create an organization with MFA. Request guests before verification, appeal a denial, remove the verified domain. Try an expired team grant alongside a valid direct grant, then an explicit deny. | Limited internal use only until approval. Different appeal reviewer. Suspend dependent privileges after loss of evidence. The direct grant survives expiry of a different path. Explicit deny wins. |
| G02 | Redeem a ticket twice, try at 60 seconds, revoke before opening, in queue and midstream. | One atomic redemption before expiry. No queued delivery after revocation. Terminate before the next chunk. A copied URL alone grants no access. |
| G03 | Reorder canonical headers with BOM, map DOB in assisted mode, supply DOB and BIRTHDATE together, omit UNITS and replay a stale header fingerprint. | Strict names pass independent of order. Confirm the supported alias. Block ambiguous and missing fields. Require renewed validation of a changed profile. |
| G04 | Interrupt a transfer, corrupt one part, repeat completion, change the assembled digest, expire the session and deliver a late part. | Reuse verified parts only. One inspection job for a successful manifest. Bad final digest blocks it. Expired owner sees 410. No late promotion. Verify cleanup. |
| G05 | Two identical missing-START rows, a third distinct row, ledger 1/1/3, changed rules on the same source. | First rejected, second linked to first. Retain uncertainty. Reject missing ordinal 2. New rules produce a distinct run with independent approval and no old badge. |
| G06 | Unlinked events rise from 0/200 to 2/200. Change baseline rules or use only 99 assessed rows. | Exactly one percentage point triggers review even below the absolute ceiling. No delta for incompatible or small samples. Absolute checks remain active. |
| G07 | Test each independent ceiling exactly and one unit over in isolation. Also exercise overlapping limits end to end. Simulate a scanner skip, resource exhaustion and unavailable scanner. | No limit rejection at equality. Deterministic excess blocks the manifest. Incomplete checks stay quarantined. Record peak resources and verify cleanup, including after restart. |
| G08 | First import with 5 unresolved mappings per 100, another with 4 per 100 and one critical ambiguity, and a file growing from 200 to 300 rows. | First and third require review. The second still blocks affected certification. Only explained drift can be accepted. Preserve every disposition. |
| G09 | Repeat a trusted lineage, rotate wrapping key, change linkage secret, simulate a recycled ID, lost key and incomplete history restore. | Stable linkage on rewrap. Verified one-to-one migration on secret change. No guessed joins, silent history reset or sensitive release when continuity is uncertain. |
| G10 | Test 110/54/50 with and without prior 54, two disjoint twenties within 41, and two simultaneous releases. Inspect every [output channel](10-privacy.md). | Prioritize safe final 50 on empty history, omit 54. Prior 54 blocks 50. Prevent disclosure of remainder one. Concurrent commits agree with one serial order. No hidden data. |
| G11 | Check the reviewed single, extended, combination and negative products, inconsistent 314076 label, unknown product and first combination before refill. | Correct ingredient membership. Count one event per prescription. Conflict or unknown stays unresolved. Earliest combination sets index. |
| G12 | Mark 999 of 1,000 critical rows resolved with one unknown distinct binding. Change a signed dictionary entry. | Neither rounded coverage nor an old signature certifies the new set. Show both restricted denominators. Reapprove and replay on changed digest. |
| G13 | A structurally complete ordinary import lacks an essential age fact but supports an unrelated diagnosis count. Repeat as a challenge import. | Ordinary activation permits only unaffected work. Challenge activation remains blocked. A verified count of nine may activate but must be withheld. |
| G14 | Try a researcher read of a staged candidate. Change its digest or cancel after verification and before switching the pointer. | No early access, report or public cache entry. Only an authorized, current attestation allows activation. Prior pointer survives all failures. |
| G15 | Reject a potentially earlier prescription, then observe an adult refill. Compare a complete domain with no matching tests, missing evidence and a forbidden viewer. | No substitution of refill. Distinguish 422 unavailable, 200 suppressed and access denial before revealing readiness. Exercise R16 through both interfaces. |
| G16 | Estimate 750 and 751 ms with a free slot, force a one-second handoff, retry the same key, lose a worker lease and send Q → V → Q in all six reply orders. | First eligible for interactive execution, second queued. Missing or stale timing samples also queue. One execution owner and result per request. Stale worker cannot commit. Only the latest Q enables a permitted export. |
| G17 | Reuse private evidence, tighten floor from 10 to 20 for a result of 15, change history, remove membership and switch workspace. | Fresh release check withholds 15 at the higher floor. Updated history is enforced. No response from the revoked scope and no cross-workspace cache reuse. |

### Additional boundary evidence

- Expand R05 to 5.7000, 5.7001, the maximum supported scale and a nineteenth fractional digit. Verify identical CSV, decimal, reference and API decisions with no rounding. Reject unsupported precision.
- Expand P07 with birth 1990-01-01 and index 2008-01-01. A 90-day shift gives 1990-04-01 and 2008-03-31. Eligibility remains 18 on the original event. Preserve same-day and offset timestamp cases.
- Exercise invite acceptance versus revocation, simultaneous last-owner departures, cancel versus completion, stale policy edits and polling after membership loss. Check the [documented response order](12-interfaces.md) and durable state, including a replay after restart.
- Compare the narrow and wide query shapes using permitted inputs, equal key types, identical authorization and output sets. Inspect database plans, rows processed, peak working memory, temporary disk and p95 under skew. Do not materialize an unbounded join for comparison.
- Measure 1, 10 and 100 simultaneous requests both sharing one disclosure history and in independent scopes. A serialized 25 ms decision would place completion 95 at 2,375 ms for a simultaneous burst of 100. This arithmetic illustrates lock contention. Record actual wait and commit times separately.

For each case retain a restricted reference to the exact input, expected outcome, actual result, policy, build, environment, reviewer and date. Use **unexecuted**, **passed**, **failed** or **blocked**. Missing evidence is never a pass.

## Supplemental quality and AI cases

[Q01–Q16 and required observations](28-ai-quality.md) are a separate design suite. Preserve the 75 historical cases and existing future checks. C1 and C3 own deterministic Q01–Q03. A2 owns role, safety, routing, delivery and usability Q04–Q15. Repeat Q15 in A3 to prove the absence of AI impact explanation. F1 alone owns Q16. Record each case as pending until tied to a build, environment and observed outcome. Report test doubles and authorized live-provider results separately.
