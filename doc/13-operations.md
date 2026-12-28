# Operations and deployment design

> Parts 3 and 5 require measured cold and warm runs, resource ceilings, concurrent workloads, restoration and rollback. Record numerical targets before running [the verification protocol](../tasks/acceptance.md#verification-protocol-and-measurements).

[Documentation index](README.md) · [Security](09-security.md) · [Verification](14-verification.md)

## Supported operating contexts

| Context | Intended shape | Boundaries |
|---|---|---|
| Local evaluation | Python 3.12 target, Docker Compose, PostgreSQL, local private storage, Celery with Redis, ClamAV and restricted processing | User-selected synthetic folder, local keys and sanitized outputs. Confirm scanner availability and signature freshness. |
| Staging | Isolated deployment matching the production service boundaries | Separate identities, storage, credentials, test fixtures and release ledger |
| Hosted | HTTPS ingress, containerized Django API and isolated workers, Amazon RDS PostgreSQL, private S3 storage, GuardDuty, SQS, KMS and Secrets Manager | Authenticated research, private storage, separate application and scanner roles, bounded quotas |

AWS is a design target. No cloud account, domain, cost approval, deployed service or uptime is documented as verified. The system must never enable hosted transfer implicitly during local judging.

## Runtime configuration

Keep configuration outside source control. Validate it on startup and expose safe readiness reasons. Record configuration version and capabilities without secrets.

| Setting family | Validation |
|---|---|
| Runtime and origin | Deployment environment, trusted hosts/origins, public HTTPS origin, secure cookies, debug disabled outside development |
| Database | Private endpoint, TLS, restricted role, ownership policy, schema compatibility, connection and query limits |
| Storage | Distinct quarantine, approved, scratch and report policies, encryption, expiry and access logs |
| Inspection | Supported scanner, signature policy or service status, timeout, supported formats and applicable limits |
| Processing | Broker identity, worker concurrency, task lease, memory and disk ceilings, retry and dead-letter policy |
| Privacy | Minimum floor 10, policy version, permitted export types, protected history availability and key references |
| Identity | MFA and session policy, verification sender configuration, recovery expiry and approved return routes |
| Observability | Environment, build version, trace settings, redaction, protected retention and alert recipients |

Use separate credentials for database, application sessions, scoped storage, linkage, date shift, email and operational services. Secrets are never supplied in the submitted package. Encrypt transfers, stored objects, temporary data where applicable, database volumes and backups. Restrict key-use permissions by purpose. Manage rotation and emergency revocation with audit. [KMS rotation behavior](https://docs.aws.amazon.com/kms/latest/developerguide/rotate-keys.html).

## What to monitor

- **Service:** liveness, availability, error category, p50/p95/p99 latency, active requests and saturation. A live process can be unready for protected releases.
- **Processing:** queue age, job time by stage, records per second, memory, temporary disk, lease expiry, cancellation latency and retries.
- **Inspection:** pending and blocked uploads, engine availability, signature age, incomplete scans, sandbox termination and cleanup.
- **Correctness:** reconciliation mismatches, unrecognized unit classes, mapping coverage changes, protected orphans and independent verification failures.
- **Privacy:** release service availability, withheld decisions, access denials, unsafe comparison attempts and policy changes. A withheld query alone is normal.
- **Storage and cost:** quarantine growth, incomplete transfers, orphaned artifacts, version count, backup size and per-workspace quota utilization.

Use structured events containing timestamp, action, actor reference, resource reference, workspace, policy version, sanitized outcome and correlation ID. Never include source rows, original identifiers, exact suppressed results, keys, cookies or untrusted prompts. Restrict audit readers and append permissions. [OWASP logging guidance](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html)

## Failure playbook

| Observation | Contain and diagnose | Recovery evidence |
|---|---|---|
| Malware or untrusted artifact | Block manifest, restrict object use, review version and incident metadata | All dependent jobs stopped or isolated. Corrected import has independent clearance. |
| Scanner offline | Hold quarantine, check service and update status | Reinspect exact pending versions and verify outcome binding |
| Worker heartbeat lost | Expire the lease, protect current snapshot, review limits | Retry idempotently and reconcile without duplicate publication |
| Verification mismatch | Withhold affected result and snapshot approval, preserve protected references | Reproduce with retained artifacts, review rule assumptions and rerun independent checks |
| Suspected account compromise | Revoke sessions, restrict actions and investigate activity | Verified identity recovery, reset affected factors and review releases |
| Privacy boundary failure | Suspend affected releases, invalidate unsafe caches and links, preserve restricted evidence | Re-establish controls, check prior releases and validate regression cases before reopening |
| Storage or database loss | Isolate failed environment and restore into a restricted target | Validate data, ownership, version pointers, keys and disclosure history together |
| Tenant isolation failure | Restrict affected workspace paths immediately | Verify application, database, cache, worker and object retrieval tests on the deployed identity |

## Recovery invariants

Back up authorized data and metadata according to retention policy. Keep access to required key versions separate from backup contents. Document recovery time and maximum tolerable data loss with the operator, then measure them in a restore exercise. No objectives are claimed here.

After restore, reconcile job attempts against published artifacts, apply current revocations and deletion records, verify ownership policies, and check release history against already issued reports. An older disclosure ledger can permit unsafe repeat releases. Keep sensitive release disabled while consistency is uncertain. Retired datasets must not reappear after a restore.

## Supply chain and service limits

Use locked dependencies, reviewed changes, automated tests and dependency, secret, static and container checks. Proposed tools include uv, Ruff, mypy, Pytest, Playwright, Locust, pip-audit, Bandit, Semgrep, Trivy and Gitleaks. Docker and infrastructure configuration should be reproducible. OpenTelemetry and CloudWatch are candidate telemetry integrations. Security results must identify the assessed build and unresolved findings. Infrastructure templates are design choices, not authorization to provision paid resources.

## Qualification record for a deployment

Operations owns a versioned record for each local or hosted environment. Mark each capability available only when its dependencies are healthy. Keep the actual measurements and failure evidence separate from [proposed targets](14-verification.md).

- **Runtime.** Confirm supported OS, architecture and CPU features. Import the actual Polars build and run a tiny in-memory projection and aggregate with known integer output. Exercise database connectivity, transaction rollback, current tenant role, queue delivery and private object access. An empty architecture identifier or failed native operation makes the affected worker unavailable. Never disable CPU checks.
- **Inspection.** Verify the [resource profile](09-security.md) against current scanner settings and full scan evidence. Test permitted boundary inputs, one unit over each limit, scanner skip and failure, incomplete extraction and cleanup. Check actual resident memory, scratch, CPU time, elapsed time, signature freshness and queue wait with competing work. Keep unsupported profiles unavailable.
- **Capacity.** Measure a user-authorized complete import, then concurrent workloads on the exact worker allocation. Record peak aggregate memory and disk including runtime overhead. Reserve at least 25% of host memory and scratch for headroom as an initial policy. Lower concurrency or increase capacity when reservations do not fit. Never increase a per-file safety limit in response to an upload alone.
- **Research.** Record cost estimates versus observed service time, stale statistics, interactive fallbacks, queue age, cancellations, lease conflicts and cache invalidation. Set a provisional background research limit of 10 minutes per attempt and two attempts total for transient failures. Never retry an incorrect result as a way to obtain agreement.
- **Disclosure.** Record wait, comparison and transaction duration separately by opaque disclosure scope. Report retries on stale versions, aborted transfers and failures to verify history without logging memberships or rare counts. During restore, keep release disabled until the key generation and committed history agree.
- **Change control.** Operations and the security reviewer sign the tested profile, build, environment, approved ceilings, evidence references and expiry. Requalify after material changes. Store the previous safe configuration for rollback. Review drift thresholds with the data steward using known benign changes and confirmed incidents.

Do not claim workload capacity, malware coverage, recovery time or production readiness from the [simulation](simulation/README.md). A failed capacity trial can reduce advertised limits. It cannot waive an integrity or privacy check.

## Optional hosted model operations

Before [A2 activation](28-ai-quality.md), register approved API adapters, region and processing policies, secret references, budgets, refresh windows, quality evaluations and emergency switches. Demonstrate eligible routes at two independent providers, interruption recovery and complete local fallback. Never select a production model by name in code. Monitor validated completions, queue saturation, outages, timeouts, spend and rejection categories without recording model payloads. Stop dispatch on policy changes, fence stale completions, revoke affected tickets and rerun Core after rollback. No AI dependency belongs in Core readiness checks.
