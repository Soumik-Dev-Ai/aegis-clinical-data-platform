# Dataset lifecycle and import contract

> Part 1 discovers role and terminology coverage before any exclusion. T01–T06 cover protected original import, edits in authorized derivatives and a complete disposition ledger. See [intake sequence](30-clinical-questions.md#from-a-folder-to-a-trusted-snapshot).

[Documentation index](README.md) · [Data model](06-data-model.md) · [Rules](08-rules.md) · [Sandbox](09-security.md)

## Source control

The user initiates every import. Web multi-file selection, folder selection, supported ZIP and the CLI folder option all require patients.csv, conditions.csv, medications.csv and observations.csv. The strict profile accepts a supported directory layout with one of each role. Duplicate paths, missing files and ambiguous mappings block the manifest. The application starts without clinical data and does not search the machine or fetch data automatically.

Collect a short name, synthetic source declaration, workspace, purpose, optional project, source/license and version notes. Independently record the importer, object versions, sizes, restricted checksums, time, schema profile and comparison with a trusted reference if one exists. A checksum alone establishes content equality, not authenticity. Do not provide a public cross-workspace matching service.

## Upload and inspection

1. Recheck membership, grant, quotas and size policy. Allocate an opaque upload session and server-generated object names in private quarantine.
2. Authorize only the required transfers. Track uploaded parts separately from scan/processing status. Support pause, resume, cancel and retries. Expire abandoned sessions and remove incomplete parts.
3. Verify transfer integrity, exact object versions and complete manifest. Finalize once. Replacing any file invalidates affected approvals.
4. Apply the [security decision matrix](09-security.md). Each required object and extracted member must pass applicable checks. No promotion based on the user interface's reported state.
5. Record the signed-off manifest and versioned schema mapping. Quarantined material cannot be queried, previewed as raw rows or attached to a report.

See [S3 multipart upload](https://docs.aws.amazon.com/AmazonS3/latest/userguide/mpu-upload-object.html) and [scoped upload URLs](https://docs.aws.amazon.com/AmazonS3/latest/userguide/PresignedUrlUploadObject.html).

## Import modes

| Mode | Decision |
|---|---|
| Strict | Competition default. Match supported file roles and named required columns, validate types, refuse unresolved structure. |
| Assisted | Conditional. Suggest only approved aliases. Confirm each supported alias. Reject unresolved or conflicting bindings under the [header contract](06-data-model.md). Never infer clinical equivalence from spelling alone. |
| Saved profile | Conditional. Pin mapping version, verify header fingerprint and recheck required semantics on every import. |
| Assessment only | Conditional. Run through validation and produce sanitized findings without switching active snapshots. |

Input mapping and publication profile are separate. Challenge evaluation uses the strict source contract by default and requires challenge certification. Select the ordinary profile explicitly for general research. Assessment-only imports never activate. A personal workspace can use an approved package locally, subject to [independent review requirements](05-identity.md). Never turn an unresolved review into automatic approval.

## Processing pipeline

| Stage | Output and invariant |
|---|---|
| Register and inspect | Trusted reference to the approved bytes, permissions and exact security decision |
| Profile | Structural inventory, column collisions, missing data, date formats, unit and code coverage. No raw samples exposed. |
| Read patients | Resolve duplicates and conflicting identities, build restricted patient lookup and eligibility inputs |
| Read related events | Validate each reference and domain rule. Conditions, medications and observations may run concurrently within resource budgets. |
| Normalize | Produce approved codes, finite decimals, canonical units and validated calendar dates. Preserve original-event distinctions. |
| Protect | Replace identifiers, compute eligibility facts and shift retained dates using each person's offset |
| Reconcile | Verify file-level counts and reason coverage, protected schema, cross-table keys and transformation metrics |
| Evaluate | Seal a private candidate. Check evidence sufficiency and compare independent reference results for the challenge profile |
| Publish | Apply approval policy, make artifacts durable and switch active snapshot atomically. Record the previous pointer. |

A logical source layer holds approved originals. A protected layer holds normalized pseudonymous records. A research layer exposes only controlled analytical operations over verified snapshots. These layers need not be three physical copies.

## States and recovery

```text
Created → Uploading → Quarantined → Scanning → Validating
        → Processing → Verifying → Awaiting approval → Ready
Ready → Archived → Deletion pending → Deleted
```

| Exception | Behavior |
|---|---|
| Interrupted transfer | Resume valid parts in the original session or start a fresh session after expiry |
| Scanner outage | Remain quarantined, retry with limits. Never mark as clean on timeout. |
| Unsupported file or detected threat | Block the version. A corrected submission has a new manifest. |
| Schema conflict, material anomaly or unresolved record | Review required. Hold candidate publication until resolved or dispositioned under documented rules. |
| Worker failure | Expire lease, preserve verified checkpoints and retry eligible stages under a new attempt |
| Cancellation | Recheck before publishing, stop safely and clean unused staging objects |
| Unparseable record boundaries | Fail the import with incomplete reconciliation. Never invent record ordinals for the remainder. |
| Verification disagreement | Block publication, retain restricted diagnostic references and keep the previous valid snapshot |
| Concurrent updates | Compare the expected active version and current pointer before switching. Stale attempts cannot overwrite newer approvals. |

A checkpoint is reusable only for identical authorized source bytes, schema, rules, key versions, stage logic and compatible predecessor artifacts. Re-evaluate authorization and resource availability. A retry of the same stage cannot append a second copy of accepted records.

## Publication and reproducibility

Required gates include complete supported files, successful security checks, resolvable rules, documented dispositions, zero unresolved quarantined rows, valid protected links, no prohibited fields, verified date semantics and the applicable review. Apply the [four research gates](11-research.md). An ordinary version can activate with declared question limitations. A challenge version also requires sufficient evidence and matching independent results for the pinned challenge. Personal workspaces can auto-approve after all applicable gates pass, including mandatory anomaly reviews. Organizations can require independent approval. Unresolved research-critical mapping gaps block the affected research certification.

A corrected source file creates a new version with a parent reference. A corrected rule creates a new processing run on the retained version. Both may produce a new snapshot. Previous questions remain pinned. Restoring a prior retained snapshot is an audited pointer change subject to current policy.

## Quality and research impact

Compare compatible versions using the same definitions and denominators. Show counts only when disclosure permits. Drift signals include changes in missingness, unique drug mappings, laboratory units and orphan rates. A signal opens a review, it does not automatically delete plausible records. Identify dependent project definitions and reports before changing availability. Re-running a saved definition against a new snapshot creates a distinct execution with separate approval.

## Retention and erasure

List dependencies, confirm authority, suspend access and cancel applicable jobs. Remove objects, retained prior object versions, staging data, derived files, caches and accessible reports under policy. Track backup expiry and any required restricted audit evidence separately. Report whether replay remains possible. A delete marker alone is insufficient in a versioned bucket. [AWS object version deletion](https://docs.aws.amazon.com/AmazonS3/latest/userguide/DeletingObjectVersions.html).

## Transfer recovery and ownership

**DEC-D05.** The transfer service binds a session to one principal, workspace, dataset, expected file set, lengths, hashes and part layout. The default session lives 24 hours from creation, including pauses. Issue part permissions for at most 10 minutes, capped at session expiry. Use 8 MiB parts except for the shorter final part. A folder and a ZIP use different manifests. Recheck access, quota and remaining lifetime on every renewal.

| Event | Transfer service decision |
|---|---|
| Connection interrupted or local progress lost | Fetch server receipts. Reconcile stored part number, size and SHA-256 against the selected files. Renew only missing or mismatched parts. A changed file needs a new session. |
| Corrupt or repeated part | Reject a bad checksum with 422, retaining valid parts. Repeating a matching part is safe. Retry transient transfer failures at most three times with backoff and jitter, then pause. |
| Complete with missing receipts | Return 409 and the missing part numbers to the authorized importer. Freeze the manifest during completion. An identical completion replay returns the same job reference. |
| Full length or digest mismatch | Recompute over the assembled bytes in quarantine. Block this session with 422, discard all approvals and require a fresh transfer. No scan or processing job may proceed on those bytes. |
| Expired or cancelled session | Deny further completion and renewal with 410 for an authorized owner. Cancellation is idempotent. Revoke grants on loss of access and apply ordinary 401, 403 or 404 rules first. |

Do not use a multipart ETag as the file digest. Pin the verified object version before dispatch. A late write under an old permission cannot change the pinned version or reopen a closed session. Serialize complete and cancel against session state. After handoff, use job cancellation. Abort abandoned multipart uploads promptly, sweep orphaned objects hourly, verify cleanup within 24 hours of closure and alert on leftovers. Keep only authorized audit evidence. See the [transfer routes](12-interfaces.md).

## Explaining failures without reopening files

Core maps recorded stage and reason to a safe next step. Missing local selections may have no persisted import. A scanner outage, unsafe file, invalid schema and rejected record are distinct. After trusted normalization, A2 can summarize reconciled primary reasons for [authorized explanations](28-ai-quality.md). A failed report never changes import status. Security blocks remain local. Corrections require user-selected reimport as a new version. Retain only authorized historical evidence and invalidate derived reports on withdrawal or deletion.
