# Aegis · Clinical Data Platform

Aegis turns user-imported synthetic clinical CSV files into protected, reproducible research counts. The user can look for a term without knowing a code. A verified answer requires trustworthy evidence, independent agreement and a permitted release.

## Start here

| Need | Authoritative record |
|---|---|
| What has actually been completed and where to resume | [Live checkpoint](../tasks/todo.md) and [sequential journal](../tasks/journal.md) |
| Give another agent the task | [Standalone handoff](../tasks/agent-prompt.md) |
| Scope, order and remaining work | [Five-part roadmap](21-roadmap.md) and [implementation orders](../tasks/plan.md) |
| Why each decision was made | [ADR-014 and all 15 decisions](decisions/014-clinical-questions.md) |
| How data, discovery, evidence, queries and explanations connect | [Clinical question contract](30-clinical-questions.md) and [feature integration](25-feature-integration.md) |
| What to test and how to accept | [Current register and original cases](../tasks/acceptance.md), [verification](14-verification.md) and [Quality AI](28-ai-quality.md) |
| What failed on the unchanged host export | [Independent review](../tasks/independent-judge-review.md) |

## Development planning

The five parts supersede the old six-stage completion order and nine-area roadmap. The older chapters retain detailed baseline requirements, evidence and design references. Apply ADR-014 and chapter 30 to affected features. Use the current journal for evidence. A disagreement between a document and the checkout is a reason to record and recheck that behavior.

[Core intake](23-core-c1.md), [qualification](24-qualification.md), [ordinary research](26-core-c2.md), [integration](27-core-integration.md) and the [derived demonstration](29-core-e2e-report.md) describe earlier builds. The historical [frontend brief](22-frontend-agent.md) and visual assets remain relevant. Always share the live documents with another agent. Previous ZIPs omit the new plan.

## AI quality analysis plan

Core uses deterministic English. Advanced Part 5 adds optional role-specific Quality AI with dynamic routing under [ADR-012](decisions/012-assistant.md). Chat and AI research-impact interpretation are Future only. Q01–Q15 are covered by the five parts. Q16 remains deferred.

## Design review

The [resolution register](19-resolutions.md) connects all 17 gaps from the [original simulation](simulation/README.md) to updated contracts and acceptance cases. The verification chapter contains 58 original cases, including a clarified missing-evidence case, and 17 additional cases. These are design requirements. Operational limits remain provisional and the terminology examples require independent approval and authorized import coverage checks.

## Where to start

| I want to… | Read |
|---|---|
| Trace a planned feature from the first user action to rollback and tests | [Implementation and integration guide](25-feature-integration.md) |
| Check what passed on the latest C1 build | [Qualification evidence](24-qualification.md) |
| See what changed after simulation and why | [Design review decisions](19-resolutions.md) |
| Check product codes, conflicts and mapping approval | [Terminology and coverage](20-terminology.md) |
| Understand the challenge, users, scope and success criteria | [Product brief](01-product.md) |
| Understand the website, page by page | [Experience and interaction specification](02-experience.md) |
| Review the autonomous asterisk, feature cards and four mockups | [Motion and visual design](03-motion.md) |
| Trace a request across services | [Architecture and trust boundaries](04-architecture.md) |
| Explain who can do what | [Accounts, workspaces and collaboration](05-identity.md) |
| Understand tables, ownership and history | [Data model and dictionary](06-data-model.md) |
| Walk through an import, a failure or a corrected dataset | [Dataset lifecycle](07-ingestion.md) |
| Explain exactly how records are treated | [Validation and normalization rules](08-rules.md) |
| Review malware screening and security decisions | [Security and sandbox](09-security.md) |
| Explain identifier removal, date shifting and small counts | [Privacy and disclosure control](10-privacy.md) |
| Solve and defend the research question | [Research engine and worked examples](11-research.md) |
| Review the proposed one-command interface and API | [Interface contracts](12-interfaces.md) |
| Understand hosting, retention and incident handling | [Operations](13-operations.md) |
| Check what would constitute evidence of correctness | [Verification and performance](14-verification.md) |
| Rehearse the demo and interview | [Submission and interview guide](15-demo.md) |
| Distinguish real work from proposals and AI-generated examples | [AI use and decision history](16-history.md) |
| Find a specific decision from the four architecture discussions | [Decision register](17-register.md) |
| Understand alternatives and engineering trade-offs | [Architecture decision records](decisions/README.md) |
| Check references, attribution and terminology | [Sources and glossary](18-references.md) |

## Reading conventions

- **Core** describes what the working system must support. Requirements use the present tense for readability.
- **Conditional** applies when a named feature, environment or role is enabled. An unsupported operation must be unavailable or explicitly refused.
- **Extension** preserves a discussed idea outside the current core. It is not a product promise.
- **Proposed** marks engineering defaults and interfaces that have not been proven against a running build. Example names, routes and numbers are explanatory.
- **Evidence** means an observed result tied to a specific build, input, environment and test. A mockup or a design decision alone is insufficient.

The latest user decisions take precedence over older concepts. In particular, Home has five feature destinations, How it works has its own URL and the asterisk moves autonomously. The research mockups predate that navigation change.

## Visual reference

[Landing](assets/landing.png) · [Home](assets/home.png) · [Research, light](assets/research-light.png) · [Research, dark](assets/research-dark.png)

Use the source documents as a working engineering reference. The hackathon's one-page explanation and short demo are separate deliverables. The roadmap defines scope and dependencies only. No calendar or release date is promised.
