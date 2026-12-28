# System architecture and trust boundaries

> Use one versioned definition and release service for CLI, API, browser and reports. Keep verification independently implemented. The [current data flow](30-clinical-questions.md) and [five work orders](../tasks/plan.md) govern changes across components.

[Documentation index](README.md) · [Decision records](decisions/README.md)

## Design

Aegis uses a modular Django application for identity, dataset metadata, research definitions and authorization. Background workers handle large jobs. Untrusted file inspection runs in a disposable restricted environment. Each component gets only the access its job requires. The deployment target is a web service and an equivalent local processing command for evaluation.

```mermaid
flowchart TB
  Browser["React client"] -->|HTTPS| API["Django + REST API"]
  CLI["Folder command"] --> UseCases["Import and research services"]
  API --> UseCases
  UseCases --> DB[("PostgreSQL · metadata and protected snapshots")]
  UseCases --> Queue["Durable job queue"]
  Browser -->|Scoped transfer| Q[("Private quarantine")]
  CLI --> Q
  Q --> AV["Malware scanner"]
  AV -->|Clear version| S["Disposable sandbox"]
  S -->|Validated manifest| Broker["Approval service"]
  Broker --> Bronze[("Approved source version")]
  Queue --> Worker["Restricted processing worker"]
  Bronze --> Worker
  Worker -->|Polars| Silver[("Protected staging data")]
  Silver --> Candidate["Sealed private candidate"]
  Candidate --> Cert["Certification service · required checks"]
  Cert -->|Eligible and approved| Publish["Atomic activation"]
  Publish --> DB
  DB -->|Authorized published snapshot| Primary["SQL cohort evaluator"]
  DB -->|When required| Verify["Independent reference evaluator"]
  Primary --> Compare["Private result + verification evidence"]
  Verify --> Compare
  Compare --> Release["Disclosure policy + release ledger"]
  Release -->|Safe response only| API
```

Arrows describe data dependencies. Certification invokes the same required primary and reference checks on sealed inputs through a service-only path. No candidate result passes directly to disclosure. The queue routes both inspection and processing tasks. A worker cannot read an unapproved upload merely because it received a message. The CLI uses the same security, rules and publication services as the API. It cannot bypass scanning or suppression.

## Module responsibilities

| Module | Owns | Boundary |
|---|---|---|
| Identity | Users, sessions, MFA, invitations | Establishes identity, never grants implicit research access |
| Workspaces | Membership, roles, projects, grants, policies | Computes scope for every operation |
| Imports | Sessions, manifest, version lineage | Owns object references and quotas |
| Inspection | Scan events, parser findings, resource limits | No clinical query credentials |
| Transformation | Row rules, terminology, normalization, protected dates | Reads the approved version only |
| Publication | Integrity checks, snapshot pointer and retention | Only verified data can become active |
| Research | Validated definition, execution plan and private cohorts | Cannot release raw results |
| Verification | Independent evidence and discrepancy status | Reports safe outcomes, restricts internal comparisons |
| Disclosure | Minimum count, prior releases and output checks | One decision boundary for all channels |
| Reports | Approved result, methodology and version references | Reauthorize retrieval and exports |
| Operations | Audit, job health, backups, runtime configuration | Sanitized telemetry only |

## Data planes

1. **Control plane.** PostgreSQL records accounts, workspace scopes, file references, job state and policies. The API creates a job rather than parsing hundreds of megabytes in a web request.
2. **Untrusted input.** Quarantine storage, scanner and sandbox handle originals. Only the approved object version can be promoted. The protected processing service also validates the manifest and any normalized handoff.
3. **Restricted analytics.** Bulk transformation uses Polars. Temporary Parquet artifacts may support independent evaluation. PostgreSQL holds the published relational data. DuckDB can read immutable files inside an individual job. No shared, multi-writer DuckDB file.
4. **Release plane.** SQL and the reference evaluator produce restricted membership sets. Approval yields a minimal count, a safe explanation or a generic withholding response. Access to an artifact never implies permission to view its source.

## Two different publication events

**Dataset publication** activates an immutable snapshot after security, reconciliation, referential, normalization and privacy checks. A challenge-profile run also needs sufficient evidence and independent verification on a [sealed candidate](11-research.md). Only the certification service evaluates the candidate before activation. Ordinary research is restricted to authorized published snapshots. **Research release** evaluates the specific question and current audience, including prior releases. A verified dataset does not automatically make every count releasable.

Use one transactional update for the active snapshot reference and job status after durable artifacts exist. Out-of-transaction object writes use unique private staging keys and cleanup for abandoned attempts. Keep the preceding valid snapshot readable. Do not claim an atomic PostgreSQL transaction also covers S3.

## Concurrency and reproducibility

- Commit the job record and its pending queue notification together. A dispatcher may retry delivery. Jobs claim the specific run and stage once, keep a lease and heartbeat, and check cancellation before checkpoint or publication.
- Bind work to the workspace, object version, snapshot and ruleset. Recheck the current principal and policy when delayed jobs start and again before release. The authorized service retrieves job state by opaque reference.
- Retry with bounded backoff for transient unavailability. Invalid inputs need correction. An expired lease cannot publish over a newer attempt.
- Apply the full [execution and cache contract](12-interfaces.md), including data-grant scope, key generations and verifier dependencies. Do not reuse an old release approval as current authorization.
- Record a release and its disclosure history together, then return the approved artifact. Two simultaneous requests sharing a disclosure scope must see consistent history.

See [dataset lifecycle](07-ingestion.md), [research](11-research.md) and [privacy](10-privacy.md) for the exact gates.

## Contention and failure isolation

Give interactive work and bulk imports separate capacity reservations. Dispatch an uncertain or expensive count through the same durable execution used by the interactive path. Keep the private computation, evidence verification and public delivery decisions distinct. A queue retry never inherits a prior viewer's permission.

Compute proposed disclosure comparisons outside the critical section. Commit only if the scoped history version, current authorization, policy and snapshot remain valid. Measure time waiting for the lock separately from time holding it. A shared disclosure boundary remains one boundary under load. The [review record](19-resolutions.md) gives the rationale and links to the acceptance cases.

## Optional AI service boundary

In [A2](28-ai-quality.md), a trusted application worker reads a finalized diagnostic summary and enforces authorization and external disclosure. A separate bounded worker queue passes a minimal structured task to an API router. The router maintains a qualified provider catalog and returns untrusted presentation choices. The trusted application validates and renders approved facts. Keep private storage, scanner, import, publication and research execution independent of provider traffic. F1 can reuse the router with an independent task, permission and release contract. Only F1 may interpret research impact.
