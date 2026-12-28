# ADR-004 · Bind authority to workspace and resource relationships

[Decision index](README.md) · [Detailed specification](../05-identity.md)

**Status** — Design direction · **Review date** — 28 December 2026

## Context

The same account can perform different jobs in several organizations. Guessing a resource ID, reusing a cache or running an old job must not transfer authority.

## Decision

Combine scoped roles, team and project relationships, explicit grants, MFA and time conditions. Verify at the service boundary. Add PostgreSQL row policies and tenant-scoped storage and caches.

## Alternatives considered

A global administrator flag is easier to implement but cannot encode differences between projects. Application-only filtering concentrates all trust in every query being written correctly.

## Consequences and checks

Access checks need a shared evaluator and negative tests across connections, jobs and artifacts. Membership changes can invalidate cached data and pending work. Keep audited exceptions separate from ordinary research.
