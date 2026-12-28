# ADR-012 · Keep optional AI outside the calculation boundary

[Decision index](README.md) · [Detailed specification](../28-ai-quality.md) · [Roadmap](../21-roadmap.md)

**Status** — Accepted design direction. Implementation and provider qualification pending. This revision supersedes the earlier assistant-only scope.

## Context

A failed import may have many overlapping diagnostics, or only a single recorded stage. Users need explanations that fit their responsibilities. Processing may be interrupted, model catalogs change and access can be revoked during a request.

## Decision

Core provides deterministic guidance. Advanced A2 adds optional on-demand quality analysis. Only Future F1 offers AI research-impact explanation and conversational research support. Preserve this separation in task schemas, permissions, caches, routing and tests. Core, A1, A2 collaboration and A3 calculations must continue to operate with all providers disabled.

A trusted service derives facts from recorded evidence, authorizes one role-based mode and limits outbound data. The model organizes approved content. The application verifies the choices and renders authorized counts locally. The model cannot issue SQL, access records, approve a dataset or run research. Research proposals require independent validation and explicit confirmation.

Use approved hosted APIs. Discover available models per configured provider, qualify versions against policy and task-specific evidence, then rank eligible routes. Never hardcode a production model. For an interrupted request discard partial output and try an independently eligible route within the same budget. End routing on safety or policy refusal. Preserve standard guidance for authorized users.

## Alternatives and trade-offs

| Option | Reason for the decision |
|---|---|
| Templates alone | Reliable baseline for every installation. Retain them when the optional service adds no measured value. |
| Send the entire quality report to a general chatbot | Exposes unnecessary identifiers, diagnostics and hidden counts. Only reviewed task categories and choices can leave. |
| Generate unrestricted prose | Hard to establish that every factual statement is supported. Constrained choices sacrifice stylistic range for verifiable claims and translations. |
| Fixed model or newest catalog entry | Neither guarantees current permission, task suitability or continuity. Discovery adds evaluation and operational work. |
| Continue a broken response on a second model | Can mix incompatible statements. A fresh bounded attempt adds latency and possible cost but yields one independently checked report. |
| User-selected expertise level | Complicates expectations and can expose inappropriate detail. Use the effective role and independently authorize the facts. |

## Consequences

Budgets, eligibility thresholds, role defaults and translation quality require pilot evidence. Record routing decisions, validate provider terms and demonstrate outage recovery with Q01–Q16 in their assigned phases. Disable routes whose value or privacy controls cannot be established. Approval of this document grants no external processing permission.
