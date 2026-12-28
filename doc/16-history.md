# AI use, design history and evidence boundaries

> **28 December 2026 · J0001.** The [independent review](../tasks/independent-judge-review.md) supersedes earlier assumptions of full-source success. The owner approved [15 decisions](decisions/014-clinical-questions.md) in [five parts](21-roadmap.md). This revision covers documentation only. Append future milestones here and detailed events to the [journal](../tasks/journal.md). Earlier statements below describe their respective revisions.

[Documentation index](README.md) · [Decision register](17-register.md)

## What exists

The project owner and Codex discussed the challenge, roles, import architecture, privacy, research semantics, website design and performance expectations. Codex used PDF text extraction, reviewed official references and generated interface concepts. The user supplied the Web Designer skill. Its local installation was validated and damaged Markdown references were repaired. The four selected generated concept images are included in [visual design](03-motion.md).

The parent workspace includes an incomplete prior `preview/` experiment. At this documentation review it contains a package manifest, lockfile, HTML, an SVG mark and three source modules. The entry point references files absent from that experiment. It predates the final site structure and autonomous motion behavior. No working build, verification, API, production deployment or real-user readiness is implied. The documentation task did not change that code.

## Candid AI log

| Activity | AI contribution or issue | Human decision or correction |
|---|---|---|
| Brief review | Extracted the four filenames, code systems, required predicates, bonuses and scoring | Treat the supplied brief as requirements context. The user controls scope and timing. |
| Dataset handling | An initial attempt to access the organizer link returned 403. Four files were downloaded from the cited public MITRE source before the user's import-only direction was clear. | They were not used for a clinical computation. Exact equivalence to the organizer archive is unverified. Keep local private material out of submission and require explicit user import. |
| Technology selection | Initial recommendation emphasized FastAPI and a local analytical database | The multi-user requirement shifted the target to Django and transactional PostgreSQL with isolated analytical jobs. |
| Accuracy claims | Illustrative mockups and discussion used sample counts, durations and pass indicators | No displayed example represents the challenge answer. Actual results require a traceable execution. |
| Privacy reasoning | Date shifting preserves elapsed days but can change a birthday-based rule | Preserve original-calendar eligibility and compare protected member sets. |
| Visual exploration | Proposed teal styling, sidebar and multiple navigation variants | User selected ivory and burgundy. Carbon and blue replace the rejected pink dark theme. Home plus five destinations supersedes the three-link mockup. |
| Scope control | Codex began a visual prototype before design approval | User explicitly requested planning first. Implementation stopped. These documents define intended behavior without continuing that prototype. |
| Motion | Earlier proposals relied on simple rotation and pointer interaction | User specified spontaneous, changing motion without input. The documented design preserves direct control and autonomous resumption. |
| Feature breadth | AI suggested extensive analytics, enterprise features and an assistant | User prioritized dependable core functionality. Optional ideas have no assumed release status. |
| Documentation | Codex consolidated design records, alternatives, tests, source references and mockups | Separate specifications, evidence and personal preparation. No deployment, test pass or scoring claim is inferred. |

## Review and design revision

The [simulation](simulation/README.md) reviewed the original 105 decisions and 58 acceptance cases. Its measurements refer to abstract cases and a local performance comparison. The [resolution register](19-resolutions.md) records the subsequent request to settle all 17 identified decision gaps. The [verification chapter](14-verification.md) adds 17 cases and clarifies the existing R16 outcome.

Codex proposed numeric operating limits, decision precedence, offline terminology review, staged certification and output checks. The owner requested the documentation revision. Independent terminology approval, limit calibration and integrated test outcomes have no recorded sign-off here. Retain these distinctions when preparing an interview response or public submission.

## Evidence discipline

For each substantive implementation decision record the actual build, changed module, reason, alternative considered, acceptance case IDs, observed outcome, failure or limitation, and human review. For AI-assisted changes, record what was proposed, how it was checked and what was changed or rejected. Keep raw prompts containing private information out of shared documentation.

| Term | Evidence required |
|---|---|
| Designed | Written behavior and decision owner or source |
| Implemented | Reviewable source wired into the actual application |
| Integrated | End-to-end execution across the relevant modules |
| Tested | Recorded test environment, inputs, expected and actual outcomes |
| Verified | Evidence the stated invariant held under the stated conditions |
| Deployed | Identified deployment, health and operational checks |
| Approved for a use | Review specific to that use, organization and data class |

The broader product remains a design specification. The [C1 implementation record](23-core-c1.md) covers the local intake service, and the [C2 implementation record](26-core-c2.md) covers the ordinary-profile research engine, snapshot publication, disclosure policy, C3-ready backend endpoints, and CLI under local SQLite tests. Live scanner, PostgreSQL RLS execution on this revision, full-file acceptance, and deployment claims remain unverified.

## Quality explanation decision

The owner requested readable rejection reports, accepted optional A2 assistance, specified API-based providers, dynamic model selection and fallback, and restricted AI research-impact explanation to Future. The [design revision](28-ai-quality.md) recommends a single role-based mode, constrained presentation choices, trial thresholds and local fallback. These defaults need evaluation. This documentation revision implemented no runtime feature, selected no provider and made no inference request against project data.
