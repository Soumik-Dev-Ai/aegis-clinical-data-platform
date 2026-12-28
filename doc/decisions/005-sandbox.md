# ADR-005 · Separate file inspection from trusted processing

[Decision index](README.md) · [Detailed specification](../09-security.md)

**Status** — Design direction · **Review date** — 28 December 2026

## Context

The import surface accepts externally supplied CSVs and archives. Even an authentic synthetic dataset may be damaged. An unsupported scan cannot establish safety.

## Decision

Place bytes in private quarantine. Bind applicable scans and sandbox findings to a specific version. Restrict each inspection environment and approve only the complete manifest. Target ClamAV locally and GuardDuty plus Fargate on AWS.

## Alternatives considered

In-request parsing is convenient but ties upload resource exhaustion to the serving process. Extension checks alone miss content mismatches. A public scanner would disclose the material to another party.

## Consequences and checks

There is a real availability and cost trade-off. Scanning outages hold imports. Operators need health checks, freshness monitoring and controlled resumption. Report the isolation differences between local and hosted runs.
