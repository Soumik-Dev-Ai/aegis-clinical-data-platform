# ADR-006 · Version source, execution and snapshot independently

[Decision index](README.md) · [Detailed specification](../07-ingestion.md)

**Status** — Design direction · **Review date** — 28 December 2026

## Context

A mapping bug can change the eligible population even when the four source files are unchanged. A new failed upload must not interrupt use of a valid snapshot.

## Decision

Pin file manifest, parent, schema profile and rules. Stage artifacts privately and switch one verified snapshot pointer transactionally. Retain reproducible history as allowed.

## Alternatives considered

Replacing tables in place risks partial visibility. Treating each processing attempt as a new source would conflate source drift with software changes.

## Consequences and checks

Lineage is defensible and retries are measurable. Storage and lifecycle management cost more. A deleted input or unavailable key may make historical replay impossible.
