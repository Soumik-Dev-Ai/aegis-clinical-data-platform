# Security and sandbox specification

> Dictionary and alias imports require the same quarantine and lineage as clinical sources. Search text, uploaded descriptions and model output remain untrusted. Part 5 verifies the outbound quality contract at a controlled sink before live qualification. See [T01, T19 and T21](../tasks/acceptance.md).

[Documentation index](README.md) · [Permissions](05-identity.md) · [Disclosure](10-privacy.md) · [Incident handling](13-operations.md)

## Trust policy

All external bytes, metadata, user text, filenames, query parameters and optional model outputs are untrusted. Grant the minimum permissions necessary, validate at service boundaries and deny sensitive actions when required checks are unavailable. A completed transfer is not permission to parse in the main application. A scan reporting no detected threat is one control and cannot prove harmlessness or synthetic origin.

## Security boundary for one import

1. Authenticate and check role, workspace, project, limits and the expected four source roles. Issue short-lived scoped upload authorizations to private quarantine. Generate server-side names. Never construct a host path from a user filename.
2. Record immutable object identity, file role, size, checksum and owner. Verify that trusted scan events correspond to that exact version. Reject replays or replacements that would reuse a previous approval. Enforce type by content and parser behavior as well as extension.
3. Run private malware inspection. Local target is ClamAV with a monitored FreshClam signature database. AWS target is GuardDuty Malware Protection for S3. Keep engines configurable. Do not submit data to public scanners or external language models.
4. Inspect archive structure and parse in a disposable restricted environment. Treat extracted files as untrusted. Bound streaming decompression. Reconcile all required members and their inspection evidence.
5. Validate the structured findings outside the sandbox. Only the approval service can mark a specific manifest eligible for processing. If the approved bytes change, invalidate authorization and rescan. Destroy temporary resources after use or timeout.
6. Revalidate schema and resource limits in any service that consumes the approved artifact. Keep patient linkage and pseudonymization secrets out of the sandbox. Never run uploaded content.

