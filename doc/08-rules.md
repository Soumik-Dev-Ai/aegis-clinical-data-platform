# Validation, normalization and row accountability

> Apply [evidence sufficiency](30-clinical-questions.md#evidence-sufficiency) to DT-003, OBS-UNSUPPORTED and related findings. Narrow a hold only after reviewing and testing the versioned rule. Preserve the original finding and never fill missing clinical facts.

[Documentation index](README.md) · [Import](07-ingestion.md) · [Research](11-research.md)

## Decision policy

A fatal structural error blocks processing. A rejected record has a final reason. Quarantine holds ambiguous evidence for review. A warning preserves plausible information while flagging uncertainty. An informational action records a deterministic transformation. Define rule ID, version, affected field, severity, predicate, action, explanation, test and count for each rule.

The catalog below specifies intended behavior. Exact source vocabulary and the counts per rule remain unmeasured. Never infer that an untested mapping provides complete clinical coverage.

## Rule catalog

| Rule | Trigger | Action and reasoning |
|---|---|---|
| SCH-001 | Missing role, duplicate file role, missing required meaning or colliding headers | Block. There is no safe default mapping. |
| SCH-002 | Unreadable encoding or broken quotes with unknown logical record boundaries | Block and mark reconciliation incomplete. |
| SCH-003 | Extra column | Exclude from the protected schema. Report only a sanitized category. Review unexpected sensitive content. |
| DUP-001 | Fully equivalent original row in the same file version | Evaluate the first occurrence, link later exact copies to its ordinal and count each once, even when the first is invalid. |
| DUP-002 | Same patient and calendar day with different source event, encounter or time | Keep distinct events and flag only if suspicious. |
| PAT-001 | Missing patient identifier | Reject. Never synthesize an identity to force a join. |
| PAT-002 | Missing or invalid birth date | Quarantine in the challenge profile. If unresolved, exclude with reason and disclose eligibility limitations. |
| PAT-003 | Inconsistent source rows sharing an ID | Hold the conflicting identity and linked events. Resolve by corrected source or documented exclusion. |
| REF-001 | Event has no accepted patient in this version | Reject orphan, distinguish missing, rejected and conflicted parents. |
| DT-001 | Impossible required event date or malformed timestamp | Reject. Do not silently coerce to null or today's date. |
| DT-002 | Blank optional stop/death field | Preserve null. Absence provides no end date. |
| DT-003 | Nonblank invalid stop, reversed interval or event before birth | Quarantine for review. Do not exchange endpoints. |
| CON-001 | Condition code missing or incompatible with required coding system | Reject unusable record or hold ambiguous mapping. Never promote a free-text guess. |
| MED-001 | Missing START | Reject event and flag potentially unknowable first exposure for review. |
| MED-002 | Drug code and trusted ingredient mapping disagree | Hold for mapping review. Preserve evidence of uncertainty about first exposure. |
| MED-003 | Known formulation or combination | Map to verified generic ingredient links. Record formulation and strength only where validated and needed. |
| OBS-001 | Missing test code | Reject. A value alone does not identify the test. |
| OBS-002 | Numeric test value blank, invalid, infinite or nonnumeric | Reject unusable numeric result. Keep legitimate approved categorical results separate. |
| OBS-003 | Missing required unit or incompatible unit | Hold or reject with explicit reason. Never relabel a number as a percentage. |
| OBS-004 | Verified compatible alias or conversion | Apply versioned canonical unit rule. Record conversion and precision policy. |
| OBS-005 | Unusual but possible measurement | Flag, preserve and investigate. Do not trim solely to improve the score. |
| PRIV-001 | Unexpected identifying field in protected output | Block publication and investigate the schema boundary. |
| QA-001 | Accounting discrepancy, orphan in protected tables, or failed invariant | Block publication until resolved and verified. |

### Implementation semantics

- Parse CSV using actual quote and multiline rules. A logical record can span several physical lines. Preserve a stable ordinal before any parallel filtering. Do not configure silent malformed-row skipping or ragged-field truncation.
- Read codes as strings. Normalize whitespace according to column rules. Do not conflate two distinct IDs through case conversion or numeric coercion. Keep the original represented event attributes available for exact duplicate comparison inside the protected processing boundary.
- Validate the complete date or timestamp. Use the written calendar date, including timestamps with offsets. An event written as `2020-05-12T23:45:00-05:00` remains May 12. No UTC roll-forward. Store calendar dates as DATE and serialize as YYYY-MM-DD where permitted.
- Deduplicate before date reduction or identifier stripping. Retain distinct observations when the evidence differs. Do not merge two patients based on demographics.
- A metformin ingredient can appear in several formulations or a combination. Use reviewed code/ingredient mappings and documented supported description rules. Preserve a mapping version and counts for resolved, conflicting and unknown entries. Substring matching alone is insufficient.
- For numeric labs define one approved canonical unit per test code. Normalize known aliases. Only convert with a documented applicable rule, a validated domain and a test. For LOINC 4548-4 the challenge comparison is in %. Keep unsupported evidence out of numeric comparisons. Distinguish a test without an expected unit from a missing required unit.
- Do not invent birth dates, medication starts, diagnoses or results. A valid same-day lab remains in the dataset even when excluded by the question.
- If discarded evidence could move a first exposure date or alter the exact answer, report the ambiguity and withhold certification of that answer until resolved. Never silently count a later prescription as the known first solely because an earlier one failed parsing.

## Disposition ledger

Each parsed record has exactly one primary outcome. Findings are many-to-one. Accepted includes unchanged and normalized records. Quarantine is a temporary state with an accountable final disposition required for publication.

```text
parsed input = accepted + rejected + removed exact duplicates + unresolved
published run requires unresolved = 0 and parsed input = complete input
```

Example with invented row totals only: 100 logical records, 91 accepted, 4 rejected, 3 duplicate removals and 2 pending review reconcile to 100. Publication remains blocked. Resolving both pending rows as accepted yields 93 + 4 + 3 = 100. A single accepted row with three normalization actions still counts once.

Store run, file role, logical ordinal, primary outcome, reason, action, ruleset and optional duplicate-of ordinal. Keep the file fingerprint in restricted metadata. No names, source patient IDs, original row fragments, clinical values or raw parser exceptions in the report. Record issue history across corrections. A rolled-back attempt cannot inflate published metrics.

## Metrics and denominators

| Dimension | Measurement |
|---|---|
| Completeness | Nonblank required field instances / applicable required instances |
| Validity | Records passing the specific rule / records evaluated for it |
| Uniqueness | One minus exact duplicate removals / parsed records |
| Referential integrity | Events linked to accepted patients / events assessed. Published orphan count must be zero. |
| Consistency and chronology | Applicable relationships passing each named consistency or order check / relationships assessed |
| Unit conformity | Eligible numeric observations with verified canonical units / applicable numeric observations |
| Medication coverage | Medication rows with resolved ingredients / medication rows requiring mapping |
| Reconciliation | Unique primary dispositions / known complete source records, with completion flag |
| Privacy readiness | Pass or block for every required check. No weighted score overrides a failure. |

Give each metric a file, run, ruleset and scope. Distinguish source quality from published integrity. Show “not applicable” for a zero denominator. Record the number of distinct records affected by each rule and separate action counts. Do not add overlapping rule counts to infer the number of records rejected. Apply disclosure controls before exposing aggregate diagnostics to researchers.

## Deterministic decisions and replay

**DEC-D07.** The rule engine follows the same order regardless of file chunking or worker count.

1. Validate structure. For each file exclude the header and number every logical data record from 1. A separately checked complete parse must agree on the total N. A blank record with known boundaries gets a rejection reason. Unknown boundaries block reconciliation.
2. Compare every original parsed field, including encounter identifiers, timestamps and extra columns, before trimming, reduction or projection. Compare contents on a fingerprint match. Within one file the lowest ordinal represents equivalent records. Later copies have only the primary disposition DUP-001 and a direct link to that representative.
3. Check all representatives for identity conflicts before resolving references. Quarantine an ambiguous identity and affected links until disposition. Recompute dependent links and evidence when the parent decision changes. A confirmed unusable parent makes the reference a rejection.
4. For other overlapping findings, unresolved review takes priority over rejection, then acceptance with warnings or transformations, then unchanged acceptance. Record all findings. Within a class use the lowest stable rule ID as the primary reason. Evaluate research impact even for excluded records. For two identical rows missing START, the first is rejected under MED-001, the second is DUP-001, and the first-date uncertainty survives both dispositions.
5. Check exact equality of recorded ordinal sets to 1 through N per run and file, one primary disposition per ordinal, valid duplicate links and no unresolved rows before activation. Totals alone cannot detect a missing ordinal replaced by a repeat.

Freeze a ruleset ID and content digest including profiles, predicates, priorities, conversions, precision and terminology references. The data steward proposes changes. An independent reviewer signs boundary fixtures, a replay on authorized retained inputs and the disposition and cohort differences. Any semantic change requires a new processing run and fresh verification. Switch the active pointer only after approval. Preserve the preceding run and invalidate affected caches and badges. Without the required inputs, record replay unavailable and require reimport. Never relabel old results.

### Exact numeric comparison

Parse an optionally signed base-10 string with digits and an optional fractional part using a dot. No exponent, grouping separators, infinity, NaN or implicit float conversion. After trimming outer whitespace and redundant integer leading zeros, allow at most 20 integer and 18 fractional digits, compatible with DECIMAL(38,18). Validate before storage, including after exact unit conversion. Reject unsupported query precision with 422. Hold unrepresentable measurements for review without rounding. Compare 5.7000 as equal to 5.7 and 5.7001 as greater. Transmit thresholds as strings. The [terminology contract](20-terminology.md) governs units.

## Drift and anomaly review

**DEC-D20 and DEC-S12.** Compare against the most recent previously approved ancestor in the same workspace and lineage with matching file role, schema, rules, terminology and metric versions. Pin its identity at review. If incompatible, reprofile retained authorized inputs under the same definitions or declare no baseline. A failed upload cannot become a baseline. Retain absolute checks on first imports.

Use the complete source as the denominator population, including duplicate rows. Attach findings after representative disposition and parent resolution, propagating the representative’s applicable findings to its equivalent copies. Only later copies count toward the duplicate numerator. A record counts once within a metric. Indicators may overlap. Use exact ratios internally. A zero denominator is unavailable. Apply relative change checks only when both denominators reach 100. The following initial review limits are proposals for calibration.

| Metric by file | Numerator / denominator | Absolute hold | Increase from baseline |
|---|---|---|---|
| Required field missingness, per field | Blank applicable field / rows requiring it | ≥5% | ≥3 percentage points |
| Exact duplicates | Later equivalent rows / parsed rows | ≥10% | ≥5 points |
| Unlinked events | Events without accepted parent / all events of this role | ≥2% | ≥1 point |
| Ingredient uncertainty | Unknown or conflicting medication rows / all medication rows | ≥5% | ≥2 points |
| Unit uncertainty by numeric test | Missing or incompatible units / rows requiring that unit | ≥5% | ≥2 points |

Either limit triggers a publication hold. Also hold an empty required file or a change in either direction of at least 50% in total file rows against a baseline with at least 100 rows. Report missing or small baselines as low confidence. Any critical ambiguity still invokes [question sufficiency](11-research.md), even at a single row. Structural, malware and protected integrity failures are unconditional blocks.

For required-field missingness, count a whitespace-only field as blank. A recorded numeric zero is present. Never base a quality denominator on the accepted subset alone.

A data manager investigates provenance, import scope and affected questions. An independent data steward records the comparison, reason and signed acceptance of an explained change or requires a corrected version. Escalate suspected tampering to security. Preserve original evidence and prior active snapshot. Acceptance cannot waive a hard failure. Keep detailed rates restricted. Recalibrate only through reviewed ruleset changes using recorded false alarms and missed anomalies.

## Rule explanations and counts

For [quality reports](28-ai-quality.md), maintain a reviewed entry per rule version with canonical field where known, plain meaning, valid dispositions, severity, allowed checks and verification step. Reconcile final disposition totals before release. Report secondary findings as overlapping, and never add them to the primary total. REF-001 supports a missing usable parent link. It cannot establish which source export was wrong. Never promote a possible cause to a finding, fabricate a missing field name or change a hold based on an explanation.
