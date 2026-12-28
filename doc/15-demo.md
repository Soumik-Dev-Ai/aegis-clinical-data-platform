# Demonstration, interview and submission guide

> Prepare submission materials only after the [Priority 0 gate](../tasks/todo.md) closes. T17 requires the original folder, a changed question, three bad inputs, a protected result and a truthful AI correction log. A prior derived demonstration cannot satisfy the original-source requirement.

[Documentation index](README.md) · [Research reasoning](11-research.md) · [Verification cases](14-verification.md) · [AI history](16-history.md)

## Use this as a rehearsal script

Only demonstrate functionality observed in the build being presented. The project currently has design references and partial preview files, no measured competition result or finished video. Replace illustrative material with approved run evidence. A mockup must be described as a mockup.

## Short demonstration, about three minutes

| Time | Show | Explain |
|---|---|---|
| 0:00–0:20 | Landing, guide and workspace Home | A researcher imports synthetic records and receives aggregate counts. State the challenge question. |
| 0:20–0:45 | User-selected folder and processing run | Explain the four roles, quarantine and how rejected records are counted. Label any edited time jump. |
| 0:45–1:15 | Research template and actual permitted result or safe withholding status | Point out diagnosis at any time, earliest prescription, age on that day and strict value and day comparisons. |
| 1:15–1:45 | Verified methods and release status | Explain independent membership comparison, date-shift equivalence and why equal totals alone are weak evidence. |
| 1:45–2:30 | Separate bad-input cases and outcomes | Show actual reason codes, protected dispositions and the suppressed response. Avoid patient-level examples on screen. |
| 2:30–3:00 | Change the threshold or window, rerun and inspect provenance | Explain what changed, how the selected snapshot is pinned and why hidden counts stay hidden. |

### Bad-input demonstrations

Use separate test variations derived from authorized synthetic records. Preserve the original source and prove that a failed candidate never replaces a verified active snapshot.

| Case | What the judge should observe | Related test |
|---|---|---|
| HbA1c value with incompatible unit | OBS-003, affected record accounted for, no misleading percentage | I09 |
| Impossible required date | DT-001, reason and sanitized ordinal | I05 |
| Clinical event referencing an unknown patient | REF-001, no orphan in published data | I06 |
| Query matching fewer than ten | Generic withheld response without exact number or hidden chart | P01 |
| Same-day elevated measurement | Valid event remains stored, time criterion excludes it | R06 |

The first three satisfy the bad-data categories independently. The last two distinguish privacy decisions and research eligibility from ingestion failures.

## Live interview practice

A useful 15-minute explanation starts with the data path, follows a single criterion from definition to release and reserves time for a new question or a small change. This is a presentation exercise, not a development schedule.

| Interview question | Answer to defend |
|---|---|
| Why is age applied after selecting the first exposure? | Filtering earlier could promote a later adult refill and admit someone who began as a minor. |
| Why use codes and ingredient mappings? | Text labels vary across formulations. Mappings are versioned and ambiguity is visible. |
| Why not join every event table directly? | Many-to-many rows multiply events. Person-grain selection and existence tests match the requested unit. |
| What happens if two tests occur on the same day? | Keep legitimate distinct events. Same-day relative to first exposure does not qualify. Count a qualifying person once. |
| Can the diagnosis occur later? | Yes. The specified diagnosis criterion accepts any recorded date. |
| How can dates move without changing age eligibility? | Derive the exact event age before shifting, keep the day interval, compare protected memberships afterwards. |
| Why is a stable ID insufficient for anonymity? | Linked clinical patterns and indirect fields remain informative. Restrict rows and check releases. |
| Why withhold a second large count? | Two released nested populations can reveal a tiny remainder. Historical and complementary checks reduce that risk. |
| Can a clean malware scan establish trustworthy clinical data? | No. Structural validation, isolation, provenance and clinical quality controls address distinct risks. |
| What if the verifier agrees with a wrong primary answer? | Shared rule assumptions can fail. Use independently reasoned boundary cases and source-to-protected transformation checks. |
| Can a reconciled dataset give the wrong answer? | Yes. A rejected prescription with a missing date can change which exposure was first. Retain that uncertainty even after every ordinal is accounted for. |
| How can you verify a dataset before users can query it? | Only the certification service reads the sealed candidate. Publication checks its attestation. A user still needs a separate authorized release. |
| Why might a correct count be unavailable on a second request? | Permission, the privacy floor or related releases may have changed. Recheck every read, including a cache hit. |
| What did the simulation actually measure? | Model behavior and a local query comparison. The [evidence record](simulation/observations.md) cannot establish integrated latency, scanner coverage or an official answer. |
| Why Django and PostgreSQL? | Membership and permissions, concurrent transactional publication and database policy support. See the [decisions](decisions/README.md). |
| What do the numbers establish? | Only recorded evidence meeting this definition in this snapshot. No causal conclusion. |

### Small-change rehearsal

For a threshold change, make a new definition revision, edit the decimal, validate the unit and operator, and rerun on the same snapshot. Compare authorized results only. For a 90-day window, test days 0, 1, 90 and 91. For a medication change, verify ingredient mapping and earliest exposure selection first. A new data-quality rule must identify its field, severity, disposition, version and expected count effect. Do not rewrite the original study or guess an answer.

## One-page submission outline

Write the final page from evidence. Allocate space to the actual architecture, normalization and privacy rules, measured outcome and independent verification, residual risks and omissions, and a candid AI log. Mention the exact input profile, setup instructions and source attribution. Briefly explain how two counts can disclose one person. Distinguish implemented controls from written design.

## Submission boundaries

Include reproducible working code and setup, demonstrated one-command folder processing, short demo and one-page explanation. Keep raw and processed data, private scan outputs, patient IDs, secrets, accounts, cached artifacts and personal learning notes out of the submission. Review captures for accidental disclosures. Verify the submitted package from a clean environment. This file does not assert those deliverables already exist.

## Optional A2 demo and interview

Only demonstrate [AI quality analysis](28-ai-quality.md) when implemented. Use a permitted synthetic import with a known rejected-record group. Start with the ordinary guidance, request the Simple explanation, and trace one recommended check to its rule. Sign in separately as an assigned reviewer and as a data manager to show the other two presentations. Demonstrate a controlled interruption and one complete backup report. Disable external processing and repeat. Label simulated failures and show no credentials. Explain why catalog visibility alone does not establish model suitability, why duplicate counts cannot be added twice and why A2 cannot claim a changed study result. Reserve that last topic for a separately accepted F1 demonstration.
