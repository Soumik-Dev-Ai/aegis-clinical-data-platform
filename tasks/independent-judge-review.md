# Aegis independent hackathon review

**Verdict on the working checkout — 62/100. Hold submission.** The full unmodified export reaches a review hold. It produces no research snapshot. A separate aggregate calculation supports 66 qualifying people, but the current submission cannot reproduce that answer through the default pipeline. This is an independent assessment, not an official Dumroo score.

Reviewed against the organizer's two-page Dumroo Hackathon 2026 Problem 3 PDF supplied on drive G. The five scoring weights below are from page 2. The sub-scores are my judgment. Date shifting and an original feature are tie-breakers without additional points. Combined-query risk needs a written explanation. The brief does not require cloud deployment, live AI services or a production clinical certification.

## Scoring rationale

| Category | Score | Why |
|---|---:|---|
| Correctness | 11/25 | 5/5 for ingesting and reconciling all four files, 2/6 for normalization breadth, 4/6 for query semantics and smaller-input behavior, 0/8 for actual full-input answer delivery. |
| Privacy and safety | 21/25 | 7/8 for scoped pseudonyms and aggregate output, 5/5 for the small-count floor, 6/6 for inspection and bad-input behavior, 3/6 for combined-query reasoning and proof of authorization across channels. Written reasoning earns credit. Avoid overstating implemented protections. |
| Code quality | 13/20 | 6/7 for tests and automated build, 5/6 for separation of concerns and traceability, 2/7 for repeatable setup, packaging and resource qualification. The one-command judge path is blocked. |
| Original thinking | 12/15 | Private membership comparison, independently traceable row dispositions and separation of research execution from permission to disclose are useful choices. The design has more evidence on fixtures than on the original export. |
| Demo and explanation | 5/15 | 3/5 for method and limitations, 2/4 for AI-use history, 0/6 for an evidenced final recording of the official question and bad inputs. I found a guide and motion capture, but no complete judge-facing demo or consolidated one-page submission in the reviewed materials. |

I would credit the engineering work but would not shortlist this build based on what I can run. A judge treating the working command as a mandatory eligibility condition could stop evaluating sooner.

## Fresh full-input verification

The four files in the owner-designated folder totaled 340,933,852 bytes. They were read only. The current local CLI entry function was called with ordinary and challenge profiles in an isolated database. With no separately supplied terminology approval, ordinary exited 1 with `terminology_approval_required`. Challenge exited 2 with `certification_unavailable`. The optional profile refusal is an honest limitation. The ordinary failure blocks the required one-command journey.

I separately used an authenticated Django test client with a test session and an isolated local SQLite database. The normal authenticated upload endpoints accepted 43 parts under the coherent CSV profile. The actual worker invoked network-isolated ClamAV 1.5.5/28223 under sandbox-v1. The verdict was clear, and source digests matched the scan. This exercise tested the service boundary and worker, not a full-data browser or hosted PostgreSQL run.

| File | Input | Accepted | Rejected | Duplicate | Held |
|---|---:|---:|---:|---:|---:|
| Patients | 3,539 | 3,539 | 0 | 0 | 0 |
| Conditions | 35,874 | 35,874 | 0 | 0 | 0 |
| Medications | 371,210 | 371,140 | 0 | 0 | 70 |
| Observations | 1,480,409 | 31,233 | 1,447,927 | 1,249 | 0 |
| **Total** | **1,891,032** | **441,786** | **1,447,927** | **1,249** | **70** |

The private ledger attributed every rejection to OBS-UNSUPPORTED, every duplicate to DUP-001 and each hold to DT-003. The 70 medication stops precede their starts by calendar date. None corresponded to the source metformin product. The worker returned `review_required`. Publication returned HTTP 409 `candidate_unavailable` with zero snapshots. The [earlier report](../doc/29-core-e2e-report.md) explicitly describes a clean derived candidate in its successful publication run. Its result cannot establish acceptance of the unmodified source.

### Independent reference and limitations

After the scanner cleared the files, an independent in-memory CSV pass verified their digests and logical totals. It used source ID joins privately, found no orphan patient references and saw 161 medication codes and 155 observation codes. A source-specific check of metformin and Glucophage labels agreed with RxNorm 860975 in this export. This is a cross-check for these files only. It does not establish the completeness of a general vocabulary. A different export may contain other products or combinations.

The independent calculation found 382 distinct patients with diagnosis 44054006 at any recorded date, 215 with the observed metformin product and 31,234 HbA1c records in percent. It selected the earliest prescription before checking age, applied the age threshold on that date and required the same LOINC 4548-4 observation to be strictly above 5.7% on a later written day. The intersection contained **66 distinct people**. These are reference measurements only. No production result or full-source comparison between two published member sets was possible.

### Timings

| Measurement | Seconds |
|---|---:|
| Hash, reserve and transfer through local test client | 4.235 |
| Assembly | 2.407 |
| Live inspection | 252.296 |
| Processing | 152.188 |
| Total until review hold | 411.172 |
| Separate independent CSV calculation, excluding digest checks | 9.79 |

