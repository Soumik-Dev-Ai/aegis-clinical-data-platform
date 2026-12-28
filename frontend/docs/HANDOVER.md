# Pre-integration frontend handover

**Historical record.** The [current integration guide](../../doc/27-core-integration.md) supersedes the proposed routes, build commands and test status below.

## 1. Status

| | What |
|---|---|
| **Built** | All eight pages, supporting account, invitation and workspace flows, typed adapter, live adapter, resumable transfer, 3D hero with still fallback, both themes. |
| **Tested with the isolated adapter only** | Navigation, gating, research ordering, withheld results, denied downloads, interrupted transfer, restoration, combobox, structure checks. |
| **Needs live integration (C3)** | Every service call, authentication, CSRF, permissions, real upload destinations, ticket redemption, privacy behaviour. |

A frontend-only run establishes no operational security, clinical answer or end-to-end deployment.

### Inputs that were not available
- **The four reference PNGs and `doc/` files were not in the repository.** Composition follows the written brief. Compare against the mockups before sign-off.
- **No service schema was supplied.** Every path and field below is a proposal.

## 2. Walkthrough for the project owner

**Design.** A warm ivory and burgundy editorial landing page, and a carbon and sapphire dark theme. Serif headlines end in an italic accent. Working pages use rules, spacing and tables rather than boxes. The sculpture's four plates stand for the four imported files and encode no data.

**A request, start to finish (Research).**
1. Editing changes only a local draft. Nothing is computed.
2. **Run query** takes a new sequence number and cancels the previous one.
3. The draft is validated, then executed.
4. A pending reply is polled (Retry-After, else 2 s backing off to 15 s).
5. Each reply is used only if its sequence is still current and its execution ID matches.
6. Replies are rebuilt from an allow-list, so a withheld reply cannot carry a number into memory.
7. Editing afterwards marks the result **Out of date** and disables export.
8. Logout, workspace change, ended session or history restoration rebuilds private views from nothing. Drafts stay in memory, keyed to the same user and workspace.

## 3. Routes and components

| Route | Module |
|---|---|
| `/`, `/how-it-works`, `/home` | `pages/Landing`, `HowItWorks`, `Home` |
| `/datasets`, `/datasets/import`, `/datasets/{id}` | `pages/Datasets`, `DatasetImport`, `DatasetDetail` |
| `/quality?dataset=&run=` | `pages/Quality` |
| `/research`, `/research/{id}` | `pages/Research`, `pages/research/*` |
| `/runs`, `/runs/{id}?type=import\|research` | `pages/Runs`, `RunDetail` |
| `/reports`, `/reports/{id}` | `pages/Reports`, `ReportDetail` |
| `/login`, `/signup`, `/verify`, `/recover` | `pages/Auth` |
| `/invitations/accept`, `/account`, `/settings/workspace` | `pages/Invitation`, `Account`, `Workspace` |

Shared: `Header`, `Combobox` (+`rank`), `Dialog`, `Pagination`, `ui` (states, fields, status, gate), `FeatureArt`, `hero/*`.
State: `session` (scope and drafts), `preferences`, `useResource`. Service: `types`, `live`, `errors`, `freshness`, `polling`, `upload`, `download`.

With hash routing, URLs look like `/#/reports/id` and remain shareable.

## 4. Feature to service operation (all UNCONFIRMED)

| Feature | Adapter method → proposed request |
|---|---|
| Session | `getSession` GET `/session` (401 = signed out) |
| Account entry | `signup`, `login`, `verifyMfa`, `verifyEmail`, `recover`, `logout` POST `/auth/{signup,login,mfa,verify,recover,logout}` |
| Workspace | `selectWorkspace` POST `/session/workspace` |
| Invitation | `inspectInvitation`, `acceptInvitation` POST `/invitations/{inspect,accept}` |
| Account | GET `/account`; PATCH `/account/profile`; POST `/account/password`; DELETE `/account/sessions/{id}` |
| Administration | GET `/workspace/settings`; `/workspace/invitations[/{id}]`; `/workspace/members/{id}` |
| Datasets | GET `/datasets`, `/datasets/{id}`; POST `…/versions/{v}/publish`, `…/archive`; DELETE `/datasets/{id}` |
| Import | GET `/uploads/capabilities`; POST `/uploads`; GET `/uploads/{id}`; POST `…/parts`, `…/complete`; DELETE `/uploads/{id}` |
| Runs | GET `/runs`; import `/imports/runs/{id}[/cancel\|retry]`; research `/research/executions/{id}/run[/cancel\|retry]` |
| Quality | GET `/imports/runs/{id}/quality` |
| Research | GET `/research/options`, `/concepts?field&q`, `/research/{id}`; POST `/research/validate`, `/research`, `/research/{id}/revisions`, `/research/executions`; GET `/research/executions/{id}` then `…/result` |
| Reports | GET `/reports`, `/reports/{id}` (methods and reproducibility embedded); POST `/reports/{id}/tickets`, `/research/executions/{id}/tickets`, `/tickets/redeem` |

