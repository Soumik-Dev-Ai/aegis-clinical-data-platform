# ADR-010 · Centralize control of exact releases

[Decision index](README.md) · [Detailed specification](../10-privacy.md)

**Status** — Design direction · **Review date** — 28 December 2026

## Context

The brief requires exact eligible counts and a refusal below ten. Prior answers can reveal small populations by subtraction.

## Decision

Use a single release service for web, CLI, exports, saved results and any assistant. Enforce the minimum, complementary suppression, relevant overlap checks, audience history and serialized decisions.

## Alternatives considered

A frontend-only rule leaks values through payloads. Per-user checks miss shared releases. Randomly altering counts changes the required study answer and lacks a defensible privacy budget on its own.

## Consequences and checks

Release history becomes sensitive infrastructure. Pairwise checks reduce a defined class of risks without proving full privacy. Withhold unsafe or unevaluable combinations. Formal differential privacy is outside this contract.
