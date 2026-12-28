# Data model and dictionary

> Extend the private model with versioned source bindings, relationships, per-fact usability and immutable question and release dependencies. [Chapter 30](30-clinical-questions.md#logical-records-and-ownership) defines keys and invariants. Preserve deletion limits and workspace isolation.

[Documentation index](README.md) · [Processing rules](08-rules.md) · [Privacy](10-privacy.md)

These logical entities define ownership and invariants. Physical table names, partitions and indexes are implementation choices. Use opaque internal IDs for application resources. Keep patient pseudonyms out of browser payloads, public URLs and logs.

## Entity relationships

```mermaid
erDiagram
    USER ||--o{ MEMBERSHIP : holds
    WORKSPACE ||--o{ MEMBERSHIP : scopes
    WORKSPACE ||--o{ PROJECT : owns
    WORKSPACE ||--o{ DATASET : owns
    DATASET ||--o{ VERSION : contains
    VERSION ||--|{ FILE : binds
    VERSION ||--o{ PROCESSING_RUN : evaluated_by
    PROCESSING_RUN ||--o| SNAPSHOT : produces
    PROCESSING_RUN ||--o{ DISPOSITION : reconciles
    SNAPSHOT ||--o{ PATIENT : contains
    PATIENT ||--o{ CONDITION : has
    PATIENT ||--o{ PRESCRIPTION : has
    PRESCRIPTION ||--o{ INGREDIENT_LINK : resolves
    PATIENT ||--o{ OBSERVATION : has
    PROJECT ||--o{ GRANT : receives
    SNAPSHOT ||--o{ GRANT : permits
    PROJECT ||--o{ QUESTION : owns
    QUESTION ||--|{ REVISION : versions
    REVISION ||--o{ EXECUTION : defines
    SNAPSHOT ||--o{ EXECUTION : supplies
    EXECUTION ||--o{ RELEASE_DECISION : evaluates
```

## Ownership and record grain

| Entity | One row represents | Required constraints |
|---|---|---|
| User, identity, MFA, session | Account, login method, registered factor or session | Separate authentication secrets from profile metadata |
| Membership, team link, role assignment | A person's current relationship to a scope | Unique active relationship and checked workspace ownership |
| Access request, approval, grant | Purpose, decision and effective permissions | Scope, actor, expiry and provenance of grant |
| Dataset | Named collection in one workspace | One lineage and active snapshot reference |
| Upload session, file, scan | Transfer, immutable object version and inspection | Bind workspace, server object key, byte size, checksum and scan version |
| Dataset version | Complete immutable manifest of the four source roles | One entry per required file role, parent reference where applicable |
| Processing run, stage, attempt | Rules applied to one source version, units of work and retries | Idempotency identity, lease, state and checkpoint manifest |
| Disposition and finding | One primary outcome per source record and any number of rule findings | Unique run + file + logical record ordinal. No raw values. |
| Snapshot | Sealed transformed state from one reconciled run, private until activation | Cannot mix protected rows from separate runs |
| Publication | Activation or withdrawal of a snapshot | Actor, time, previous pointer and quality evidence |
| Question revision | One immutable, typed definition | Vocabulary and semantics version, parent revision |
| Execution | One revision applied to one snapshot | Actor, analysis type, engine version, state and restricted verification reference |
| Release decision | Proposed output to an audience under a policy | Disclosure scope, release identity, status, policy and protected history |
| Report | Authorized presentation of a specific execution | Immutable references and retrievable only under current policy |
| Audit event | Operational action taken by person or service | Opaque references, timestamps, reason code and restricted access |

Every tenant-owned relationship must enforce matching workspace keys. A patient relationship also requires matching snapshot. A bare patient key or filename is insufficient for a join. When version history is retained, previously published data remains immutable.

## Four-file contract

Treat identifiers and clinical codes as strings. Preserve leading zeros, punctuation and meaningful case. Recognize a UTF-8 BOM in the header. Normalize header spelling only through authorized aliases and reject collisions. Actual organizer headers and vocabulary coverage must be confirmed during an authorized import. [Synthea reference dictionary](https://github.com/synthetichealth/synthea/wiki/CSV-File-Data-Dictionary)

| Source | Working information used during intake | Protected analytical representation |
|---|---|---|
| patients.csv | Id, BIRTHDATE, optional DEATHDATE | Scoped person key, restricted shifted birth/death dates when retained, required eligibility attributes |
| conditions.csv | PATIENT, START, optional STOP, CODE, optional DESCRIPTION for mapping checks | Scoped key, internal event key, SNOMED code and shifted dates |
| medications.csv | PATIENT, START, optional STOP, CODE and DESCRIPTION | Scoped key, internal prescription key, normalized code, shifted dates, event age and ingredient links |
| observations.csv | PATIENT, DATE, CODE, VALUE, UNITS, TYPE and DESCRIPTION where available | Scoped key, event key, shifted date, code, controlled value type, validated decimal and canonical unit or approved category |

Required clinical meaning must be unambiguous. A supported variant can establish type from an approved test dictionary if TYPE is absent. Missing optional STOP is valid. Missing START for a required dated event is not. Free-text descriptions serve restricted mapping only. Source encounter, payer, provider, address and identity fields never flow into the general research representation.

| Analytical entity | Key concept | Notes |
|---|---|---|
| Protected patient | Workspace + snapshot + person key | One per admitted source identity |
| Condition | Event + person | Multiple diagnoses and dates allowed |
| Medication | Prescription + person | Preserve event distinction even when dates collapse to the same day |
| Ingredient link | Prescription + canonical ingredient | Multiple ingredients per medication. Do not count expansion as new source rows. |
| Observation | Event + person | Numeric and categorical values remain distinct. No arbitrary source text. |
| Dictionary entry | Clinical system + code + mapping version | Canonical name, unit, accepted equivalents, validated conversion, review status |

Source identifiers are isolated from derived data. A stable scoped person key permits internal comparison within a lineage. Using a different key version requires an explicit migration or an incompatible-run designation.

## Access paths to measure

Candidate indexes start with workspace and snapshot, followed by condition code and person, medication ingredient and person and date, or observation code and person and date. Consider a per-person earliest-exposure view when many queries reuse it. Compare actual plans, index storage and ingestion time before materializing. Projection tables are disposable derivatives of a snapshot. They cannot override the original row ledger or current disclosure policy.

## Import schema v1

**DEC-D03.** For both strict and assisted import, a header is distinct from the validity of its cells. Resolve columns by name, never position. Require UTF-8 (optional single initial BOM), comma delimiter and standard quoted fields. Strip outer ASCII header whitespace and compare ASCII header names case-insensitively. Do not apply these operations to patient identifiers. Remove no punctuation from codes. File roles must be unambiguous under the same case comparison.

| Role | Mandatory headers | Optional recognized headers |
|---|---|---|
| patients.csv | Id, BIRTHDATE | DEATHDATE |
| conditions.csv | PATIENT, START, CODE | STOP, DESCRIPTION, SYSTEM |
| medications.csv | PATIENT, START, CODE, DESCRIPTION | STOP, SYSTEM |
| observations.csv | PATIENT, DATE, CODE, VALUE, UNITS | TYPE, DESCRIPTION, SYSTEM |

The strict challenge profile binds conditions to SNOMED CT, medications to RxNorm and observations to LOINC only when the reviewed source declaration supports those bindings. For a supplied SYSTEM, accept the canonical names SNOMED_CT, RxNorm and LOINC after trimming and case folding. Treat SNOMED CT and SNOMED-CT as explicit spellings of SNOMED_CT. Route other encodings through reviewed system bindings. A missing system without a trusted profile or a conflicting system leaves the affected evidence unresolved. No numeric code alone establishes its system.

Strict mode accepts canonical header spellings after the limited normalization above. Assisted v1 additionally permits the following aliases **only after confirmation**. In patients, `patient_id` maps to Id and `birth_date` or `DOB` maps to BIRTHDATE. In each event file `patient_id` maps to PATIENT. In observations only, `test_value` maps to VALUE, `unit` to UNITS and `test_date` to DATE. No automatic generic `id`, `name` or `date` reinterpretation. Reject empty, duplicate or many-to-one bindings, including an alias plus the canonical name in assisted mode. Ignore other fields in protected output. If a supplied coding system disagrees with the expected one, hold the affected evidence.

A data manager resolves a mapping conflict by submitting an unambiguous corrected manifest or source. The personal owner acts as their own data manager for supported aliases. Only a terminology steward can propose a new meaning, subject to independent approval under [the terminology contract](20-terminology.md). Save role, ordered header fingerprint, profile version, bindings and approver. Rerun validation after any header change. A reordered strict file can pass name-based matching even when a stored profile cannot be reused.

## Storage invariants after review

Store one private evidence assessment per snapshot, question revision and dependency digest. Keep affected concept, scope, source disposition reference and rationale for any proven irrelevance. A missing assessment cannot imply completeness. Store the activation profile explicitly. Link an ordinary or challenge publication to the sealed candidate and the checks required for that profile.

Use one consistent database type for each key across its primary, foreign, staging and indexed representations. In particular, use the same binary representation for protected person keys across tables. Never join a string label to a binary key or cast the indexed column per row. Preserve source codes as strings. Use exact decimals under [the precision contract](08-rules.md).

A candidate is a private immutable materialization of a complete processing run. Only the certification service may analyze it before activation. Store candidate identity, sealed manifest hash, dependency versions, structural verdict, scoped evidence gaps and verification references separately from the public active pointer. Each publication references the exact attested candidate. A deployment may represent this as a snapshot with a visibility flag.

Other records required for auditable decisions include privilege reviews, short-lived download ticket state, per-scope authorization generations, upload part receipts, drift review records, dictionary approvals and per-question execution identities. Uniqueness for an ordinal is per run and file. Across retries, a new attempt replaces no committed evidence. Detect missing as well as repeated ordinals.

## Proposed A2 explanation records

[Quality reports](28-ai-quality.md) add three logical records. A finalized diagnostic summary binds canonical issue groups to one import attempt and ruleset. A private report job binds one requester, authorization generation, evidence and policy versions, mode, locale, idempotency key, lease, expiry and validated presentation choices. A bounded operational event records each attempt's selected provider and model revision, timing, cost and disposition. Enforce workspace ownership and referenced attempt consistency at every join. Prevent two winners for a single request. Maintain an independent operator catalog for dynamic API discovery and approvals. Do not copy source rows, generated transcripts or provider credentials into these records. Invalidate derived reports when inputs expire or permissions change.
