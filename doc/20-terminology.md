# Terminology and medication coverage

> The example dictionary below is historical draft material. The [mapping contract](30-clinical-questions.md#mapping-states) covers all discovered concepts and preserves source scope. Part 1 requires an approved release and independent coverage evidence. Part 4 adds assisted review. No approximate suggestion certifies a clinical relationship.

[Documentation index](README.md) · [Research definition](11-research.md) · [Validation](08-rules.md) · [Verification](14-verification.md)

**DEC-R09 and DEC-R14.** Candidate dictionary `challenge-terms-v1-draft` defines the intended matching behavior. The reference examples below have public sources. This document does not record approval of a dictionary release or coverage of the user's files. No patient records or labels from the user's files were inspected. No online terminology call may send uploaded data to a third party.

## What the challenge means

| Domain | Required meaning | Resolution rule |
|---|---|---|
| Diagnosis | SNOMED CT `44054006` as specified in the brief | Exact system and code, any recorded date. Do not expand to related concepts. |
| Measurement | LOINC `4548-4` as specified in the brief | Numeric, canonical `%`. Accept literal `%` after outer whitespace trimming. No implicit fraction, mmol/mol or alternative test conversion. |
| Exposure | Metformin ingredient, [RxNorm 6809](https://mor.nlm.nih.gov/RxNav/search?searchBy=RXCUI&searchTerm=6809) | Include any reviewed product whose ingredient set contains metformin, including combinations. The ingredient reference does not establish a prescription or its date. |

Use the declared source profile to establish a missing system only when the profile explicitly guarantees the domain's system. Otherwise require a reviewed binding. Preserve code punctuation, leading zeros and code system. Any conflicting supplied system is unresolved. Names are display labels, never substitute codes for the SNOMED or LOINC predicates.

## Product examples and expected classifications

Use these as review cases for a versioned offline mapping. They do not define the full list of eligible prescriptions. A previously unseen strength, brand or product still needs a reviewed ingredient decision.

| RxNorm product identifier | Illustrative meaning | Metformin present | Reference |
|---|---|---|---|
| 861007, 861010, 861004 | Metformin hydrochloride oral tablets, respectively 500, 850 and 1000 mg | Yes | [DailyMed product table](https://www.dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=583dac53-65e7-4710-912a-ecd89d07ad03) |
| 860975, 860981 | Metformin hydrochloride extended release, 500 and 750 mg | Yes | [DailyMed extended release](https://www.dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=ff196435-14f4-8b9d-e053-6294a90a4ee8) |
| 861819 | Metformin hydrochloride 500 mg and sitagliptin 50 mg | Yes, one prescription | [RxNav combination](https://mor.nlm.nih.gov/RxNav/search?searchBy=RXCUI&searchTerm=861819) |
| 314076 | Lisinopril 10 mg oral tablet | No | [DailyMed negative control](https://www.dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c3bcfcae-a9ab-4a57-876d-8749ab6c2cff) |

## Resolution order and conflict cases

1. Require a supported system and unambiguous product code. Resolve against the exact approved dictionary release. Preserve ingredient links, the event identifier and START. A combination contributes one event to first exposure even when it has multiple links.
2. Compare a supplied description using only reviewed full-label aliases after trimming, whitespace normalization and case folding. Keep numbers, units, modifiers and separators meaningful. A known code with a blank label may use its verified ingredient decision. A novel nonblank code and label pairing needs review. A stored label match alone never overrules an unknown or conflicting code.
3. Return a verified positive, verified negative or unresolved classification. A product listed as lisinopril but labelled metformin is conflicting. An unknown code containing the text “metformin”, a partial word, a negated description or an ingredient-only code without a supported source binding is unresolved. None constitutes a verified negative. Do not infer identity through substring similarity or a search suggestion.
4. Hold conflicts for a steward. Preserve any possible effect on the earliest exposure after rejection. For a combination on day 1 and single-ingredient refill on day 30, use day 1. If day 1 has unresolved identity or date and could change the result, refuse certification under the [evidence rules](11-research.md).

## Approval and coverage

A terminology steward proposes an immutable package containing the upstream release and provenance, source profile, permitted system bindings, code, reviewed aliases, ingredient set, value type, permitted units, any conversion, reviewer, effective status and content digest. A second qualified reviewer, independent of the author, checks source evidence, licensing, conflicting pairs and positive and negative cases. Approve only an exact digest. Record revocations. A new digest requires a new run, impact comparison and fresh certification. A personal owner cannot self-certify terminology.

On each authorized import, inventory all medication rows and distinct system, code and normalized label combinations inside the processing boundary **before** duplicate removal and rejection. Include blank and unknown bindings in the denominators. Produce both verified row coverage and verified distinct-binding coverage. Count positives plus negatives as resolved. Report conflicting and unknown counts separately. Compute corresponding coverage for required test units and system bindings. Keep raw labels private.

Challenge certification requires **100% of question-critical rows and distinct bindings classified** or a reviewed proof that the unresolved entries cannot affect membership. Record the full denominators and the reason for any exclusion from the critical subset. Never round incomplete coverage up. Treat uncertainty as relevant by default. A zero denominator has no coverage percentage. Use [the absence rules](11-research.md) to distinguish a complete source with no matching event from a missing capability.

The release record must include digest, independent signatures, restricted coverage evidence, unresolved-impact assessment and results for [G11 and G12](14-verification.md). Neither the table above nor a high coverage percentage alone authorizes a release.
