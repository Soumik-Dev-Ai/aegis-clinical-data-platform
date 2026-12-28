# ADR-001 · Use a modular Django application

[Decision index](README.md) · [Detailed specification](../04-architecture.md)

**Status** — Design direction · **Review date** — 28 December 2026

## Context

The product grew from a local analytical question to a service with memberships, sessions, organization permissions and administrative workflows.

## Decision

Target Python 3.12, Django 5.2 LTS and Django REST Framework. Keep domain logic in shared application services usable from HTTP and the folder command. Run expensive jobs separately.

## Alternatives considered

FastAPI is a strong API option. It requires more separate choices for account administration, ORM and permissions in this design. Independent microservices would isolate release cycles but add failure modes across a small, closely related domain.

## Consequences and checks

A common transactional boundary simplifies membership and publication. Keep views thin, prevent direct model access from other modules and test object scopes. Validate pinned runtime and dependency versions in a complete build.
