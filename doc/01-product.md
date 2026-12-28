# Product brief and boundaries

> A user can discover an unfamiliar medical term, choose its recorded meaning, preview a question and obtain a permitted answer or a reason. The organizer example is one regression case. Core must qualify on unchanged synthetic input. Advanced and future scope follow the [five-part roadmap](21-roadmap.md).

[Documentation index](README.md) · [Research definition](11-research.md) · [Evidence criteria](14-verification.md)

## Problem

An independent researcher or institution has several files describing the same synthetic patients. A direct join can duplicate people. Timestamps, missing fields and alternate drug names can silently change the answer. A small result can identify someone even after names have been removed.

Aegis provides a traceable path from the user's files to an approved **distinct-patient count**. An operator can reconcile records. A researcher can explain eligibility. An auditor can identify the exact rules and source version behind a release.

## Reference question

Count distinct people who have a diagnosis with SNOMED CT code `44054006` on any date, were at least 18 on the earliest recorded metformin START, and have at least one later-calendar-day HbA1c measurement (LOINC `4548-4`) strictly above 5.7 percent. Calendar dates are interpreted as written. No source patient, expected answer or fixed source row count belongs in the research logic.

| Supplied filename | Reference rows from the brief | Relationship |
|---|---:|---|
| patients.csv | 3,539 | Id identifies a patient |
| conditions.csv | 35,874 | PATIENT refers to patients.Id |
| medications.csv | 371,210 | PATIENT refers to patients.Id |
| observations.csv | 1,480,409 | PATIENT refers to patients.Id |
| Total | 1,891,032 | Four files, approximately 340 MB |

Counts describe the organizer's example. Another compatible folder may have completely different patients and row totals. None of the numbers in visual concepts are measured research outcomes.

## Core outcome

1. A visitor can understand the method, register, or sign in. Authorized users can work independently or in isolated organizations.
2. A user supplies the four synthetic CSVs. File, folder, supported ZIP and local command entry points converge on the same policy. No automatic clinical download or seed records.
3. A quarantined import must pass inspection. Each parsed source record has a disposition. Identifying fields stay outside the research store.
4. An immutable snapshot binds validated records to the precise rules that produced them. Failed processing preserves the last published version.
5. Researchers can vary diagnosis, drug, age, lab threshold and timing within the supported vocabulary. The API returns approved counts and safe explanations only.
6. The official question requires independent membership verification and preservation of eligibility under date shifting. Counts below 10 are withheld, including zero.
7. A researcher can inspect methods and export approved findings under current access and disclosure policy. A data manager can see sanitized quality findings. Prior outcomes retain provenance.

A structurally sound import can lack evidence for one analysis. The [research gates](11-research.md) distinguish ordinary publication from mandatory challenge certification, and both from the decision to disclose a result. The [review register](19-resolutions.md) ties each clarification to an acceptance case.

## Product boundaries

**Real users, synthetic records.** The design supports web accounts and concurrent workspaces. The competition permits only the stated synthetic dataset and test inputs derived from it. No live patient use, treatment recommendation, clinical certification or legal compliance attestation. The presence of a checkbox or an antivirus result cannot establish provenance.

**Core first.** AI assistance, institutional SSO, extra file formats, formal differential privacy, advanced statistics, multi-parameter studies and elaborate animation sequences are outside the core. The relevant contracts document how they would be constrained. The core has to operate independently of them.

**Interpretation.** A prescription is recorded evidence, not proof of consumption. First recorded exposure may differ from lifetime first use. Missing follow-up says nothing about the unobserved result. Counts do not establish treatment effects.

## Evaluation and evidence

| Judging dimension | Points | Evidence a reviewer should be able to inspect |
|---|---:|---|
| Correctness | 25 | Row reconciliation, clinical boundaries, independent reference comparison |
| Privacy and safety | 25 | Removal of identifiers, suppression, malicious or invalid input handling, disclosure limitations |
| Code quality | 20 | Reusable folder option, small modules, documented interfaces and repeatable tests |
| Original thinking | 15 | Independent membership comparison, eligibility preserved across shifted dates, reproducibility |
| Demonstration and explanation | 15 | Actual run, bad inputs, one-page design and candid AI log |

The brief lists consistent patient date shifting and an original feature as tie-breakers. Aegis selects independent patient-set verification as the principal original feature. It catches a wrong population even when two counts happen to agree.

## Source and ownership

The supplied Dumroo Hackathon 2026 Problem 3 brief is the source for the question, reference file counts, evaluation and submission requirements. [Data attribution](18-references.md) records the upstream MITRE source. Do not distribute the dataset, secrets, credentials, raw rejection rows or private infrastructure metadata with the project.

## Understanding a rejected import

A nontechnical owner should be able to identify the failed stage, the known reason, the next safe action and how to verify a correction. Provide ordinary guidance in Core. [A2 quality analysis](28-ai-quality.md) adds an optional API-generated organization of approved issues, scoped by role and language. Measure comprehension and time to the correct next action against the ordinary report. Only F1 may offer AI research-impact explanation.
