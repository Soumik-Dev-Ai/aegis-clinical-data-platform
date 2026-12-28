# Accounts, workspaces and collaboration

> Part 1 verifies every existing grant. Part 4 adds collaboration and independent dictionary approval. Part 5 selects one authorized quality mode on the server. Never infer a quality grant from research access. See [T20–T23](../tasks/acceptance.md).

[Documentation index](README.md) · [Security](09-security.md)

## Mental model

One human has one account and can have many independent memberships. A workspace is the ownership boundary. A personal workspace has one owner. An organization has members, teams, projects and policies. A project is a research purpose with explicit grants to specific dataset versions. A team makes it possible to share a project with a group.

For example, one person can own a personal workspace, research in a university project and review another group's methods. Their university role grants nothing in the other two workspaces. The organization owns work created in its context, so personnel changes do not silently delete completed studies.

## Joining and leaving

| Path | Account and membership behavior |
|---|---|
| Independent | Register, verify email, acknowledge synthetic-only use, establish security controls, receive personal workspace |
| Organization creator | Verified account creates a limited workspace, enrolls owner MFA, configures policies, invites collaborators. Expanded privileges require additional verification. |
| Invited user | Authenticate with the intended verified address, complete required MFA, accept the workspace policies and invitation. |
| External reviewer | Explicit resource grants, expiry, no implicit organization discovery, renewable through approval |
| Suspended membership | Deny that workspace only. Preserve other memberships. |
| Account suspension | Revoke sessions across all workspaces. Preserve audit history according to policy. |
| Departure | Remove direct and team grants in scope, invalidate outstanding links and requests, reauthorize queued work, transfer organizational responsibilities. |

Invitations are single-use, revocable, time-limited and scoped to the inviter's grant authority. Suggested expiry is 72 hours. Acceptance must be atomic. A new verified address never inherits a prior user's grants based on matching text alone.

## Authorization model

Use role capabilities, resource relationships and contextual conditions together. Require an active account, valid session, active membership, permitted operation, project or team relationship, dataset grant, valid time range and required MFA. For research add snapshot readiness and disclosure checks. Deny by default. Validate object scope even when a caller knows a valid ID.

| Role | Normal scope | Restrictions |
|---|---|---|
| Platform administrator | Platform configuration, suspensions, operational health | No standing application access to clinical rows |
| Support operator | Sanitized diagnostics and account support | Cannot impersonate researchers or release results |
| Organization owner | Governance, backup owners, policy, transfers, closure | Research needs appropriate data grants |
| Organization administrator | Membership, invitations, teams, project administration | Cannot transfer ownership or remove last owner |
| Data manager | Assigned uploads, validations, corrections, publication requests | No raw clinical research export |
| Privacy officer | Policy review, restricted access decisions, safe incident records | Cannot lower platform protections |
| Auditor | Authorized read-only history and methodology | No mutation or private membership sets |
| Project lead | Objectives, project grants within authority, report approval | Cannot self-approve restricted operations |
| Researcher | Assigned queries, drafts and approved findings | No implicit access to another project |
| Reviewer | Assigned review, comments, disposition | No raw dataset or general query access |
| Guest | Explicit time-limited project capabilities | No administration or ambient access |

A person may hold several roles. Require all account, session, membership, policy, capability, project and MFA gates. Any applicable explicit denial wins. Then discard expired, removed and out-of-scope positive grants. One surviving valid path suffices. Team removal revokes only that path, so an independently authorized direct grant can survive. Removing workspace membership invalidates every path in that workspace. Explain the remaining source to an authorized administrator. Keep fixed role definitions and configurable scope rather than an unrestricted role editor.

## Access workflow

Record requester, workspace, project, dataset and version range, purpose, requested capabilities, export rights and expiry. The data steward checks scope. Elevated operations require independent approval under organization policy. On acceptance, issue the narrowest grant. Rejection returns a safe explanation. Log renewal, expiration and revocation.

- Ordinary permitted counts run without manual approval. Dangerous or insufficiently supported releases remain withheld even if a reviewer asks for an exception.
- Sharing a question copies a definition. The recipient still needs permission to execute it. Reports are separately protected.
- A reviewer can be a temporary evaluator for the hackathon. Their assigned project may show quality and verification reports, without unrelated workspace access.
- Personal workspaces offer the same core research capabilities under smaller quotas. No personal account exemption from security or privacy.

### Review responsibilities

These are scoped assignments to existing roles. Record the assignee, scope and expiry. Require privileged MFA and separate the submitter from the approver. Governance access alone grants no clinical data access.

| Responsibility | Eligible assignment | Boundary |
|---|---|---|
| Data steward | Qualified reviewer assigned by the workspace owner | Review dispositions, drift, provenance and affected definitions. Cannot override a security block. |
| Terminology steward and independent reviewer | Two qualified reviewers assigned to a vocabulary release | One proposes bindings and one validates the exact package. Clinical labels stay restricted. |
| Operations reviewer and key custodian | Authorized platform personnel assigned separately to capacity and key operations | No standing query permission. A key change requires independent verification of the migration. |
| Security reviewer | Designated security administrator independent of the configuration author | Approve evidence of inspection coverage and isolation. Cannot waive incomplete checks. |

