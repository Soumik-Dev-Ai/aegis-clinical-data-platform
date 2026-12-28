# ADR-002 · Keep published research in PostgreSQL

[Decision index](README.md) · [Detailed specification](../06-data-model.md)

**Status** — Design direction · **Review date** — 28 December 2026

## Context

Concurrent users need shared grants, audit, referential constraints and consistent snapshot publication. Batch analysis has a different workload.

## Decision

Use PostgreSQL as the authoritative application and research database. Use private object storage for versioned files. DuckDB can read immutable artifacts in isolated analytical jobs.

## Alternatives considered

SQLite keeps local setup simple but does not provide the chosen database policy boundary. A shared native DuckDB file complicates multi-process writers. Separate databases per tenant improve isolation at a higher operating cost.

## Consequences and checks

Run migrations and policy tests under the actual runtime identity. Protect the join between application and storage with immutable object references and checked publication. Avoid redundant authoritative copies.