### Questions for the contract owner
1. Confirm all paths, especially MFA, session, and the two run routes.
2. Are counts decimal **strings**? The client rejects a numeric count.
3. Is `outcome` (`approved`, `suppressed`, `pending`) the discriminator, with `executionId` on every execution reply? Is `status: succeeded` the signal to fetch `/result`?
4. Which code system and value set define "metformin-containing"? The client assumes RxNorm `6809`.
5. Exact operator and lab-timing enumerations.
6. Does the capability list (`dataset.import`, `research.execute`, `research.save`, `workspace.view_settings`) match the server's?
7. Error codes assumed: `capability_unavailable`, `verification_disagreement`, `last_owner`, `reauthentication_required`.
8. Upload part size, receipt shape, expiry, and destination origins (needed for CSP).
9. Is there a separate explanation operation? The client shows its own plain-language restatement and does not yet display a server explanation.
10. Separate methods and reproducibility endpoints, or embedded as assumed?
11. Password policy (the client asks for 12 characters) and MFA enrolment flow.
12. Should a research run link to its stored result? It currently links to the saved question.

### Switching to live services
Production already uses `createLiveAdapter` and nothing else. Set `VITE_API_BASE_URL`, serve over HTTPS with same-site session cookies, adjust `service/live.ts` and `service/types.ts` to the signed-off schema, and remove `.env` and `public/harness/`.

**No simulated fallback:** `tests/bundle.test.ts` asserts that no production source imports `src/harness` and that `dist/index.html` holds none of its markers. A test also shows the live adapter against a missing service renders only "Service unavailable".

## 5. Dependencies

| Package | Why |
|---|---|
| `three` | The sculpture. Loaded dynamically, Landing only. |
| `@fontsource/instrument-serif`, `@fontsource/dm-sans` | Local OFL fonts, Latin subsets. |
| `vitest`, `jsdom`, Testing Library, `axe-core`, `playwright` | Tests and browser acceptance (development only). |

Motion and a router library were not added: CSS transitions and a small router cover the need.

## 6. Test evidence

`npx vitest run`: 64 passing. Includes all six Q → V → Q reply orders, combobox keyboard, late-reply and retry behaviour, workspace switch and restoration, hidden-number checks, denied download, delayed polling, interrupted-transfer resume, draft through reauthentication, missing-WebGL fallback, return-path safety, sculpture bounds and motion continuity, axe structure on 18 routes.

`scripts/acceptance.mjs` (headless Chromium):
- `docs/audit.txt`: no horizontal overflow at 320, 375, 768, 1024, 1440 and 812×375; no axe WCAG A/AA findings in either theme; no undersized buttons or fields found.
- `docs/captures/`: eight pages × two themes × desktop and mobile, plus empty, pending, withheld, error and signed-out states. Fixtures only.
- `docs/captures/motion-demo.webm`: drift, drag, pause (frames identical while paused), separation, reassembly, forced graphics loss to still.

Calculated contrast (both themes): focus ring ≥ 9:1, field borders ≥ 3.8:1, chart on track ≥ 7.4:1, disabled and error text ≥ 6:1.

## 7. Measurements (lab, not field)

Headless Chromium in a Linux sandbox, **software WebGL with no GPU**, local server, one run each. Raw data: `docs/measurements.json`.

| Profile | LCP | CLS | Worst interaction |
|---|---|---|---|
| Desktop | 0.16–0.18 s | ≤ 0.001 | 32 ms Home; ~280 ms Landing |
| Mobile, 4× CPU, slow 4G | ~2.05 s | ≤ 0.003 | ≤ 140 ms |

- **Landing desktop interaction exceeds the 200 ms target** here, including with motion paused, when a theme change redraws the scene in software. Re-measure on a GPU.
- **Animation ran at about 6–10 fps** in software. Slow rendering first lowers resolution, then switches to the still image. The 60 fps and 30–60 fps targets are **unverified**.
- Sizes: single file 980 kB (321 kB gzip), with fonts and Three.js inlined. Split build: main JS 224 kB (71 kB gzip), 3D chunk 520 kB (133 kB gzip), CSS 24 kB, route chunks under 14 kB.

## 8. Known limitations and defects

- **The default build cannot split by route:** the existing config inlines everything. Use `vite.split.config.ts` for a real host.
- **Not tested:** screen readers, browser zoom (only the 320 px reflow equivalent), physical touch devices, Safari, Firefox, real mobile keyboards.
- Resume works while the import page stays open. After reload or navigation the transfer stops and cannot be resumed from the UI; the upload stays on the service until it expires.
- Dataset filter menus on Runs and Quality's initial list use the first page of datasets (Quality's search queries the service).
- Drafts and unsaved results are lost on reload, by design.
- No Content Security Policy is set; configure it on the host. The inline theme script needs a hash.
- `npm audit`: no production advisories. The scaffold's `vite@7.3.7` has a development-server advisory; `npm install -D vite@7.3.8` patches it. Do not expose the dev server to a network meanwhile.

## 9. Checks that still need a live backend

- Session, CSRF, cookie and CORS behaviour; MFA; recovery; invitation expiry.
- Permission revocation on open, export and download; one-use ticket replay.
- Suppression as actually serialised, including reports and quality.
- Real transfer interruption, part expiry, conflicts and limits; quarantine and scan outage.
- Optimistic-concurrency conflicts on cancel and retry; last-owner protection.
- Field performance.
