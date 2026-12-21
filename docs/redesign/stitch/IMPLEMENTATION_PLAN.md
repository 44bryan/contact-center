# Implementation plan: MICEI Connect AI redesign

Status: waiting for final approval. No application code changes until then.

## Ground rules

- No change to the FastAPI backend, database schema, API contracts, sign-in, two-step verification, WebSocket, roles, permissions, workflow states or report exports.
- No sample figures in application pages. Every number comes from an existing endpoint, or the panel is left out.
- The Stitch screens are visual references, not code. Components are rebuilt in the existing React and CSS.
- One branch per step, each shippable alone. Production deployment needs separate approval.

## What the app already has

- All tokens are CSS custom properties in `frontend/src/index.css`, mapped into Tailwind.
- Light and dark switch through a `.dark` class set in `frontend/src/lib/app.tsx`.
- Shared parts are in `components/ui.tsx`, `components/records.tsx` and `components/charts.tsx`.

So themes and most of the new look are token and shared-component changes.

## Steps

| # | Step | Main files | Done when |
|---|---|---|---|
| 1 | Logo B, favicon, app icon | `public/`, `App.tsx`, sign-in | Logo correct in light and dark |
| 2 | Six themes with light and dark | `index.css`, `lib/app.tsx`, Settings or My account | Values match `themes.json`; choice remembered in the browser |
| 3 | Shared shell | `App.tsx`, `index.css` | Every route listed, permission filtering unchanged, phone tab bar works |
| 4 | Shared components: tables, figure strips, status chips, filters, charts | `components/` | No page needs its own copy |
| 5 | Workspace pages: overview, inbox, calls, tickets, notifications | `pages/Analytics`, `Inbox`, `Extras`, `Operations` | Existing actions all still work |
| 6 | Patient engagement and marketing pages | `pages/Operations`, `Engagement`, `Extras` | Unavailable sending stays clearly marked |
| 7 | AI, knowledge and analytics pages | `pages/AI`, `Knowledge`, `Analytics`, `Quality`, `Targets` | Charts use existing endpoints only |
| 8 | Administration and sign-in | `pages/Admin`, `Extras`, `App.tsx` | Permission matrix read-only, as today |
| 9 | Phone, tablet and accessibility pass | all | Checked at 375, 768, 1024, 1280, 1440 and 1920 px, in English and French |

## Checks for every step

- `npm run typecheck` and `npm run build`
- Existing end-to-end checks in `frontend/e2e`, and the backend tests (unchanged, so they should stay green)
- axe scan, keyboard pass, and `python docs/redesign/stitch/themes.py` for contrast
- Screenshots compared with the matching design

## Theme storage

The theme choice stays in the browser. Saving it to the user account needs a backend field, so it is listed under proposals.

## Proposed, needs backend work (not part of the steps above)

| Proposal | Design | Needs |
|---|---|---|
| Email mailbox with attachments | F01, M03 | Mail server, message and attachment storage, new endpoints |
| Newsletter studio with blocks, images, audience, test send | F02 | Sending service, media storage |
| Campaign calendar, audiences, engagement | F03 | Audience queries, delivery events |
| Channel configuration screen | F04 | Secure server-side credential storage and audit |
| Saved theme on the account | | One user preference field |
| Busiest hours, cost by provider, sentiment trend | | New aggregate queries |

## Before release

- Official institutional logo file from the hospital, with permission to use it.
- French wording reviewed by a fluent speaker.
- Design figures and names are invented samples and must not be copied into the application.
