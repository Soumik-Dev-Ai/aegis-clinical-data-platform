# ADR-013 · Separate activation, evidence, verification and disclosure

[Decision index](README.md) · [Research gates](../11-research.md) · [Release policy](../10-privacy.md)

**Status** — Design direction. Clarifies [ADR-006](006-publication.md), [ADR-009](009-verification.md) and [ADR-010](010-disclosure.md).

## Context

The challenge requires verification before activation. The ordinary research interface accepts only published snapshots. A rejected early prescription can leave every row accounted for while making the first exposure uncertain. Even a correct result can expose a small group through a prior release.

## Decision

Seal the private candidate after structural checks. Authorize a dedicated service to evaluate the exact candidate and record the required evidence. Challenge activation requires sufficient evidence and independent agreement. Ordinary activation can retain documented limits on affected questions. A user's result must separately satisfy current access and the disclosure policy at delivery.

## Alternatives considered

Opening staging tables to researchers weakens the publication boundary. Requiring the challenge to pass for every ordinary import unnecessarily blocks unrelated supported questions. Treating verification as permission to share ignores audience and disclosure history. Recomputing everything on every read adds cost while leaving authorization races unresolved.

## Consequences and checks

A failed candidate preserves the last valid active pointer. Evidence and cached computation need explicit dependency versions. More states must be visible to operators. Only safe status categories reach researchers. [Cases G13–G17](../14-verification.md) cover stale attestations, missing evidence, timing, revocation and reuse.
