# Clinical privacy and disclosure control

> Apply release policy to concept presence, capability hints, method statements, alternatives, reports and history as well as counts. Recheck combined releases under concurrency in T12 and T24. Part 4 keeps shifted certification distinct from the ordinary Core verification required in Part 2. See [current tests](../tasks/acceptance.md).

[Documentation index](README.md) · [Research](11-research.md) · [Verification](14-verification.md)

## Three boundaries

**Original data** remains private to approved processing. **Pseudonymized rows** retain relationships and are restricted even after direct identifiers are removed. **Released findings** contain only approved aggregates and safe methodology. A pseudonym or shifted date is never an authorized patient-level output. Pseudonymization does not guarantee anonymity. See [ICO guidance](https://ico.org.uk/media2/aahlfdke/anonymisation-all-1-0-21.pdf#page=63).

### Minimize before publication

| Field family | Required treatment |
|---|---|
| Names, full address, government IDs, contact details, coordinates | Exclude entirely from the protected store and outputs |
| Patient references | Stable, secret-keyed reference in restricted tables only |
| Encounter, payer, provider and other source IDs | Remove. Where linkage is essential, create a separately scoped internal reference. |
| Free text, unexpected columns | Excluded by default. Controlled terminology replaces reviewed descriptions. |
| Original dates | Restricted processing only. Shift every retained patient date, including optional ends and death dates. |
| Demographics and event age | Derive only required eligibility information. Do not publish an individual's age. |
| Clinical observations | Validated representation for restricted calculation. No individual values leave through exports or errors. |

## Stable linkage

Use a maintained HMAC-SHA256 implementation with a secret dedicated to identity linkage. Bind a versioned unambiguous encoding of workspace, dataset lineage, identifier domain and normalized source ID. Do not concatenate ambiguous strings. Avoid short display keys as database identities. Check uniqueness within the intended scope. Stop on unexpected collisions or source conflicts.

The same person has one reference across all four files and related versions under the same key. Different workspaces or unrelated lineages have different scopes. Never use a bare identifier to join unrelated collections. No per-row random IDs, reversible mapping in researcher tables or public lookups. Track the key reference and version, never the secret. Key migration requires controlled reprocessing and verification. Do not reset disclosure history simply because a key was rotated.

## Date-shifting bonus

Use a separate protected purpose and version to derive one deterministic nonzero offset per scoped patient. Proposed range is a magnitude from 30 through 180 calendar days in either direction. This range is a project design choice, not a privacy certification. Apply the same integer to every retained calendar date for that person. Preserve nulls. Out-of-range dates block the affected transformation. Keep offsets and original dates inaccessible to researchers.

Illustrative interval: a first prescription on January 1 and a lab on January 15 become January 31 and February 14 under a +30 day offset. The interval is still 14 days. An observation on the same calendar day stays on that day relative to the prescription.

**Birthday trap.** Day differences are preserved, but recomputing completed years from shifted dates can move a birthday boundary. Compute event age or the approved eligibility fact on original written dates inside the trusted boundary. Bind it to the event that supplied it. Use that fact when evaluating the shifted cohort. Do not approximate age with 365-day years.

Verify equal protected person sets, ordering, intervals, same-day status, index event identity, adult eligibility and cohort membership before and after transformation. Exact seasonal analyses, cross-person chronological ordering and original calendar-year filters are unsupported in the shifted view unless independently justified. Reject a request when the required original-calendar fact is unavailable.

## Count-release policy

The platform floor is **10 unique people**. Use the stricter applicable workspace rule. A count of 10 passes only the minimum check. Zero through nine receive the same withheld response under the platform floor. No actual suppressed number, exact shortfall, small difference, participant list or neighboring hint may be returned.

1. Authenticate, recheck workspace and snapshot access, validate the question and restrict complexity.
2. Compute private membership and complete the applicable verification. A failed check is an error, never a zero.
3. Normalize equivalent supported definitions. Identify the audience and related disclosure history, including shared reports, groupings and exports.
4. Evaluate the entire proposed release, including counts, denominators, differences, percentages, tooltips, filenames, chart geometry, accessibility labels and downloadable representations.
5. Serialize decisions in the relevant disclosure scope. Record approved releases and restricted comparison evidence atomically before returning a response. On unavailable or inconsistent history, withhold new sensitive releases.
6. Recheck permission on reads, cache hits, exports and shared links. Rate limits and query budgets complement the release check. A privileged role cannot bypass the minimum.

## Why repeated queries matter

Consider a **hypothetical** group of 101 and a subset of 100. Both pass a count threshold of 10. Subtracting the second from the first reveals that exactly one person belongs to the remainder. A user could combine answers from two accounts or a chart and an export.

For supported comparisons, retain restricted, access-controlled cohort evidence. Check relevant set differences in both directions. Withhold a proposed release if it would expose a nonempty group below the applicable floor. Identical sets have no nonempty difference. Do not tell the requester which condition identified the small group. When lineage or policy prevents safe comparison, withhold the risky comparison rather than assuming it is independent.

**Complementary suppression.** If three disjoint groups total 100 and the first two counts are 50 and 48, hiding just the third reveals it by subtraction. Withhold the total or additional cells. Apply the same reasoning to funnels, sensitivity tables, comparisons between snapshots and detailed quality metrics. Review the proposed collection of outputs together, including prior related releases. [ONS statistical disclosure guidance](https://www.ons.gov.uk/methodology/methodologytopicsandstatisticalconcepts/disclosurecontrol/policyonprotectingconfidentialityintablesofbirthanddeathstatistics)

## Safe reporting

Report definitions, approved counts, methods, version references, timestamps, verification scope and limits. Operator-only disposition details use logical record ordinals and reason codes, never clinical payloads. A public chart cannot encode a suppressed value in its bar width or hidden markup. A suppressed result is visibly different from incomplete processing, unavailable evidence, execution failure and invalid criteria.

## Residual risk

Pairwise checks cannot prove safety against arbitrary combinations of queries, external knowledge or untracked releases. Suppression is neither formal k-anonymity nor differential privacy. Formal private releases would need a separate policy, contribution bounds, accounting across releases, utility analysis and independent validation. No noise is added to the exact competition calculation. [NIST SP 800-226](https://csrc.nist.gov/pubs/sp/800/226/final).

## Identity continuity and key changes

**DEC-S16.** The data owner records the source authority, identifier namespace, normalization version and evidence that identifiers are stable and never reassigned. A data steward checks this declaration and collisions against retained versions before linking. A shared filename or an equal-looking ID is insufficient. Missing proof, a recycled identifier or an unrelated source requires a separate identity namespace. Do not infer matches from demographics.

- For a confirmed lineage, pin independent linkage and date-offset key versions. Preserve the person key and offset across related input versions under those keys. Rotating only the key that wraps the unchanged secrets does not change either output.
- If a linkage secret, offset secret or encoding changes, a key custodian authorizes a new generation. Reprocess authorized originals privately. Use a restricted temporary correspondence to prove a one-to-one mapping, event relationships, interval preservation, original age, membership and continuity with retained disclosure evidence. Recompute affected verifications and rebind the history before enabling a new generation.
- Switch generation, snapshot references and history version atomically after independent review. Clear derived caches and tickets. On mismatch keep the prior generation if still trustworthy. For a lost or compromised key suspend affected access, investigate and never fall back to an unsafe key. Destroy the temporary correspondence under the retention policy.
- Losing the ability to compare populations cannot create a fresh disclosure allowance. Treat potentially related sources as related until independence is established. Where comparison is unsafe, withhold affected releases, including after restore, deletion or key loss.

## One release decision across channels

**DEC-S29.** The privacy service constructs one allowlisted response for each audience and intended set of channels. Renderers receive only that response. Reauthorize every retrieval. A withheld computation produces only the uniform [suppression response](12-interfaces.md) or its human-readable equivalent. Omit optional material completely. For a withheld download return the safe status without a data file.

Group releases by underlying population and potentially overlapping audiences, including alternate accounts, related versions, reports and copies across workspaces. Default to a shared history for the same source and audiences that may combine results. Only the restricted disclosure service may compare authorized cross-scope evidence. Never expose another tenant's membership or activity. Keep history for as long as related releases remain possible. When retention rules require evidence removal, block further dependent releases unless a safe comparison can be restored.

1. Compute the final count and optional cells privately against a pinned history version. Check both directions of set difference and every known partition, including all siblings, totals and derived percentages together. Withhold unsupported combinations where residual risk cannot be evaluated.
2. Prioritize the requested final answer. If safe alone, test optional stages in declared order against both history and all retained cells. Omit unsafe extras. In a nested 110 → 54 → 50 example at floor 10 and empty history, retain 50 and optionally 110. Omit 54 because it exposes four. If 54 was already released, withhold 50. Two disjoint twenties within 41 leave one, so do not release the third piece of that combination.
3. Keep scans and rendering outside the transaction. Serialize by the entire affected disclosure scope, locking overlapping scopes in stable order. Recheck current authority, audience, policy, snapshot and history generation at commit. If stale, discard the plan and reassess against current history. Record approved cells, their restricted comparison evidence and the new history version together. Never split one population by worker, channel or account to reduce lock time.
4. Bind the output to the committed decision. Recheck access before delivery and enforce the [broker policy](05-identity.md) for streams. Retain a committed decision after interrupted delivery because receipt may be uncertain. An idempotent retry must check current policy again.

### Output inspection matrix

For each supported channel, exercise an approved result, withheld zero, withheld nine, a blocked complement, a revoked viewer and a failed dependency. Inspect serialized artifacts as well as the visible result. Fail acceptance on hidden values, stale content or distinguishable suppression reasons.

| Channel | Inspect | Expected behavior |
|---|---|---|
| Browser and charts | Network payload, DOM, data attributes, CSS dimensions, SVG paths, canvas, tooltips, accessibility tree and clipboard | No inferred bar height, label, count or omitted funnel stage. Clear prior values on context change. |
| API and status feeds | JSON keys, errors, progress, headers, validators, body size and redirects | No hidden totals, count-bearing identifiers or alternate suppression codes. Use private no-store responses. |
| CLI | Standard output, errors, exit status, saved files and debug traces | Same withholding for 0–9, no private count in diagnostics. Distinguish operational failure. |
| CSV and tabular export | Cells, formulas, comments, hidden sheets, names and file properties | Only approved fields and inert labels. No residual rows or unapproved totals. |
| PDF, print and shared reports | Text extraction, image descriptions, layers, annotations, attachments, metadata, filenames and thumbnails | Regenerate from the approved response. No blacked-out underlying text or stale preview. |
| Storage and telemetry | Browser history and caches, service workers, CDN, logs, traces, audit views and notification previews | No reusable private response in shared caches or sensitive payloads in routine telemetry. Restricted evidence stays separate. |

Inspect only formats enabled for a build. Disable an unverified renderer. These checks limit known disclosure paths. They cannot establish protection against all combinations or timing signals.

## AI reports and disclosure

Make two independent decisions for [A2 explanations](28-ai-quality.md). First determine what the requester may learn, including hints from labels, related reports and complements. Then determine which minimal generic categories an external processor may see. An approved local count stays local. Keep suppressed evidence out of inputs, cached guidance, translations, exports and telemetry. Reevaluate both decisions on retry and delivery. A stricter grant or policy invalidates stale output. Never use restricted intake counts to infer a research result. Only F1 may explain impact using evidence approved by the research release service.
