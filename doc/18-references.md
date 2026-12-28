# Source notes, attribution and glossary

[Documentation index](README.md)

## Competition and data

The user-supplied *Dumroo Hackathon 2026, Problem 3: Mini Clinical Data Platform* brief, pages 1–2, supplies the research definition, file counts, privacy floor, required bad-input demonstrations, bonuses, submission format and scoring. The brief is not redistributed here.

The brief identifies MITRE's Coherent Data Set as the synthetic source under [Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/). The [Registry of Open Data on AWS](https://registry.opendata.aws/synthea-coherent-data/) identifies MITRE and provides the recommended attribution. See Walonoski et al., *The “Coherent Data Set”: Combining Patient Data and Imaging in a Comprehensive Synthetic Health Record*, Electronics 2022, 11(8), 1199, [DOI](https://doi.org/10.3390/electronics11081199).

The upstream source was accessed on 27 December 2026 IST. The challenge archive and any submitted run must have their own provenance and actual access date. Credit the original, link the license and identify transformations in reports. No dataset is packaged with these documents. The [Synthea CSV data dictionary](https://github.com/synthetichealth/synthea/wiki/CSV-File-Data-Dictionary) is a field reference. The approved import manifest controls the actual schema.

## Engineering and research sources

| Topic | Primary source | Application |
|---|---|---|
| Identity and permissions | [Django 5.2 authentication](https://docs.djangoproject.com/en/5.2/topics/auth/default/) | Base identity, sessions, groups and permissions |
| Roles and isolation | [OWASP authorization](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html), [multi-tenant controls](https://cheatsheetseries.owasp.org/cheatsheets/Multi_Tenant_Security_Cheat_Sheet.html) | Scope checks, tenant-qualified storage and jobs |
| Database policy | [PostgreSQL row security](https://www.postgresql.org/docs/current/ddl-rowsecurity.html), [transactions](https://www.postgresql.org/docs/current/tutorial-transactions.html) | Database boundary and atomic pointers |
| Query semantics | [Numeric types](https://www.postgresql.org/docs/current/datatype-numeric.html), [calendar operations](https://www.postgresql.org/docs/current/functions-datetime.html), [existence tests](https://www.postgresql.org/docs/current/functions-subquery.html) | Exact thresholds, day comparisons and person-level predicates |
| Batch work | [Polars execution](https://docs.pola.rs/user-guide/lazy/execution/), [DuckDB concurrency](https://duckdb.org/docs/current/connect/concurrency) | Bounded transformations and isolated readers |
| Messaging | [Amazon SQS delivery](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/standard-queues-at-least-once-delivery.html) | Idempotent job handling |
| Inspection | [OWASP uploads](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html), [GuardDuty scan results](https://docs.aws.amazon.com/guardduty/latest/ug/monitoring-malware-protection-s3-scans-gdu.html) | Quarantine, limits and explicit inconclusive states |
| Clinical definitions | [OHDSI cohort definitions](https://ohdsi.github.io/TheBookOfOhdsi/Cohorts.html), [diagnostics](https://ohdsi.github.io/CohortDiagnostics/articles/WhatIsCohortDiagnostics.html) | Entry events, concept sets, inclusion criteria and attrition |
| Statistical release | [ONS confidentiality policy](https://www.ons.gov.uk/methodology/methodologytopicsandstatisticalconcepts/disclosurecontrol/policyonprotectingconfidentialityintablesofbirthanddeathstatistics), [NIST SP 800-226](https://csrc.nist.gov/pubs/sp/800/226/final) | Differencing, complementary suppression and limits of exact release |
| Accessibility | [WCAG 2.2](https://www.w3.org/TR/WCAG22/), [combobox pattern](https://www.w3.org/WAI/ARIA/apg/patterns/combobox/) | Design goals, keyboard behavior and motion controls |
| Product mappings | [RxNav](https://mor.nlm.nih.gov/RxNav/) and [DailyMed](https://dailymed.nlm.nih.gov/dailymed/) | [Individual reference examples](20-terminology.md) for product identity and combination review. Clinical dictionary approval remains separate. |
| Inspection coverage | [ClamAV scanning](https://docs.clamav.net/manual/Usage/Scanning.html) | Check effective scan limits and identify incomplete coverage. Proposed ceilings belong to Aegis. |
| Delivery | [S3 presigned URL behavior](https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html) | Distinguish expiring upload permission from a broker-authorized protected download. |
| Visual assets | User-supplied Web Designer skill and generated Aegis concepts | Direction for typography, restrained transitions and responsive behavior |

Guidance informs design choices. None of these sources endorses Aegis or certifies the implementation. Recheck actual dependency versions and service capabilities for any release.

## Terms used in these documents

| Term | Meaning here |
|---|---|
| Workspace / tenant | Personal or organizational ownership and permission boundary |
| Lineage | A related series of versions and the inputs, transformations and decisions behind each artifact |
| Version / run / snapshot | Immutable source manifest / application of rules / sealed transformed state with separate activation status |
| Candidate / activation | Private sealed snapshot / atomic switch making a qualified snapshot available to authorized users |
| Execution / release | Evaluation of a pinned question / current decision to disclose permitted output |
| Evidence gap | Missing or conflicting information that could change the answer, including rejected source records |
| Clinical concept | Coded diagnosis, laboratory test or verified medication ingredient |
| SNOMED CT / LOINC / RxNorm | Terminology for clinical concepts / observations / medications |
| Index event | The selected event that anchors age and relative timing |
| Cohort / attrition | Eligible people / how the population narrows under successive criteria |
| Pseudonym | Stable replacement for an identifier, still restricted |
| Disclosure | Information revealed by one result or a combination of results |
| Suppression | Withholding unsafe information, including inferable differences |
| Idempotency | Retrying the same operation does not create duplicate effects |
| RLS / MFA | Database row-level security / multi-factor authentication |
| ADR | Architecture decision record containing context, choice, alternatives and consequences |
| p95 | A latency at or below which 95% of the measured samples fall |
| LCP / INP / CLS | Largest Contentful Paint / Interaction to Next Paint / Cumulative Layout Shift |

## AI integration references

Use the [OpenAI model list](https://developers.openai.com/api/reference/resources/models/methods/list), [Google model metadata](https://ai.google.dev/api/models) and [Claude model list](https://platform.claude.com/docs/en/api/models/list) as examples of provider-specific discovery contracts. Review [OWASP guidance on model input and output handling](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html) alongside the [project's stricter output contract](28-ai-quality.md). These references establish neither provider approval nor measured model quality. Recheck current API versions, price, region and retention terms before enabling each route.
