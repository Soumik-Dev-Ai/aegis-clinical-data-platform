# CLI and API contracts

> For the upgrade use the [shared interface contract](30-clinical-questions.md#integration-contract). Extend existing workspace routes with compatible typed definitions. Preserve earlier versions, preview grouping and effective units, and reject lossy conversion. T14 compares all clients.

**Connected implementation.** See [current route mappings](27-core-integration.md), [Django routes](../backend/aegis/urls.py) and the [live adapter](../frontend/src/service/live.ts) before using the historical proposals below.

[Documentation index](README.md) · [Research semantics](11-research.md) · [Authorization](05-identity.md)

**Implementation boundary.** Use the [C1 API walkthrough and local intake client](../backend/README.md) for the current routes. The implemented upload API uses workspace-qualified paths. The single-command research workflow and other examples below describe proposed contracts for later development. No hosted API is claimed.

## One-command folder contract

```text
python -m aegis run --data-dir "C:\path\to\coherent-clinical-data-csv"
```

The user supplies a directory with the four named files, in any valid location. Quote paths containing spaces. The command must accept a different compatible folder without code changes. It must not default to the developer's data, automatically download examples, silently start a remote upload or hardcode a patient list.

A configured local environment needs the pinned runtime, database, isolated inspection capability, current scanner, private artifact storage and protected keys. The local entry point should perform a preflight and provide a safe, specific missing-service diagnostic. Launching or bootstrapping required local services is an implementation responsibility. A one-command claim requires testing on a clean environment with documented prerequisites.

The command binds a local workspace, reads the selected input through the import contract, checks the official template, verifies, publishes if permitted and emits safe aggregate findings and artifact references. No raw CSV, absolute private source path, key, offset, patient-level membership or suppressed result in routine output. Return success for a correctly completed, safely suppressed calculation. Distinguish input, infrastructure, verification and authorization failures in the status.

A rerun with the same authorized inputs can reuse verified artifacts. A changed source or ruleset creates a new identity. The CLI and web path must make the same eligibility and suppression decisions for equivalent policies.

## HTTP conventions

**Adapter rule.** W below stands for `/workspaces/{workspace_id}` relative to `/api/v1`. Expand it before making a request. Existing C1 operations use the [implemented exchange table](25-feature-integration.md) and [Django URL definitions](../backend/aegis/urls.py). Unimplemented operations are proposals. Never probe an alternative route on a failed write. Freeze later routes with the client owner before C3.

Browser calls use verified sessions with CSRF protection for mutations. All paths below are relative to `/api/v1`. Use opaque resource references. Workspace selection must be checked against the current membership. Never put raw clinical identifiers or secrets in a URL. Use bounded pagination, request size limits and explicit allowlists.

| Method and path | Inputs | Authorized response |
|---|---|---|
| POST `/auth/signup`, `/auth/login`, `/auth/verify`, `/auth/recover` | Appropriate identity or verification challenge | Generic account action or protected session, no user enumeration |
| POST `/auth/logout` | Current session | Revoked session |
| GET `/workspaces` and POST `/workspaces/{id}/invitations` | Membership context, or intended recipient, role and expiry | Authorized workspace list or invitation status |
| POST `W/uploads` | Declared source, purpose, synthetic flag, profile, file sizes and digests, name or dataset_id | Expiring restricted transfer session |
| POST `W/uploads/{id}/complete` | Empty JSON object after the verified receipts are present | Accepted inspection job or existing state. No automatic publication. |
| GET `W/datasets`, `W/datasets/{id}` | Authorized scope | Dataset metadata and versions on detail. Future pagination and snapshot fields require contract tests. |
| GET `/datasets/{id}/capabilities` | Snapshot and intended question type | Safe supported operations and limitations |
| GET `W/uploads/{id}`, `W/runs/{id}/quality` | Original importer for receipts, authorized operator for quality | Progress, stage and permitted metrics |
| POST `W/uploads/{id}/cancel` or `W/uploads/{id}/retry` | Authorized importer and eligible state | Current import ID and new status |
| POST `/snapshots/{id}/publish` | Approval and expected previous pointer | Published reference or conflict |
| GET `/concepts` | Clinical domain and bounded search term | Approved catalog matches, no patient counts |
| POST `/research/validate` or `/research/explain` | Typed definition | Safe validation and plain-language interpretation |
| POST `/research` or `/research/{id}/versions` | Definition and optional parent revision | Immutable definition reference |
| POST `/query/count` | Supported definition and snapshot | Approved unique count, withheld result or accepted job |
| POST `/research/{id}/execute` | Revision, snapshot and requested verification | Execution reference |
| GET `/executions/{id}/result` | Current authorized audience | Current release decision and permitted data |
| POST `/executions/{id}/verify` | Existing eligible execution | Reference verification job |
| GET `/executions/{id}/report` or `/executions/{id}/reproducibility` | Authorized execution | Approved report or safe reproduction metadata |

### Illustrative request body for the challenge

```json
{
  "snapshot_id": "example-snapshot",
  "population": "distinct_patients",
  "diagnosis": {"system": "SNOMED_CT", "code": "44054006", "timing": "any"},
  "exposure": {"ingredient": "metformin", "occurrence": "first_recorded"},
  "age": {"at": "exposure", "min_years": 18},
  "observation": {
    "system": "LOINC", "code": "4548-4", "unit": "%",
    "operator": ">", "value": "5.7",
    "relative_to": "exposure", "min_days": 1, "max_days": null,
    "min_events": 1
  }
}
```

Use a decimal string to avoid changing threshold precision in transit. Single-domain queries omit unrelated sections. At least one supported clinical filter is required. A relative time or event-age filter requires its reference definition. Reject contradictory bounds, non-finite numbers and unknown properties. A single qualifying lab event must satisfy all lab predicates.

### Release response

An approved response supplies `status`, integer `count`, opaque execution reference, snapshot reference and verification scope. Only include approved methodology fields. A suppressed response has a uniform shape.

```json
{
  "status": "suppressed",
  "message": "Result withheld under the applicable privacy policy."
}
```

No hidden numeric value or distinct below-threshold errors. Use the same meaning across all channels. A withheld export returns the safe status without a file. A check that cannot finish is a service or verification failure, never a research answer.

## Handling retries and errors

| Situation | Proposed behavior |
|---|---|
| Valid synchronous result or safe suppression | 200 with clear status |
| Accepted background work | 202, status reference and retry guidance |
| Malformed body / invalid or unsupported question | 400 / 422, safe field path and constraint |
| Missing identity / denied capability | 401 / 403. Use uniform 404 for undiscoverable resources. |
| Snapshot or state changed | 409, preserve draft and request refresh |
| Transfer too large / unsupported type | 413 / 415 before processing |
| Quota exceeded | 429 with bounded retry guidance |
| Privacy or scanning service unavailable | 503 or pending quarantine state, no protected result |

For retryable writes use an idempotency key scoped to principal, workspace and operation. Identical requests return the original operation ID. Reusing a key with different content is a conflict. A replayed reference still requires current access. Keep responses private and avoid sensitive client-side caches. Validate documented examples and authorization errors against generated OpenAPI before describing the contract as shipped.

## Page operations and identifiers

The following resources also use `/api/v1` and the same access, CSRF and idempotency requirements. List responses use opaque workspace-bound cursors, default 25 items and maximum 100. Never place a secret invitation or ticket in a query string.

| Operation | Contract | Result or conflict behavior |
|---|---|---|
| Organization and expanded privileges | POST `/workspaces`, POST `/workspaces/{id}/privilege-requests`, POST `/privilege-requests/{id}/decide` or `/appeal` | Limited workspace or scoped review record. Independent reviewer required for a decision. |
| Invitations | POST `/invitations/accept` with token, POST `W/invitations/{id}/revoke` | Check verified recipient on acceptance, grant authority on revocation. One transition wins. |
| Governance | PATCH `/workspaces/{id}/policy`, POST `/workspaces/{id}/ownership-transfers`, POST `/ownership-transfers/{id}/accept` | Require expected revision and reauthentication. Confirm new owner eligibility and preserve an active owner atomically. |
| Membership and grants | DELETE `/workspaces/{id}/members/{member}`, POST `/grants/{id}/renew` or `/revoke` | Protect last owner, refresh authorization generation, require separate renewal decision. |
| Transfer recovery | GET `W/uploads/{id}`, POST `W/uploads/{id}/parts/authorize`, PUT `W/uploads/{id}/parts`, POST `W/uploads/{id}/cancel` | Return receipts, renew eligible permissions, retransmit or cancel under [transfer rules](07-ingestion.md). |
| Retention | DELETE `W/datasets/{id}` with confirmation. Archive operation is proposed. | C1 suspends access and returns 202 for cleanup. Version preconditions and full snapshot dependency checks belong to later integration. |
| Runs and reports | GET `/runs`, `/reports`, `/reports/{id}` | Scope by membership, project and version. Return only authorized summaries. Reassess disclosure before returning content. |
| Execution status | GET `/executions/{id}`, POST `/executions/{id}/cancel` | Progress, terminal state or cancellation request. Retrieve results separately under fresh authority. |
| Report delivery | POST `/reports/{id}/tickets`, POST `/downloads` with ticket in body | Enforce one-use redemption, fresh release checks and [stream revocation](05-identity.md). |

Path suffixes in the same row share the preceding parent resource. A processing run identifies an import attempt family. A research execution identifies a question revision applied to one snapshot. Runs lists both with a type tag and separate references. An execution points through its snapshot to the producing run. Never substitute IDs across types. A work item points to exactly one owner operation. Retry attempts retain the operation ID. An intentional new execution receives a new ID, even for a repeated definition.

### Response precedence for counted results

**TEST-R16.** Evaluate in order. Return the first applicable outcome. HTTP status describes the request. The CLI presents the same decision category and returns success only for a completed approved or safely withheld result.

1. Require identity (401), resource visibility (404 if undiscoverable) and access (403 if visible but forbidden). Never expose validation or job details to an unauthorized viewer.
2. Reject malformed transport (400) or invalid and unsupported definitions (422). Check expected snapshot and revision (409 on stale, withdrawn or unpublished state). Never silently substitute a newer snapshot.
3. For an authorized, supported request with insufficient evidence, return 422 with `evidence_unavailable` and a safe domain-level limitation. If the reason would disclose membership, disable that capability consistently across the affected domain. Only operators see specific affected rows.
4. If required work is pending, return 202 with status reference. A completed verification disagreement blocks delivery with 409 `verification_failed`. A required service that cannot establish a safe decision returns 503. Never substitute zero.
5. A complete calculation with an unsafe release returns 200 `suppressed`, including a real zero. Otherwise return 200 with only approved fields. A failed privacy dependency takes precedence over suppressing an apparently small value.

### Interactive versus queued work

**DEC-R29.** Validate and explain without scanning patient rows. The interactive count endpoint admits only supported ungrouped counts with at most 12 predicates, a pinned published snapshot, current statistics, an available interactive slot and an estimated primary cost of at most 750 ms. Use the p95 of the latest 100 successful primary timings in the last 24 hours for the same engine build, snapshot, policy scope and query family. Require at least 30 observations, including queued computations and excluding cache hits. Invalidate estimates on material data, index or worker changes or repeated timeouts. Until calibrated, unknown cost goes to the queue. These initial limits govern scheduling, never the answer.

Always queue full certification, independent rechecks, report generation, saved research execution, imports and over-budget counts. An existing valid attestation can satisfy the certification requirement for the exact same dependencies. Unsupported operations remain 422. Quota exhaustion returns 429 with retry guidance. Reserve worker capacity for short jobs and cap each principal at one active and four queued research executions by default.

Persist the execution, idempotency key, request digest and deadline before work. Allow one owner lease at a time. At one second of interactive work, return 202 against the same execution. Let an active worker finish under its lease or confirm cancellation before scheduling a replacement. Never run two owners concurrently. A unique completion record prevents double release. A lost lease cannot commit. Stop background attempts at the [configured deadline](13-operations.md) and expose a safe failure category.

Poll the authorized status reference after two seconds by default. Honor Retry-After and back off with jitter to 15 seconds. Stop on a terminal state, sign-out or loss of access. On 409, refresh the exact dependency and preserve the draft. Ask for an explicit new execution if inputs changed. Never automatically resubmit a verification mismatch. Retain write idempotency records through completion and for at least 24 hours afterwards.

### Restricted computation cache

**DEC-R31.** The evaluator may reuse restricted computation for up to 15 minutes by default, bounded by the shortest applicable retention or validity period. Key it by workspace, project, effective data-grant scope and generation, snapshot digest, normalized typed definition and semantic revision, profile, rules, dictionary, key generations, engine build and verification mode and build. Separate unverified and certified results. Cache only the minimum restricted evidence needed, encrypted and inaccessible to browsers. Never cache a reusable release permission.

On every hit, check current identity, capability, snapshot state, dependencies and verifier evidence. Feed the proposed result through the [live disclosure transaction](10-privacy.md), even when the previous request was approved. A changed audience, channel, history or stricter floor can change the response. Revocations, withdrawal, deletion, policy or dependency changes invalidate affected entries and tickets by generation immediately, with physical eviction tracked separately. Expiry makes a miss. Unavailable authorization or history blocks delivery. Exclude candidate results and private responses from CDN, browser and service-worker caches.

## Optional A2 quality API

[Request, response and failure contract](28-ai-quality.md) extends the existing import quality read with optional capabilities. Under that exact workspace and import path, POST to explanations to request analysis and GET an opaque explanation ID to poll. Scope cancellation, preset questions and protected delivery to the same report. Bind idempotency to evidence and intent. Reject client-supplied mode, model, provider, raw content or role. Require existing authentication, CSRF for mutations and current authorization on every operation. Keep the CLI and old clients working with no AI configuration. These routes are proposals.