A local evaluation can consume a previously approved ruleset and dictionary without repeating their authorship review. Verify package signatures and run-specific coverage locally. If new mappings or a mandatory independent exception review are needed and no qualified reviewer is available, report that dependency and keep the affected decision pending.

## Account protection

Use Django authentication, Argon2 password hashing and revocable server-managed browser sessions. Require secure HTTP-only cookies, suitable SameSite settings, CSRF defenses, session renewal on sign-in and privilege changes, idle expiry, recent-session review and per-device or global revocation. Apply bounded login throttling and generic recovery responses.

Require MFA for platform administrators, organization owners, administrators, data managers and privacy officers. Researchers and guests inherit any stronger policy. Provide authenticator-based MFA and single-use recovery codes. Changing credentials, replacing a factor, transferring ownership or deleting a workspace requires fresh verification, audit and account notification. Recovery tokens expire, are single use and do not automatically waive MFA. [OWASP recovery](https://cheatsheetseries.owasp.org/cheatsheets/Forgot_Password_Cheat_Sheet.html) · [MFA](https://cheatsheetseries.owasp.org/cheatsheets/Multifactor_Authentication_Cheat_Sheet.html)

## Lifecycle invariants

- Account status and workspace membership are separate. Pending verification, locked, suspended, deactivated and deletion-pending accounts cannot perform active research.
- Workspaces support active, read-only, suspended, archived and pending-deletion states. Read-only permits already-approved history under current policy, without new research, uploads or mutations.
- An organization must have an active owner. Serialize concurrent transfers and departures. Require recipient acceptance before the last owner exits.
- Membership removal cannot retrieve a report someone already downloaded. Minimize export access and audit existing releases.
- Account recovery and sign-out remain usable even if the current workspace is unavailable. Administrator access changes never weaken platform floors.

## Organization verification

**DEC-U02.** A verified email and owner MFA permit a limited organization. It can manage invited internal members, projects and synthetic imports within the default service quotas. No verified-organization label, domain claim, external guest invitation, delegated export approval or quota increase comes with creation. A temporary reviewer can be invited only once external collaboration is approved. Personal research remains independent of this decision.

| Request | Evidence and reviewer | Decision |
|---|---|---|
| Claim institutional identity | Owner supplies organization name, authorized contact and independently verifiable domain control or institutional attestation. A platform administrator independent of the applicant verifies both affiliation and authority. | Approve only the verified name and domain. Never auto-enroll domain users. |
| Enable external reviewers or delegated export approval | Verified organization, named accountable owner and privacy officer, enforced MFA for privileged roles, guest expiry and documented export policy. Platform administrator verifies controls. | Record each capability separately. Each guest or export still needs its own scoped authorization. No one may approve their own restricted request. |
| Increase quota | Owner supplies the resource, requested ceiling and synthetic use case. Platform operations confirms capacity, budget and isolation tests. | Cap the grant at the lesser of requested and tested capacity. This cannot raise scanner limits or lower privacy floors. |

Track pending, granted, denied, suspended and expired per privilege. Record reviewer, evidence reference, scope, rationale and expiry. Default review interval is 12 months or earlier on owner/domain change or loss of controls. Suspend affected privileges on material change and revalidate dependent guest access. Do not grant anything while review is pending. An owner may appeal a denial with corrected evidence or a specified factual or procedural error. A different authorized reviewer must record the outcome. Without an independent reviewer the request remains pending. Do not expose evidence to other tenants.

## Guest access and revocation

**DEC-U05.** Guests get an explicit project, version, actions and expiry. Default is read-only, seven days, no download. Owners or authorized administrators can grant shorter or longer access up to 30 days per approval, never beyond the parent grant. A separate approved export permission is required for each permitted report. Renewals require a new decision. Evaluators use the same mechanism.

A report link identifies a resource, never grants access by possession. Use an authenticated download broker. Do not issue unrevocable object-store download URLs for protected reports. The broker checks session, grant expiry, revocation generation, workspace, data version, audience and current release policy at open, resume and before each bounded chunk. A one-use ticket expires in 60 seconds and binds the user, session and exact artifact. Redemption is atomic. A retry needs a new ticket.

Revocation commits the changed grant and advances the authorization generation together. Reject existing tickets, stop queued sends, invalidate access caches and signal active streams to close. Deny new reads immediately after commit. Abort active transfer before authorizing another chunk. Bytes previously transmitted, buffered or already downloaded cannot be recalled. Fail closed if the grant check is unavailable. Use private, no-store delivery and log outcome without file contents or bearer tokens. [S3 timing semantics](https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html) explain why expiry alone is inadequate.

## Role-based quality explanations in A2

[Exactly one presentation per authorized request](28-ai-quality.md) follows the current effective workspace role. Use Simple for owner, Technical for data_manager and Researcher for an assigned reviewer. The Researcher presentation describes validation methods. It conveys no permission to run research. Later project leads and researchers need an explicit quality-summary grant for Researcher mode. A future organization administrator needs the same scoped grant for Simple. Other roles have no mode by default. Personal owners remain in Simple.

Require the ordinary object check, specific explanation capability and organizational policy first. Check delivery separately. Never accept a client-selected role or a union of modes. On grant changes fence queued work, invalidate derivatives and remove previous content from the browser. The three current membership values do not establish that the proposed grants or report permissions already exist.
