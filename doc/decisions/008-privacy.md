# ADR-008 · Scope pseudonyms and preserve age-at-event

[Decision index](README.md) · [Detailed specification](../10-privacy.md)

**Status** — Design direction · **Review date** — 28 December 2026

## Context

Four source tables must join consistently while protecting identity. A constant day offset preserves event distances but can change the result of an age calculation.

## Decision

Replace identifiers with stable scoped HMAC references. Use an independent date-shift secret and one offset per person. Compute original-calendar age facts before shifting. Restrict all resulting person-level records.

## Alternatives considered

Fresh per-row identifiers break linkage. A single global pseudonym enables unnecessary cross-dataset tracking. Separate offsets for every event change ordering. Recomputing age solely from shifted dates is unsafe at boundaries.

## Consequences and checks

Control key versions, test birthdays, compare private sets and document calendar limitations. Longitudinal linkage is useful but carries residual reidentification risk.
