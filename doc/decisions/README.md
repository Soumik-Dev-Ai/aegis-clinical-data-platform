# Architecture decision records

[Documentation index](../README.md) · [Discussion register](../17-register.md)

These records explain the selected design and engineering trade-offs. The review date refers to this consolidation. “Design direction” does not mean the technology has been installed, evaluated in production or benchmarked. See the [source notes](../18-references.md) for supporting documentation.

| Record | Choice |
|---|---|
| [ADR-001](001-application.md) | Use a modular Django application |
| [ADR-002](002-storage.md) | Keep published research in PostgreSQL |
| [ADR-003](003-transform.md) | Use explicit schemas and bounded batch computation |
| [ADR-004](004-access.md) | Bind authority to workspace and resource relationships |
| [ADR-005](005-sandbox.md) | Separate file inspection from trusted processing |
| [ADR-006](006-publication.md) | Version source, execution and snapshot independently |
| [ADR-007](007-queue.md) | Make jobs idempotent and permission aware |
| [ADR-008](008-privacy.md) | Scope pseudonyms and preserve age-at-event |
| [ADR-009](009-verification.md) | Verify membership independently |
| [ADR-010](010-disclosure.md) | Centralize control of exact releases |
| [ADR-011](011-interaction.md) | Separate the public explanation from the working application |
| [ADR-012](012-assistant.md) | Optional A2 quality analysis, dynamic API routing and F1 research-impact boundaries |
| [ADR-013](013-certification.md) | Separate activation, evidence, verification and disclosure |
| [ADR-014](014-clinical-questions.md) | Fifteen decisions for discovery, evidence, research, explanation and qualification |

See the [resolution register](../19-resolutions.md) for the 17 detailed clarifications to these decisions and their acceptance criteria.