[OWASP upload guidance](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html) · [ClamAV signatures](https://docs.clamav.net/manual/Usage/SignatureManagement.html) · [GuardDuty status semantics](https://docs.aws.amazon.com/guardduty/latest/ug/monitoring-malware-protection-s3-scans-gdu.html)

### Scan decisions

| Condition | Required result |
|---|---|
| All required objects inspected with no threat detected | Proceed to structural and content checks |
| Threat detected | Block, restrict object access and open a sanitized incident |
| Unsupported or encrypted content | Block and request supported source |
| Missing event, stale signatures, skipped scan, access denied, timeout or service failure | Remain quarantined. Retry appropriate transient failures. No bypass. |
| Manifest, checksum or object version mismatch | Reject stale decision and require new inspection |
| Suspicious unstructured text or statistical anomaly | Isolate for appropriate review, preserve uncertainty and keep untrusted text away from AI |

Monitor scanner availability, signature freshness, queue delay, resource limits, duration and outcome categories. A reviewer cannot mark an unscanned file as malware-free.

## Isolation profile

- Fresh non-root restricted container per job. Read-only application and input, bounded private scratch space, no privileged mode, no host mounts, no container-management socket and no unrelated files.
- No production database connection, signing keys, other tenant data or general outbound internet. Allow only the necessary, scoped input/output channel. Separate scanner update permissions from untrusted parsing.
- Enforce byte, expanded byte, ratio, member, column, field, process, CPU, memory, scratch and elapsed-time limits. Apply actual measured quotas during processing, independent of declared archive metadata. Record the limit policy version.
- ZIP profile accepts one set of the four CSVs at root or in a supported single enclosing folder. Refuse nested or encrypted archives, links, unsafe or duplicate normalized paths, unexpected executable members and ambiguous filenames. Stop cleanly on budget exhaustion.
- For cloud isolation, use independently restricted Fargate tasks and narrowly scoped identities. A local container has a different isolation boundary. Document any control gap. [AWS task roles and isolation](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task-iam-roles.html)

## Threat register

| Asset and risk | Preventive control | Detection and response |
|---|---|---|
| Identity misuse | MFA, secure sessions, reauthentication, throttling | Alert on abnormal logins, revoke sessions and review activity |
| Cross-workspace data | Current grants, matching ownership keys, PostgreSQL row policies, scoped caches and jobs | Isolation regression tests, restrict access and investigate |
| Malicious uploads | Quarantine, scan, restricted parsing, allowlist | Block and retain only authorized incident evidence |
| Resource exhaustion | Storage quotas, job limits, backpressure and timeouts | Monitor saturation, isolate offending job, protect other tenants |
| Misleading data | Provenance, validated mappings, reconciliation and distribution comparisons | Review drift rather than assume malicious intent |
| Unauthorized query | Typed allowlist, parameter binding, bounded plans, read-restricted service | Refuse, log safe decision and monitor repetition |
| Disclosure by subtraction | Shared release history, small-count and related-cell controls | Withhold, investigate overlap and evaluate affected releases |
| Sensitive telemetry | Structured allowlist and restricted log access | Automated leakage checks, isolate affected logs and rotate exposed secrets |
| Dependency or build compromise | Locked dependencies, review, secret, package and image checks | Record build identity, isolate suspect artifact and restore verified build |
| Deletion or corruption | Role checks, versioning, encrypted backups and restore exercises | Verify restored snapshot, roles, keys and release history |

## Application controls

HTTPS, secure cookies, CSRF protection, explicit trusted origins and content security policy. Encode untrusted values for their rendering context. Enforce authorization in the service and at resource retrieval. Use parameterized database operations and enumerated identifiers/operators. Block arbitrary SQL and filesystem access. Use generic public errors with a correlation reference.

For PostgreSQL, use a restricted request role without superuser, BYPASSRLS or normal table ownership. Enable appropriate row-level policies, force policies for owners where necessary and test actual deployment roles. Set workspace context from verified membership per transaction. Missing scope denies access. Test two workspaces on the same recycled connection. Scope job queues, object keys, report retrieval and caches as carefully as SQL. [PostgreSQL row security](https://www.postgresql.org/docs/current/ddl-rowsecurity.html) · [OWASP tenant guidance](https://cheatsheetseries.owasp.org/cheatsheets/Multi_Tenant_Security_Cheat_Sheet.html)

## Untrusted instructions and exports

Scan unexpected instruction-like text and suspicious hidden characters as review signals. Legitimate clinical descriptions may contain instructions. Do not remove evidence automatically or claim a detector can find every case. Imported text cannot direct application behavior. The core has no dependency on a model.

An optional assistant could propose a typed definition using approved terminology only. Keep raw rows, arbitrary descriptions, filenames, unrestricted tools and credentials out of its context. Validate the proposal independently, let the researcher confirm, and apply ordinary permissions, query limits and disclosure checks. Use only approved results for explanations. [OWASP prompt injection guidance](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html)

Build exports from approved fields. Never forward raw formulas, CSV contents or user-controlled labels into executable spreadsheet cells. Prefer controlled labels, typed text cells and safe output encoding. Quoting alone cannot guarantee safety in every spreadsheet product. [OWASP CSV injection](https://community.owasp.org/attacks/CSV_Injection).

## Evidence and limitations

Retain sanitized scanner status, engine/signature or service version where available, object-version binding, stage outcome, policy and reviewer. Record unavailable checks explicitly. No claim of malware immunity, anonymous data, formal privacy guarantees, regulatory compliance or readiness for actual patient records follows from this design.

## Enforced resource envelope

**DEC-S09.** Profile sandbox-v1 defines provisional ceilings per import. These values give the expected four-file workload room for inspection. They are design inputs pending measurement on the actual user-supplied folder and each deployment. MiB and GiB use powers of 1024. A value exactly at a ceiling is admissible subject to all other checks.

| Boundary | Proposed maximum | Enforcement |
|---|---|---|
| Transfer | 512 MiB total, 384 MiB per direct CSV, 512 MiB for one ZIP | Reserve quota at registration and meter actual bytes at receipt |
| ZIP expansion | Four regular CSV files, at most one enclosing directory entry, 384 MiB per member, 512 MiB expanded total, 100× ratio per member and overall | Validate paths and sizes first. Stream with actual byte counters and a hard output cap. Reject nonempty output with zero compressed size. |
| Logical CSV record | 128 columns, 64 KiB per field, 1 MiB per record including quoted newlines, 10 million data rows per file | Count UTF-8 bytes before materializing an oversized field or record. Limit headers too. |
| Parser task | 2 vCPU, 2 GiB RAM, 3 GiB scratch, 64 processes including threads, 15 minutes wall time | Enforce at the task boundary. Kill and clean up on exhaustion. |
| Isolated local scanner task | 2 vCPU, 4 GiB RAM, 3 GiB scratch, 64 processes including threads, 20 minutes wall time | Separate scanner and parser budgets. For managed scanning use a 20 minute decision timeout and verify provider coverage. |
| Admission | One active inspection per workspace, two per host by default, up to four waiting per workspace | Admit only when the host has reserved capacity. Apply 429 with retry guidance before accepting excess work. |

Measure byte limits independently at each boundary. A deterministic content limit violation blocks that manifest and identifies only the safe limit category. A timeout, uncertain coverage or exhausted worker leaves it quarantined. Retry transient infrastructure failures at most twice on fresh workers within quota. Require operator review after exhaustion. Never promote a partial inspection.

For the local scanner require a successful signature update check within 24 hours and definitions at most 48 hours old as initial limits. Check both at inspection time. Missing freshness evidence holds the file. For managed scanning require an affirmative completed verdict bound to the object version and record any unavailable engine metadata. Never claim visibility of provider-internal signature age.

Operators must verify effective file, total scan, stream, member, time and recursion limits on the exact engine build, including archive overhead and extracted members. Inspect each extracted member separately. A scanner may skip oversized content under its own [ClamAV scan limits](https://docs.clamav.net/manual/Usage/Scanning.html). Refuse the affected profile if complete coverage cannot be demonstrated. Never infer success from an empty detection list. Requalify after engine, provider or capacity changes under [operations](13-operations.md).

**DEC-S12.** Run the [anomaly checks](08-rules.md) inside the restricted processing boundary after inspection. A malware verdict cannot settle a statistical anomaly or certify provenance.

## External AI processing in A2

[The optional quality service](28-ai-quality.md) has a dedicated outbound boundary. The scanner and parser gain no network access. Use server-managed secrets and approved endpoints only. Validate the serialized outbound contract, reject arbitrary input and keep file content, uploaded headers, filenames, identifiers, counts, free text and credentials out of model context. Validate returned choices against authorized references before rendering. Give models no tools or application authority. Safety refusals and policy denials end routing. Test hostile text, forbidden egress, revocation and late arrivals under Q04–Q12. The typed research assistant above belongs solely to F1.
