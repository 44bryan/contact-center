# Prototype completion tracker

Updated 21 December 2026. 37 of 37 screens are built. The design was approved and is now in the React application: see [IMPLEMENTATION_TRACKER.md](IMPLEMENTATION_TRACKER.md).

Run it: `python docs/redesign/prototype/serve.py`, then open http://127.0.0.1:4173/ (prototype) or http://127.0.0.1:4173/review.html (every page on one screen). All data is invented.

| # | Route | Page | Module | Computer, tablet, phone | Light and dark | English and French | Loading, error, offline, no permission | Empty state | React implementation |
|---|---|---|---|---|---|---|---|---|---|
| 1 | `/` | Overview | `overview.js` | Yes | Yes | Yes | Yes | Yes | Done |
| 2 | `/inbox` | Inbox | `inbox.js` | Yes | Yes | Yes | Yes | Yes | Done |
| 3 | `/calls` | Calls | `work.js` | Yes | Yes | Yes | Yes | Yes | Done |
| 4 | `/tickets` | Tickets | `work.js` | Yes | Yes | Yes | Yes | Yes | Done |
| 5 | `/notifications` | Notifications | `work.js` | Yes | Yes | Yes | Yes | Yes | Done |
| 6 | `/contacts` | Contacts | `patients.js` | Yes | Yes | Yes | Yes | Yes | Done |
| 7 | `/appointments` | Appointments | `patients.js` | Yes | Yes | Yes | Yes | Yes | Done |
| 8 | `/feedback` | Feedback | `patients.js` | Yes | Yes | Yes | Yes | Yes | Done |
| 9 | `/referrals` | Referrals | `patients.js` | Yes | Yes | Yes | Yes | Yes | Done |
| 10 | `/outreach` | Outreach | `patients.js` | Yes | Yes | Yes | Yes | Yes | Done |
| 11 | `/campaigns` | Campaigns | `marketing.js` | Yes | Yes | Yes | Yes | Yes | Done |
| 12 | `/newsletters/email` | Newsletters | `marketing.js` | Yes | Yes | Yes | Yes | Yes | Done |
| 13 | `/newsletters/whatsapp` | WhatsApp | `marketing.js` | Yes | Yes | Yes | Yes | Yes | Done |
| 14 | `/webchat` | Web Chat | `marketing.js` | Yes | Yes | Yes | Yes | Always has content | Done |
| 15 | `/ai/agents` | AI Agents | `ai.js` | Yes | Yes | Yes | Yes | Yes | Done |
| 16 | `/knowledge` | Knowledge Base | `ai.js` | Yes | Yes | Yes | Yes | Yes | Done |
| 17 | `/automation` | Automation | `ai.js` | Yes | Yes | Yes | Yes | Yes | Done |
| 18 | `/workflows` | Workflows | `ai.js` | Yes | Yes | Yes | Yes | Yes | Done |
| 19 | `/ai/playground` | Playground | `ai.js` | Yes | Yes | Yes | Yes | Yes | Done |
| 20 | `/ai/providers` | Providers | `ai.js` | Yes | Yes | Yes | Yes | Yes | Done |
| 21 | `/ai/governance` | Governance | `ai.js` | Yes | Yes | Yes | Yes | Always has content | Done |
| 22 | `/reports` | Reports | `analytics.js` | Yes | Yes | Yes | Yes | Yes | Done |
| 23 | `/costs` | Costs | `analytics.js` | Yes | Yes | Yes | Yes | Yes | Done |
| 24 | `/sentiment` | Sentiment | `analytics.js` | Yes | Yes | Yes | Yes | Yes | Done |
| 25 | `/workforce` | Workforce | `analytics.js` | Yes | Yes | Yes | Yes | Yes | Done |
| 26 | `/qa` | QA | `analytics.js` | Yes | Yes | Yes | Yes | Yes | Done |
| 27 | `/bi-assistant` | BI Assistant | `analytics.js` | Yes | Yes | Yes | Yes | Yes | Done |
| 28 | `/services` | Services & Pricing | `admin.js` | Yes | Yes | Yes | Yes | Yes | Done |
| 29 | `/sla` | SLA Policies | `admin.js` | Yes | Yes | Yes | Yes | Yes | Done |
| 30 | `/users` | Users & Roles | `admin.js` | Yes | Yes | Yes | Yes | Yes | Done |
| 31 | `/integrations` | Integrations | `admin.js` | Yes | Yes | Yes | Yes | Always has content | Done |
| 32 | `/audit` | Audit Logs | `admin.js` | Yes | Yes | Yes | Yes | Yes | Done |
| 33 | `/health` | System Health | `admin.js` | Yes | Yes | Yes | Yes | Yes | Done |
| 34 | `/backups` | Backups | `admin.js` | Yes | Yes | Yes | Yes | Yes | Done |
| 35 | `/settings` | Settings | `admin.js` | Yes | Yes | Yes | Yes | Always has content | Done |
| 36 | `/account` | My Account | `admin.js` | Yes | Yes | Yes | Yes | Always has content | Done |
| 37 | `/login` | Sign in, with code step | `admin.js` | Yes | Yes | Yes | Yes | Not applicable | Done |

The call simulator and the patient-message simulator are inside `/calls` and `/inbox`, as in the current app.

## Checks run on the prototype (Chrome, headless)

| Check | Result |
|---|---|
| 37 screens in 6 combinations of size (1440, 1024, 768, 375), theme and language: script errors, sideways overflow, clipped text, small touch targets, axe WCAG A/AA rules | 222 of 222 clean |
| 36 pages in 6 state, size and theme combinations | 216 checked. 12 notes, all expected: five pages always have content, and the cost simulator keeps its rows |
| Every reachable control pressed, in French on a computer and in English on a phone | 129 actions, no errors |
| Untranslated text | None found |
| Behaviour tests (sign-in, roles, approval rules, booking, unsaved changes, focus, offline) | 23 of 23 pass |

Not tested: Firefox, Safari, a real phone, a real screen reader, and French reviewed by a native speaker. The menu, routes and roles were compared with `App.tsx` and `security.py`.

## Defects found in the current application

Found by reading the code. Each must be reproduced before it is fixed.

| # | Where | Problem | Plan |
|---|---|---|---|
| 1 | `Analytics.tsx`, BI Assistant | Reads fields the API does not return (`total_conversations`, `total_cost_usd` and others; the API returns `totals.*`, `total_usd`), so answers show N/A, ? or $0.00 | Fix, with a regression test |
| 2 | `Extras.tsx`, notifications | A click sets `window.location.hash` to empty, left over from old routing | Fix, with a regression test |
| 3 | `Operations.tsx`, outreach | Shown to anyone with `appointments.view`, but the API needs `settings.manage` to create events or register patients, so those staff get a refusal | Hide the controls when the permission is missing |
| 4 | `Analytics.tsx`, sentiment | Run analysis is shown with `dashboard.view`, but the API needs `settings.manage` | Hide the control when the permission is missing |
| 5 | QA and referral forms | Staff must type internal IDs | Use pickers |
| 6 | Referral and campaign types | Values differ between model comments and the frontend | Check against the API before changing |
| 7 | Translation | French is incomplete | Complete the dictionary |

Decision for the hospital, not a frontend fix: the API lets anyone with `conversations.view`, including the read-only Auditor role, create and edit QA scorecards. The redesign keeps this rule.
