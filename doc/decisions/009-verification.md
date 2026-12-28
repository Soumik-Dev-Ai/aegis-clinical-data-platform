# ADR-009 · Verify membership independently

[Decision index](README.md) · [Detailed specification](../11-research.md)

**Status** — Design direction · **Review date** — 28 December 2026

## Context

Counting repeated events or choosing the wrong first exposure can yield a plausible answer. Two errors can even cancel out in the final count.

## Decision

Represent questions as typed definitions. Evaluate using PostgreSQL with an independent Python event-based reference for the challenge. Compare restricted membership and boundary facts before certification.

## Alternatives considered

A second execution of the same SQL reproduces the same mistake. Comparing only totals misses membership substitutions. Authorizing unrestricted SQL broadens both access and operational risk.

## Consequences and checks

Independent code increases maintenance and compute cost. Use distinct test oracles and protect comparison artifacts. Shared terminology can still create correlated errors.
