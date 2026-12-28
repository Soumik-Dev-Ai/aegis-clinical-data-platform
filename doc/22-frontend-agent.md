# Aegis frontend · Prompt for the implementation agent

> The client is now connected on the earlier build. For Part 3 preserve the approved design and extend the existing adapter per [chapter 30](30-clinical-questions.md#integration-contract). Test typeahead, concept roles, optional domains, stale results, keyboard use and protected explanations under T14. Add Quality AI only in Part 5. No chat.

Apply the Ponytail review throughout. Reuse existing components, native controls and installed dependencies first. Justify additional complexity with measured benefit. Preserve accessibility, visual fidelity, privacy, tests and error handling. Report known limits and evidence after each module. No plugin or chat history is required.

**How to use this brief.** Give the frontend agent this document, the four reference PNGs in the accompanying `assets` folder and the optional 28-ai-quality.md specification. The latter is a design reference until A2 or F1 is explicitly authorized. The instructions below address that agent. They cover one frontend build in parallel with backend development. Live service integration belongs to Core part C3.

---

## Your assignment

Build the complete, accessible, responsive frontend of **Aegis**, a clinical research platform for user-imported synthetic data. A researcher should be able to understand the method, sign in, import four related files, inspect quality, define a cohort, follow a run and read a permitted aggregate report. The primary experience is a working research tool. Give the landing page a distinctive editorial identity and make repeated analytical work quiet, precise and fast.

Own the client, its typed service boundary, reusable components, visual assets, isolated interface examples, automated client tests and handover notes. Preserve unrelated work. If the repository has an established frontend, inspect its conventions before editing. Treat an incomplete `preview/` experiment as a reference only. If there is no established client, use a dedicated `frontend/` directory. Do not modify the backend, private data, original mockups, infrastructure or other agents’ files. Do not deploy, provision services, import a dataset or use live credentials.

The preferred stack is React, TypeScript and Vite. Use semantic HTML, CSS Grid and Flexbox, accessible primitives, Motion for interactions that benefit from it and dynamically loaded Three.js for the hero. Prefer CSS for simple transitions. Keep the dependency set small. Explain each substantial dependency in the handoff. Preserve existing compatible tooling.

## Sources of visual truth

Open all four images before building if provided. The text below settles differences between them and describes the design if the images are unavailable.

| Reference | What to preserve |
|---|---|
| [Landing](assets/landing.png) | Ribbon-like A mark, confident serif headline, italic burgundy ending, suspended eight-arm glass sculpture, numbered explanation |
| [Home](assets/home.png) | Six-link header, numbered feature directory, two wide cards over three narrower cards, dimensional illustrations |
| [Light Research](assets/research-light.png) | Typography, warm palette, two-column criteria and results, open searchable list |
| [Dark Research](assets/research-dark.png) | Carbon canvas, graphite surfaces, sapphire interaction states, steel chart tones and high-contrast labels |

Use the **Home navigation** on every application page. The two Research images predate that decision. All pictured accounts, suggestions, counts, progress, denominators and verification badges are illustrative. Do not copy them into the working app. Recreate the visual composition using HTML and actual components. Never use a screenshot as the page, a flattened interactive canvas or a background containing text.

If the full project documentation is available, consult `doc/02-experience.md`, `03-motion.md`, `10-privacy.md`, `11-research.md`, `12-interfaces.md`, `14-verification.md` and `21-roadmap.md`. Use the approved service schema for field names when available. Flag unresolved differences in the handover instead of making up server behavior.

## Visual language

Use a small folded A brand mark and a strong sans-serif Aegis wordmark. Keep the header thin, separated by a fine rule, with a short underline under the active link. Use generous surrounding space, disciplined alignments, compact controls and a clear reading order. Keep decorative glass effects on the sculpture and feature artwork. Avoid generic gradient backgrounds, noisy panels, excessive pill badges, chatbot overlays, perpetual dashboard animation and fake statistics.

| Token | Light theme | Dark theme |
|---|---|---|
| Canvas | Warm ivory `#FAF6F0` | Carbon `#0C0E11` |
| Surface | Porcelain `#FFFEFC` | Graphite `#171B21` |
| Main text | Ink `#191615` | Silver white `#F3F5F8` |
| Secondary text | Warm gray `#5E554F` | Cool gray `#B6C0CE` |
| Primary button with white label | Burgundy `#900D2B` | Royal blue `#214ED6` |
| Text emphasis and focus | Wine `#86132D` | Pale sapphire `#A6C4FF` |
| Artwork | Ruby glass, subtle warm shadows | Sapphire glass, quiet blue reflections |

These are proposed starting tokens sampled by visual judgment. Verify contrast in context, including focus indicators, selected suggestions, charts, errors and disabled states. Keep the chosen ivory and burgundy light palette and carbon and blue dark palette. No pink or brown dark theme.

Use Instrument Serif for expressive display headings and DM Sans for navigation, controls, labels and data, with suitable system fallbacks. Use licensed, locally hosted, subset fonts where practical. Give numeric results tabular figures. Use a fluid headline, comfortable 16–18 px body text, an approximately 1440 px content maximum and responsive gutters around 16–48 px. Preserve readability under zoom. Use spacing and typographic hierarchy before adding containers. Keep status text understandable without color.

## Navigation, session and account

- Public header contains the wordmark linking to `/`, Home, How it works, theme control, Log in and Sign up. **Get started always opens `/home`**. How it works always opens its separate URL.
- Application header order is **Home · Datasets · Quality · Research · Runs · Reports**. No persistent sidebar or duplicate bottom navigation. At compact widths use a keyboard-accessible menu, keeping theme and account actions available. Show a contextual link to the guide.
- Every page, including authentication and guide pages, keeps the theme control beside the account area. Visitors see Log in and Sign up. Signed-in users see their avatar or initials. Use a stable placeholder during session discovery to avoid flashing the wrong identity.
- The avatar opens a popover with name, email, active role, workspace, team when available, switch workspace, account and security settings, permitted organization settings, help and Sign out. Label the trigger. Support Escape, outside click and reliable focus return.
- Honor the operating system color preference initially. Persist an explicit theme choice and motion preference independently of workspace data. Apply the theme before first paint. Keep the same route, form values and focus through a theme change.
- Visitors may explore Landing, How it works and Home. A protected feature click shows a neutral sign-in state with a validated internal return destination. Recheck the destination after authentication. Never expose a resource name, metadata or existence to an unauthorized visitor.

## The eight principal pages

### 1. Landing · `/`

Build an editorial hero with the text on the left and the asterisk on the right. Keep both actions usable immediately. Use the eyebrow “Clinical data platform” and headline **From clinical records to *cohort counts.*** Place the final phrase in italic theme accent. Suggested support copy is “Import synthetic records, define your criteria, and verify how each patient group is counted.” Include Get started and How it works. Below the hero, separate three numbered explanations with a hairline rule. Use **Import files**, **Define a cohort** and **Verify results**. State that the platform is for synthetic research data.

On mobile, keep the heading and links first, then the contained model and summary. Avoid fixed viewport heights, clipped controls and forced scroll effects.

#### The autonomous asterisk

Build one three-dimensional eight-arm asterisk from four stacked, beveled translucent plates representing patients, conditions, medications and observations. Use real depth, edge highlights, restrained refraction, a soft contact shadow and subtle orbital guide marks. A polished lightweight poster should occupy the reserved scene area before the renderer loads.

1. It **moves on its own** with no input. Every 3–7 seconds choose a different bounded target for angular velocity, orientation and slight drift. Use elapsed time and damped interpolation with continuous velocity. Allow changes in direction, with roughly 15° of tilt around a readable three-quarter view and about 3% center drift. Avoid uniform rotation, looping bounce and random frame jitter.
2. Keep every projected corner inside the stage, including separated plates. Keep the headline, links and controls fixed. Never cover a click target. The sculpture encodes no user data.
3. Allow drag, touch and arrow keys when focused. Preserve vertical page scrolling. On release, blend into autonomous movement from the current pose. A deliberate pause wins over automatic resumption.
4. Add labelled Play/Pause, Separate/Reassemble layers and Reset controls. Reset and the focused Home key restore the composed pose while respecting pause. Include a short “Drag to rotate” cue and keyboard instructions. Never announce per-frame motion.
5. Respect reduced motion by defaulting to still artwork and permitting explicit play. Suspend offscreen or hidden rendering. Reset the frame clock on return. Preserve the current play preference. On graphics loss or sustained slow frames, show the lightweight still and remove unavailable controls.
6. Load 3D only on Landing. Adapt pixel ratio, shadows, reflection complexity and frame rate to the device. Reuse geometry and dispose of GPU resources, observers, handlers and loops on unmount. Use a repeatable motion seed for tests only.

### 2. How it works · `/how-it-works`

Provide a real shareable page with a short introduction, anchored contents and seven illustrated sections. For each, explain what happens, who controls it, a failure outcome and the relevant destination. Use safe conceptual diagrams. Provide a return to Home.

| Section | Message |
|---|---|
| Import | The user chooses four related synthetic files. An interrupted transfer can resume. |
| Inspect | Quarantine precedes trusted processing. An unavailable scan keeps the import pending. |
| Validate | Missing fields, duplicates, units and broken references receive traceable dispositions. |
| Protect | Identifiers stay private. Only approved aggregate findings reach researchers. |
| Research | Criteria, first exposure, age and calendar-day timing define the question. |
| Verify | Explain the difference between evaluation, independent agreement and permission to release. Describe optional checks accurately for the current build. |
| Report | Explain withheld small groups, safe downloads, version history and limits of interpretation. |

### 3. Home · `/home`

Use the eyebrow “Platform home”, headline “Your research *workspace*”, a one-line orientation and a How it works link. Desktop has two wide illustrated cards with text beside the art and three narrower cards with art above the text. Reflow to two columns and then one, preserving reading order. Each entire card is one accessible link with stable copy, number, directional arrow and a restrained depth response on hover or focus. One tap navigates. No nested buttons.

| Number and card | Link | Artwork and useful copy |
|---|---|---|
| 01 Datasets | `/datasets` | Stacked glass disks. Import four CSV files and manage dataset versions. |
| 02 Quality | `/quality` | Clear shield with a check. Review missing values, duplicates and rejected rows. |
| 03 Research | `/research` | Dimensional lens. Choose a diagnosis, medication and lab threshold. |
| 04 Runs | `/runs` | Stopwatch. Follow processing stages and query progress. |
| 05 Reports | `/reports` | Layered document and bars. Review results, methods and verification checks. |

Prefer optimized illustrations with transient CSS depth over five permanent render loops. Use both theme treatments. An authenticated person may see permitted recent work. An empty account gets an import invitation without fictional activity.

### 4. Datasets · `/datasets`

Provide authorized search, filters, pagination, version and state. Use `/datasets/import` for the guided upload and `/datasets/{id}` for version history. Collect dataset name, workspace, purpose, source declaration and optional project or version notes. Require explicit user selection. Accept the four files `patients.csv`, `conditions.csv`, `medications.csv` and `observations.csv`, a folder or a supported ZIP when enabled.

Show a keyboard-accessible picker beside drag and drop. Detect missing or duplicate file roles early. Enforce service-provided transfer limits. Use the scoped upload session and part permissions. Never parse records for research, unpack ZIPs in the browser or claim antivirus clearance. Distinguish transfer bytes, quarantine, scan, validation, processing, verification, review and activation. Resume only from trusted receipts. Explain cancellation, expired sessions, conflicts and retry. Restore the prior active version on screen after a failed candidate. Require confirmation for archive or deletion and show only permitted consequences.

### 5. Quality · `/quality`

Select a dataset version and processing run. Show security state, reconciliation, accepted, rejected, duplicate and unresolved record categories, reasons and denominators only when supplied and approved. Label withheld, unavailable, pending and failed states. Separate structural readiness from question-specific evidence. Connect a finding to the correct import run. Use sanitized rule names, never raw row fragments or patient identifiers. Reserve optional sections for drift, mapping coverage, date-shift equivalence and independent checks. Hide sections without permission or evidence.

#### Optional later work in Quality

**Core build.** Give actionable plain-language guidance from safe server codes. Missing local selections may have no run. Keep missing, rejected, blocked, held, duplicate and unavailable evidence distinct. No AI dependency or placeholder.

**Only when A2 is authorized.** Follow [the complete AI quality contract](28-ai-quality.md). Extend the existing service adapter and Quality page. Require server capabilities, scoped to the selected import attempt. Show Explain with AI, a processing notice, language selector and exactly one server-resolved presentation. Owners default to Simple, data managers Technical and assigned reviewers Researcher. Never send a mode or API key. Do not expose a mode switch, free-text prompt or model selector.

Keep the ordinary report visible. Accept one complete validated response. Show the selected scope, origin, as-of time, grouped issues, evidence labels, possible causes, checklist, verification steps, permitted preset questions and authorized download. Handle queued, running, cancelled, expired, disabled, local fallback, stale and revoked states. Stop polling and discard stale responses on navigation, role, workspace or run change. No persistent browser cache. Announce completion, support keyboard use, small displays and both themes. Test Q04–Q15 with distinct sessions and repeat Q15 in A3. AI research-impact explanation belongs solely to Future F1 in Research or Reports.

### 6. Research · `/research` and `/research/{id}`

Use a title, selected dataset and snapshot, methods link and controlled export. Desktop has a narrower left criteria panel and a larger results panel. Stack criteria first on small screens. Keep run and edit controls reachable with a mobile keyboard open.

- Provide a reusable question template, editable criteria, a plain-language summary and an explicit **Run query** button. Editing criteria never starts a clinical computation on each keystroke.
- The required template uses diagnosis SNOMED CT `44054006` at any date, first recorded metformin-containing prescription, minimum age 18 at that first exposure, and a LOINC `4548-4` HbA1c value strictly greater than 5.7% on a later calendar day. Keep code, unit, operator and timing visible. Preserve numeric input as a decimal string. Follow the server's supported options.
- A researcher may change allowed criteria, save a revision and rerun on an explicitly selected snapshot. Display the definition actually executed. An edit marks the previous result **Out of date** and disables its export against the changed draft.
- Render only the approved distinct-person count and explicitly permitted context. The optional denominator, attrition chart, methods and verification have independent availability. Never calculate a missing total, percentage, bar or comparison. Render a verification badge only when the response attests to the displayed execution and scope.

#### Searchable dropdowns

Each diagnosis, medication, lab and dataset selector combines a visible search button, editable text field and chevron. The search button focuses and opens the field. The chevron browses permitted options even with empty input. Filter available approved vocabulary after every character. Rank exact code or label, prefix, recognized alias and similar spellings. Debounce remote lookup by about 150 ms. Highlight matched text safely. Display name, code and system or unit where relevant.

Use labelled combobox and listbox semantics. Arrow keys move, Enter commits, Escape closes without replacing the previous selection and Clear resets. Include loading, no matches and retry. Support touch and keyboard-only selection. Keep an independent request sequence per field. Ignore late replies after clear, selection, context switch or a newer edit. Similar words never silently replace the selected clinical concept. No patient searches or suggestion counts.

### 7. Runs · `/runs` and `/runs/{id}`

Separate import runs from research executions using a type discriminator and opaque reference. Filter by time, dataset, status and type. Show stage timeline, start, elapsed time, honest progress, permitted actions, safe issue summaries and links to the matching input or result. Use indeterminate progress when total work is unknown. Cancel or retry only with server permission. Preserve attempt history and handle stale-state conflict by refreshing. Use the correct service route for the resource type.

### 8. Reports · `/reports` and `/reports/{id}`

Show permitted reports, revision, snapshot, methods, timestamp, limitations and verification scope. A report link identifies the resource. Every open, export and download requires current permission. Request an expiring ticket only on deliberate download and redeem through the authenticated service. Do not retain the ticket in browser storage, URL, history or logs. On revocation or expiry, stop delivery, clear stale content and offer a safe retry if authorized. No file for withheld outputs.

## Supporting flows

| Routes | Required behavior |
|---|---|
| `/login`, `/signup`, `/verify`, `/recover` | Accessible validation, verified address, MFA when required, recovery and generic account errors. Preserve the permitted internal return route. |
| `/invitations/accept` | Confirm expected identity, role, expiry, scope and policies. Handle expired or revoked invitations without exposing other organizations. |
| `/account` | Profile, preferences, security, active sessions and revocation. Confirm sensitive operations and respect reauthentication. |
| `/settings/workspace` | Display authorized members, invitations, projects, roles, policies and operational limits. Use capability-based sections for advanced team and review controls. Protect last-owner actions and show service conflicts. |

## Service boundary and states

**Current C1 integration facts.** Base path is `/api/v1`. Initialize CSRF with GET `/session` and refresh after sign-in. User can be null. GET `/workspaces` returns items with workspace_id, workspace__name, workspace__personal and role. Map these once in the adapter. Prefix current dataset, import and quality calls with `/workspaces/{workspace_id}`. POST `/uploads` under this prefix returns id, dataset_id, status, part_bytes and expires_at. GET the same upload by ID for importer receipts using digest. Authorization uses sha256. Upload parts with PUT, then POST to the completion suffix. Cancellation uses POST on the cancel suffix. Dataset detail includes versions. Quality uses the import ID in `/runs/{id}/quality`. Review, baseline and candidate are private states. No research execution, combined run list, publication, download or certification API exists in C1. Treat these later operations as proposed. Keep live connection work in C3.

Keep one typed client adapter with a configurable base URL, normally `/api/v1`. Use the supplied authenticated session and CSRF contract. Keep private responses in short-lived memory only. No bearer tokens in local storage, direct database access, third-party telemetry payloads or unapproved model calls. Never send raw selected files anywhere except the explicitly authorized transfer destination.

| Feature | Expected service operations |
|---|---|
| Account | Session discovery, signup, login, verify, recover, logout, memberships and workspace selection. Confirm exact MFA and session paths with the contract owner. |
| Import | Create upload, retrieve receipts, authorize parts, complete or cancel. List datasets, versions and capabilities. Request publication only when permitted. |
| Quality and Runs | List runs, inspect import stages and quality, cancel or retry, poll research execution status and fetch a result separately. |
| Research | Search concepts, validate, explain, save a revision, request a count or execute saved research. Preserve server references and typed values. |
| Reports | List and retrieve authorized reports, methods and reproducibility, then obtain and redeem a one-use ticket. |

Use one isolated development adapter for contract examples and one live adapter. Keep request handling outside page components. Missing operations must produce a documented unavailable state and a handover question. Never silently fall back to example responses, client-side aggregation or simulated authorization in production. Exercises may use interface-only fixtures in a clearly identified test harness. Do not create patient records or prepopulate the real product.

| Response | What the person sees |
|---|---|
| 200 approved | Only fields explicitly returned and approved. Enable relevant actions for this execution. |
| 200 suppressed | “Result withheld under the applicable privacy policy.” Remove count, denominator, chart, tooltip, export and any earlier result. |
| 202 pending | Status and execution reference. Honor Retry-After, otherwise poll after two seconds with backoff up to 15 seconds. Stop on completion, cancellation or scope change. |
| 400 or 422 | Field-specific correction for invalid criteria. Show a separate neutral evidence-unavailable message when the service identifies missing capability. |
| 401, 403 or 404 | Reauthenticate or show neutral denial as appropriate. Clear private content before changing context. |
| 409 or 410 | Refresh stale state or explain expiry. Verification disagreement blocks results. Preserve valid draft input within the authorized context. Never silently rerun changed inputs. |
| 413 or 415 | Explain transfer size or format limits and offer supported file selection. |
| 429 or 503 | Show retry guidance or unavailable state. Do not infer the result or declare an inspection successful. |

**Freshness rule.** Bind each action to the current session, workspace, project, snapshot, revision, request sequence and returned execution ID. For Q → V → Q, the first Q must never replace the latest Q. Cancel obsolete requests when possible and ignore late replies regardless. Clear private views and caches on logout, revoked access, workspace changes and browser-history restoration until revalidated. No hidden suppressed values in the DOM, SVG geometry, accessibility labels, URLs, logs, print output or client-generated files.

**One build across phases.** Ship the Core journey with optional modules absent. Make room for verification details in Quality and Reports, review controls in existing administration views and permitted comparisons in Research. Drive visibility from server capabilities. Avoid empty tabs, fake badges, disabled promotional tiles or new primary navigation. Keep optional A2 and F1 AI, connectors and advanced statistical engines out of the Core build. New modules can need dedicated work later. Preserve the shared shell and existing page contracts.

## Performance and accessibility acceptance

- Target WCAG 2.2 AA. Provide a skip link, landmarks, heading order, visible focus, error summaries associated with fields, proper dialog focus handling, labelled icon buttons and accessible status updates. Aim for 44 px touch targets. Provide textual equivalents for permitted charts.
- Test 320, 375, 768, 1024 and 1440 CSS pixels, mobile landscape, high zoom, light and dark, keyboard, screen reader and reduced motion. Keep wide tables within a labelled scroll region. No page-wide horizontal scroll or hover-only functionality.
- Reserve stable skeleton dimensions for cards, tables and charts. Show distinct empty, stale, blocked, pending, failed, withheld, offline and retry states. Announce meaningful status changes only. Preserve safe draft fields on recoverable errors.
- Split bundles by route. Keep the header and primary content usable without waiting for charts, 3D or secondary fonts. Optimize image dimensions, load offscreen art lazily and remove GPU work on route change. Avoid requests on every animation frame or full-page rerenders while typing.
- Aim for field p75 LCP ≤ 2.5 seconds, INP ≤ 200 ms and CLS ≤ 0.1 by device class. Aim for 60 fps on desktop and 30–60 fps on constrained mobile while controls remain responsive. Report lab measurements, hardware and test limitations separately. Do not claim field performance from a local trace.

## Deliver before C3

1. Working client source, dependency lockfile, clean setup, build, type-check, test and preview instructions. Identify configuration keys without supplying secrets. Provide a route and component inventory and document how to switch to live services.
2. Typed adapter, interface-only test fixtures, mapping of each feature to its service operation and a list of unconfirmed contract fields. Prove that the production bundle cannot fall back to simulated data.
3. Regression results for all links, menu and auth states, both themes, combobox behavior, six Q → V → Q reply orders, workspace changes, hidden-number checks, denied downloads, delayed network, interrupted transfer, state restoration and unsupported graphics.
4. Desktop and mobile captures of all eight pages in both themes, with representative empty, pending, withheld and error states. Record a brief motion demonstration showing hands-free drift, drag, pause, layer separation and fallback. Keep private data out of captures.
5. Measurements for initial load, interaction responsiveness, layout shift, bundle size and animation stability. Document unresolved defects, environment limitations and exact checks still requiring a live backend. Include a short walkthrough for the project owner explaining the design and the request lifecycle.

State separately what was built, what was tested with the isolated adapter and what still requires live integration. A frontend-only run cannot establish operational security, a clinical answer or successful end-to-end deployment.