Some regression workloads overlapped this run. It is one observation, not a percentile, throughput commitment or full query time. The independent pass does less work than ingestion. Do not use the ratio as a claimed speedup. About 61% of elapsed time went to inspection and 37% to processing. Instrument scan, parsing, inventory, ledger writes, evaluation and locks separately. Avoid repeated ingestion when immutable content and all relevant policy, approval and freshness requirements still match. Do not skip required inspection or audit recording.

## Reproducibility and edge checks

- Local verification passed Ruff, Django checks, migration consistency, 33 Django tests and 38 processing tests. Three Django and three processing tests skipped in the default profile. The 105,000-observation stress case measured 0.518 s parsing and 5.772 s normalization. Deployment checks warned about HSTS subdomains and preload. Decide these against the actual domain.
- A separate disposable PostgreSQL 18 cluster passed 35 of the same 36 Django tests, including restricted-role testing and the Edge journey. The browser test uses fixture data, injected inspection and a pinned test vocabulary. It does not establish a full-source browser run under restricted production identities. The remaining Django scanner case passed separately with real Docker. All three live processing scanner tests passed separately. Across these runs 36 Django, 41 processing and 67 frontend test cases passed, counting each case once. This is distinct from the acceptance register.
- Both TypeScript checks and a fresh production build passed. The main bundle was 76.07 kB gzip. The lazy scene was 520.15 kB raw, 133.06 kB gzip. Canvas warnings in simulated tests do not prove real graphics behavior or accessibility.
- On an isolated different folder with spaces, I derived twelve qualifying people from the cleared export and assigned different test IDs. I used a test-only pin of the built-in vocabulary, matching the project's fixture approach. This is not an independently reviewed production package. The live-scanned folder CLI returned 12 with dual verification. Diagnosis-only, drug-only and lab-only variants each returned 12. A nonmatching high lab threshold was suppressed. Five executions reused one snapshot. The first run took 31.266 s and subsequent runs took 0.55–0.97 s on the tiny folder.
- A second disposable variant introduced a wrong unit, an impossible date, an unknown patient reference and a repeated observation. The actual worker held the wrong unit (OBS-003), rejected the date (DT-001), rejected the reference (REF-001) and recorded the duplicate (DUP-001). The job required review and published nothing. Original files were unchanged.
- The disclosure helper refused 0 through 9 and accepted 10 with empty history. It blocked a nested 50 after 54. For the documented 41 and two disjoint twenties, the optional-cell helper correctly omitted one subset. A separate synthetic set-level check of the pairwise predicate accepted all six sequential orderings. The normal [release function](../backend/aegis/disclosure.py#L138) takes the pairwise path when no related cells are supplied. This finding is at the policy-function level. I did not demonstrate extraction through a deployed API. The written mitigation should cover all prior cells, complements and audiences, atomic checks, quotas and withholding when relationships are uncertain.
- The [acceptance register](acceptance.md) currently has 30 rows marked Passed and 40 Unexecuted. Its opening summary is older than its rows. The existing Aegis-Core-integrated.zip ends at migration 0008 while the checkout has 0010. Of files present in that ZIP, 31 backend/frontend files differ. Do not submit it as the current build.

## Recommended fixes, ordered by judging value

1. **Prove the evaluator's command.** Ship an independently reviewed, redistributable terminology release or reproducible approved provisioning step, including provenance, supported aliases, negative and combination products, units and digests. Keep the draft test-only. A digest verifies bytes, not clinical approval. Provide a root quickstart with a tested single command accepting a folder with spaces. Verify on an empty installation without hidden local configuration.
2. **Resolve invalid intervals explicitly.** Separate unusable optional STOP from missing or invalid START and other severe temporal errors. Seek a reviewed rule that preserves trustworthy START evidence and flags invalid STOP, or quarantines the affected event with a recorded reason. Keep unresolved evidence that could change first exposure blocking the affected question. Do not edit the original files or manually clear ledger holds. Rerun from unchanged input with the new versioned rule.
3. **Make the dataset broadly queryable.** The default run rejected 97.81% of observations as unsupported. Inventory test types and units, add reviewed numeric and categorical mappings, preserve original code and canonical generic ingredient relationships privately, document coverage and give operators a reason-by-rule summary. Verify an unanticipated diagnosis, drug and non-HbA1c lab query on a second compatible export.
4. **Retest the full chain.** Require one command, accepted snapshot, independently checked membership, authorized aggregate, small-count withholding, report and repeatable second-folder behavior. Measure cold and warm runtime. Never embed 66 as a return value. Recheck the full source in the built browser and restricted PostgreSQL service configuration.
5. **Finish submission artifacts.** Rebuild the source-only archive from an explicit allowlist. Exclude the dataset, private records, credentials, local state, test DBs and obsolete packages. Unpack into a new directory and rehearse. Record a short demo that shows the real result, three bad inputs, refusal below ten and one changed question. Label edited waiting time. Supply one page with the architecture, assumptions, omissions, limits, MITRE attribution and actual AI corrections. A useful example is correcting the earlier claim of full success after discovering the derived candidate.
6. **Rehearse the 15-minute final.** Explain first prescription before age filtering, demonstrate a different lab threshold or time window, trace a rejection to the ledger and show why equal-sized but different member sets fail verification. Leave optional date shifting until the primary path is reproducible.

This review changed no application logic or source CSVs. It is internal assessment material, not a submission artifact.
