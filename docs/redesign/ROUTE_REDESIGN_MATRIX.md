# Route redesign matrix

> **Status, 21 December 2026:** every route is now designed in the browser prototype. See [PROTOTYPE_TRACKER.md](PROTOTYPE_TRACKER.md) for current status; it replaces the status column below.

21 December 2026. Routes and permissions come from `frontend/src/App.tsx`, not the handoff docs.

Figma file: https://www.figma.com/design/HcJr0hYxGXLJE7eforYCYK

"Concept" means designed and waiting for review. "Next" means not designed yet.

## Where the docs and the code disagree

The code is treated as correct.

| Topic | Handoff docs | Source code |
|---|---|---|
| Routing | Hash-based, no React Router | `BrowserRouter` with path routes (`App.tsx:695`) |
| Route count | 38 | 36 routes, plus the login screen and the simulator inside Inbox |
| Section 5 name | Intelligence | Analytics |
| QA, Workforce | Patient Engagement | Analytics |
| SLA Policies | Patient Engagement | Administration |
| Integrations | Intelligence | Administration |
| Marketing permissions | `dashboard.view` | `settings.manage` |
| Comparison endpoint | `/analytics/comparison` | `/analytics/compare` |
| Dashboard response | Resolution rate, cost in XAF | Neither is returned. Cost is in USD; the exchange rate is in the cost settings |
| Dashboard periods | 7, 14, 30 days | 1, 7, 30, 90, 365 days |

One item to check before implementation: `Extras.tsx:342` sets `window.location.hash = ""` when a notification is opened. It looks like a leftover from hash routing.

## Matrix

| Route | Permission | Layout | Main change | Status |
|---|---|---|---|---|
| Login | Public | Split form | Keep the two-step code entry; clearer lockout message | Next |
| `/` Overview | dashboard.view | Analysis | Waiting list first, one key-figure strip, fewer donuts | Concept |
| `/inbox` | conversations.view | Three panels | Who holds the conversation is always visible; note mode as a tab; booking in the side panel | Concept |
| Inbox simulator | conversations.reply, not production | Drawer | Move out of the queue column | Next |
| `/calls` | conversations.view | List and detail | Live call panel with transcript. Calls are simulated | Next |
| `/tickets` | tickets.view | List and detail | Due time in the list; resolution required before closing | Next |
| `/notifications` | conversations.view | List | Group by day, unread first | Next |
| `/contacts` | contacts.view | List and detail | One timeline shared with the inbox side panel | Next |
| `/appointments` | appointments.view | Calendar and list | Slots by day and department, booking beside them | Next |
| `/feedback` | dashboard.view or tickets.view | Analysis | Rating distribution, then comments | Next |
| `/referrals` | appointments.view | Pipeline and list | Stages from received to completed | Next |
| `/outreach` | appointments.view | Table and form | Date and capacity first | Next |
| `/campaigns` | settings.manage | Table and form | Approval steps shown. Sending is not implemented; say so on the page | Next |
| `/newsletters/email` | settings.manage | Editor and preview | Content beside preview. Delivery needs SMTP | Next |
| `/newsletters/whatsapp` | settings.manage | Table and preview | Message preview of the template. Delivery needs WhatsApp access | Next |
| `/webchat` | settings.manage | Settings and preview | Live widget preview beside the embed code | Next |
| `/ai/agents` | ai.view | List and editor | Tool permissions grouped by risk; version history beside the editor | Next |
| `/knowledge` | knowledge.view | List and detail | Review steps shown; author cannot approve their own document | Next |
| `/automation` | settings.manage | Settings and history | Each automation with its last run | Next |
| `/workflows` | settings.manage | List and editor | Readable step list | Next |
| `/ai/playground` | ai.playground | Chat and trace | Trace beside each answer | Next |
| `/ai/providers` | ai.view | Table and form | Default and health in the first columns | Next |
| `/ai/governance` | governance.manage or ai.view | Control page | AI switch with required reason and change history | Next |
| `/reports` | dashboard.view | Report builder | Preview before CSV, XLSX or PDF download | Next |
| `/costs` | costs.view | Analysis | Spend against budget, in FCFA | Next |
| `/sentiment` | dashboard.view | Analysis | Trend first, then conversations to review. Uses a simple rule-based method | Next |
| `/workforce` | users.manage | Table | Availability and current load | Next |
| `/qa` | dashboard.view | Table and scorecard | Conversation beside the nine scores | Next |
| `/bi-assistant` | dashboard.view | Question and answer | Set questions answered from existing reports; no AI model | Next |
| `/services` | services.view | Table and detail | Price approval steps; fr-CM currency | Next |
| `/sla` | settings.manage | Table and form | Targets grouped by priority | Next |
| `/users` | users.manage | Table and form | Role summary beside the role picker | Next |
| `/integrations` | settings.manage | Status list | What is connected and what is missing | Next |
| `/audit` | audit.view | Dense table | Filters stay visible; readable event text | Next |
| `/health` | health.view | Status list | Problems first | Next |
| `/backups` | settings.manage | Table | Last good backup first | Next |
| `/settings` | settings.manage | Grouped form | Section links, with a save button in each section | Next |
| `/account` | Any signed-in user | Form | Two-step sign-in setup in clear steps | Next |

## Rules that affect the two concepts

- **Dashboard waiting list.** It reads conversations, so it needs `conversations.view`. Finance Manager, Department Manager and Read-only Executive do not have it. For them the panel is hidden and the volume chart takes the full width.
- **Figures.** The dashboard uses only values the API returns, or simple results from them (for example, "With staff" is the total minus AI alone and waiting). First reply time has no previous-period value, so it shows no change.
- **Trend bars.** Only conversations have daily data, so only that figure has a small trend chart.
- **Proposed charts.** Busiest hours, and AI against staff by day, need new analytics data. They sit in a separate, labelled frame.
- **Not designed as working features.** Attachments, typing indicators, AI summaries and suggested replies. No support for them was seen in the screens and docs reviewed; confirm in the API before any are added.

## Approval

The direction was approved on 21 December 2026, including the eye-chart waiting list. The two proposed charts stay in the design, labelled as proposed.

## Findings from the page code

Found while preparing the remaining pages. Nothing has been changed.

| Page | Finding | Effect on the design |
|---|---|---|
| BI Assistant | Reads `total_conversations`, `ai_conversations`, `total_cost_usd` and similar. The API returns `totals.conversations`, `totals.ai_handled_conversations` and `total_usd` | Volume, AI and cost answers show "N/A", "?" or "$0.00". Fix the field names in the frontend during implementation |
| BI Assistant | Matches keywords in the browser. No AI model is used | Describe it as set questions, not as AI |
| QA | Asks for a typed conversation ID and agent user ID | Replace with pickers if the existing endpoints allow it |
| Referrals | Asks for a typed contact ID | Same |
| Settings | Every field saves separately to its own endpoint | Keep one save button per section, not one bar for the page as first planned |
| Automation | One form saves all settings; history shows the latest 100 | Keep both |
| Playground, Calls | Both also show the demo SMS outbox | Keep it, as a secondary panel |
