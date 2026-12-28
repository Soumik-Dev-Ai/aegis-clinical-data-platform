# ADR-007 · Make jobs idempotent and permission aware

[Decision index](README.md) · [Detailed specification](../04-architecture.md)

**Status** — Design direction · **Review date** — 28 December 2026

## Context

Imports exceed the useful lifetime of a synchronous request. Multiple workers can receive duplicate notifications or attempt to finish after cancellation.

## Decision

Use Celery with Redis for local orchestration and an SQS transport target on AWS. Keep authoritative state in PostgreSQL, lease attempts, validate checkpoints, and protect the publication effect with transaction checks.

## Alternatives considered

Synchronous requests simplify a small script but block web capacity and complicate cancellation. Trusting exactly-once delivery would permit duplicated results when a message is redelivered.

## Consequences and checks

Test broker-specific retry and visibility behavior. Recheck grants on consumption. Monitor lease expiry, backoff and dead letters. [SQS delivery model](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/standard-queues-at-least-once-delivery.html).
