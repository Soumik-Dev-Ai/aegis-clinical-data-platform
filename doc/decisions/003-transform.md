# ADR-003 · Use explicit schemas and bounded batch computation

[Decision index](README.md) · [Detailed specification](../08-rules.md)

**Status** — Design direction · **Review date** — 28 December 2026

## Context

A file with roughly 1.48 million measurements mixes text, timestamps and numeric observations. Traceability matters more than unchecked parsing speed.

## Decision

Use typed clinical rules over a controlled CSV reader and Polars lazy operations. Preserve source record ordinals, project columns early, bound parallel work and use Parquet checkpoints where justified.

## Alternatives considered

Pandas supports chunked ingestion with familiar APIs. Unbounded in-memory frames risk high peak usage. Distributed Spark adds orchestration without measured need at this scale.

## Consequences and checks

Streaming is operation dependent. Verify every source ordinal across joins and filters. Measure full resident memory, sort costs, spill and performance on an alternate folder before making speed claims.
