# Website experience and navigation

> Extend existing Datasets and Research surfaces with a role-aware concept explorer, search suggestions, an English question preview, available operations and a methods view. Keep Quality explanations local first. A suggested alternative opens a separate draft. Follow the [clinical interaction contract](30-clinical-questions.md#search-query-and-results).

[Documentation index](README.md) · [Motion and visual design](03-motion.md) · [Access model](05-identity.md)

## Entry and navigation

The public landing page explains the purpose. **Get started** goes directly to the descriptive Home page. **How it works** opens a permanent, shareable page. Visitors may explore the feature descriptions without registering. Selecting a protected operation asks for authentication and returns the user to the intended authorized destination. Only allow validated internal return routes.

```mermaid
flowchart LR
  Landing["Landing /"] -->|Get started| Home["Home /home"]
  Landing -->|How it works| Guide["/how-it-works"]
  Home --> Guide
  Home --> Datasets
  Home --> Quality
  Home --> Research
  Home --> Runs
  Home --> Reports
  Datasets -->|Import| Quality
  Quality -->|Published snapshot| Research
  Research --> Runs
  Runs -->|Approved result| Reports
```

Use exactly **Home · Datasets · Quality · Research · Runs · Reports** in the application header. Each Home card and its matching link share the same destination. A public landing header can condense this to Home and How it works. The Aegis wordmark returns to the public landing page. Home always opens the workspace directory. Keep How it works accessible on Home and via contextual help. No sidebar or duplicate bottom navigation.

## Page inventory

These are design routes. Supporting flows can have multiple states on one route. There are eight principal content pages including the landing page, guide and six application destinations.

| Destination | Proposed URL | Content and primary actions |
|---|---|---|
| Landing | `/` | Purpose, synthetic-use note, Get started, How it works, autonomous asterisk and three-step summary |
| How it works | `/how-it-works` | Seven anchored explanatory sections, examples, limitations and return to Home |
| Home | `/home` | Five illustrated feature links, descriptions, signed-in workspace context |
| Datasets | `/datasets` | Find authorized datasets, check versions and status, begin import |
| Quality | `/quality` | Inspect approved quality metrics, validation rules, sanitized rejection reasons, security state and date-shift checks |
| Research | `/research` | Select a verified snapshot, define a cohort, run or revise the question, inspect approved results |
| Runs | `/runs` | Filter import and research executions by status, time and dataset, cancel or retry eligible jobs |
| Reports | `/reports` | Review methodology, verification and release decisions, download permitted reports |
| Account access | `/login`, `/signup`, `/verify`, `/recover` | Register, verify email, complete MFA or recover access |
| Invitations | `/invitations/accept` | Confirm intended address, policies, role and scope before joining |
| Dataset actions | `/datasets/import`, `/datasets/{id}` | Upload session, scan status, version history, review and publication |
| Execution detail | `/runs/{id}` | Stage timing, safe errors, reconciliation, retry and verification details |
| Research detail | `/research/{id}`, `/reports/{id}` | Saved definition, bound input version, methods, approved outputs |
| Account | `/account` | Name, display preferences, security methods, devices and session revocation |
| Workspace administration | `/settings/workspace` | Membership, teams, projects, policies, invitations, audit and limits according to role |

Logged-out users see a description or authentication prompt on feature routes, never private metadata. A deep link is subject to the same access check as clicking a card. A user lacking access gets a neutral response without confirming another workspace's resources.

## Header states on every page

| State | Visible controls and behavior |
|---|---|
| Visitor | Theme button immediately beside **Log in** and **Sign up**, including on the guide. The current authentication action can show its active state. |
| Signed in | Theme button immediately beside an avatar. Use initials when a photo is unavailable. Replace both authentication actions. |
| Account popover | Show name, email, current role, workspace and team context. Offer switch workspace, account settings, security and sessions, permitted organization settings, help and Sign out. |
| Switching workspace | Cancel stale requests, clear workspace data from view and recheck the new scope. Never flash a previous organization's data. |
| Sign out | Invalidate the session, clear private client state, return to public content. Back navigation must recheck access. |

Open menus with click, Enter or Space. Close with Escape or outside click, return focus to the initiating control and keep actions reachable by keyboard. Theme choice persists independently of the current dataset. Honor the system theme on first visit.

## What the guide explains

Each section contains a visual, the operation, who controls it, a failure example and a link to the matching feature. Explain behavior in straightforward language. Do not expose scanner secrets, raw file snippets or sensitive thresholds beyond public policy.

1. **Import.** The user supplies four files. Explain synthetic-only use, resumable transfer, version ownership and incomplete uploads.
2. **Inspect.** Trace quarantine, malware checks, isolated parsing and blocked or unavailable scan outcomes.
3. **Validate.** Walk through a duplicate, a missing optional stop date and a laboratory unit conflict. Explain the disposition ledger.
4. **Protect.** Explain field allowlisting, stable scoped identifiers, date shifts, retained relationships and limits.
5. **Research.** Explain the index date, age at exposure, strict threshold and later-day requirement.
6. **Verify.** Show why equal counts can hide different memberships. Explain the protected comparison, snapshot and run history.
7. **Report.** Explain small-group suppression and subtraction risks, safe exports, replay limitations and deletion impact.

## Interactions by destination

**Home.** Keep the same five links for visitors and members. Members may also see authorized recent work and a first-import prompt. No invented sample activity. Keep the whole card clickable with one accessible link, a text title, a concrete description and a directional arrow.

**Datasets.** Accept drag and drop, keyboard-accessible file chooser and folder selection. Map the four required filenames, flag missing or repeated files before submission and show upload bytes separately from processing progress. Interruptions offer resume, replace or cancel. A finished transfer still awaits security approval.

**Quality.** Select a version and processing run. Display totals with denominators, affected rule counts and traceable dispositions. Show Passed, Failed, Pending, Review required, Unavailable or Blocked as text. Keep restricted diagnostics out of the public research view. Link to the execution that produced the findings.

**Research.** Use a two-column desktop layout. The left side holds editable criteria. The right side holds an approved distinct-patient count, optional privacy-approved attrition, verification, methods and export. Show the selected dataset version and the reference population for any denominator. A change to criteria, policy or snapshot marks the old result **Out of date** and disables export against that draft. Suppression replaces the entire sensitive result, including derived chart lengths, tooltips and accessible text. Verification failure blocks release. Never render suppression as zero.

**Runs.** Distinguish transfer, scanning, processing, verification and publication from query execution and release. Show actual measured progress, stage and time. Use an indeterminate status where the total is unknown. Retry creates an auditable attempt and cannot publish twice.

**Reports.** Show approved count, question, version, eligibility, verification scope, methods, limitations and timestamp. Shared definitions grant no data access. Recheck recipient permissions and privacy policy before delivery.

## Searchable dropdown contract

Diagnosis, medication, laboratory test and dataset selectors combine browse and typeahead. The magnifier focuses the field. The chevron opens the list even when the search is empty.

- Update visible matches on every edit. Rank code and exact-name matches, then prefixes, aliases and bounded spelling suggestions. Highlight matching text. A suggestion never silently changes a clinical code.
- Filter permitted cached vocabulary locally. Debounce remote lookups, discard out-of-order responses and scope caches to workspace, snapshot and vocabulary version. Never suggest individual patients or expose rare raw values.
- Arrow keys move the active option, Enter commits, Escape dismisses without replacing the prior selection. Provide a clear button, no-match message and retry action. Keep the selected code and unit visible where ambiguity matters.
- Use a labelled combobox and listbox, announce expanded state and active option, support touch and screen readers. See the [WAI-ARIA combobox pattern](https://www.w3.org/WAI/ARIA/apg/patterns/combobox/).

## Common states and responsive behavior

| Situation | Expected experience |
|---|---|
| Loading | Reserve final dimensions. Show skeletons for tables, charts and cards, expose busy state and keep headings available. |
| Empty | Explain why the view is empty and offer the permitted next action. |
| Error | Preserve correct input, identify the affected field or stage, show a safe retry or help option. |
| Destructive operation | Explain affected versions, reports and access. Require confirmation and appropriate reauthentication. |
| Changed draft | Warn before loss. Keep a visible distinction between edited and executed definitions. |
| Narrow screen | Collapse header links to an accessible menu containing all six items. Preserve the theme and account controls. Stack cards and criteria above results. |
| Wide screen | Bound content width, align labels and numbers, avoid stretching text into excessively long lines. |

Test 320, 375, 768, 1024 and 1440 CSS pixels, landscape and zoom. Avoid page-wide horizontal scrolling. Give wide tables their own labelled scroll region and charts a text equivalent. Target WCAG 2.2 AA, visible focus and 44 CSS pixel interactive hit areas. See [acceptance tests](14-verification.md).

## Freshness and recovery across pages

Bind each research request to account session, workspace, project, snapshot, revision and a monotonically increasing local request number. Once issued, bind its server execution ID too. Only the active request may replace results, warnings, pending states or export controls. A late response to **Q → V → Q** must never replace the most recent Q, even when the definitions match. Cancel obsolete requests when practical and always ignore their replies.

Use a separate sequence for each search field. Refresh local matches on every keystroke and start remote lookup after 150 ms without an edit. A clear, selection, catalog change or workspace switch invalidates pending replies. Abort polling and clear sensitive values on revocation, sign-out or a changed context. A stale draft may keep its criteria. Disable export until a matching result has current authorization and fresh delivery approval.

Datasets restores transfer progress from verified server receipts. Quality shows structural eligibility separately from limitations on a particular question. Runs distinguishes processing runs from research executions. Reports offers no downloadable file when withheld. Provide distinct accessible text for waiting, unavailable evidence, failed verification, suppression and retryable service failure under [the response rules](12-interfaces.md).

## Quality explanation flow

Keep the standard explanation visible in every eligible run. In A2 use [AI Analysis within Quality](28-ai-quality.md), reachable from Datasets and Runs. Only offer Explain with AI when permitted. Show a single server-selected mode, language, scope notice and a cancellable progress state. Keep priority, reason, practical checks and verification together. Use text labels alongside severity colors, accessible disclosure controls, keyboard focus restoration, reduced motion and live announcements for terminal changes. Preserve the selected run across retry. Announce a standard fallback honestly. Never show a role switch, placeholder AI navigation or partially generated text. Research-impact assistance belongs in F1 Research or Reports only.
