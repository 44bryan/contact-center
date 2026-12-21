# Implementation and testing tracker

21 December 2026. Branch `redesign/frontend`. All 36 pages and the sign-in page now use the approved design in the real application.

**Checked on every page:** five sizes (1920, 1440, 1024, 768 and 375 wide), light and dark, English and French, no console errors, no overflow, no accessibility rule broken (axe, WCAG 2.2 A and AA), 200% zoom. Engines: Chrome, and the Firefox and WebKit engines that Playwright supplies.

**Not tested:** Safari on a Mac or iPhone, real phones and tablets, screen readers, real WhatsApp, email, telephone or AI services, and many people at once.

(1) Works only with the backend repair in [BACKEND_CHANGES_FOR_APPROVAL.md](BACKEND_CHANGES_FOR_APPROVAL.md). On the present backend, creating fails with error 500, as it did before.

| # | Route | Page | File | Built | Actions tested | Pictures |
|---|---|---|---|---|---|---|
| 1 | `/` | Overview | `Analytics.tsx` | Yes | Export, period and channel filters, table view; figures compared with the server | [before](screens/before/overview.webp), [after](screens/after/overview.webp) |
| 2 | `/inbox` | Inbox | `Inbox.tsx` | Yes | Simulated message, live update between two people, take over, reply, note, tag, kept draft, return, resolve | [before](screens/before/inbox.webp), [after](screens/after/inbox.webp) |
| 3 | `/calls` | Calls | `Extras.tsx` | Yes | Start, speak, hang up, history | [before](screens/before/calls.webp), [after](screens/after/calls.webp) |
| 4 | `/tickets` | Tickets | `Operations.tsx` | Yes | Create, assign, resolve; server error message | [before](screens/before/tickets.webp), [after](screens/after/tickets.webp) |
| 5 | `/notifications` | Notifications | `Extras.tsx` | Yes | Open goes to the conversation; outside addresses refused | [before](screens/before/notifications.webp), [after](screens/after/notifications.webp) |
| 6 | `/contacts` | Contacts | `Inbox.tsx` | Yes | Search, open record | [before](screens/before/contacts.webp), [after](screens/after/contacts.webp) |
| 7 | `/appointments` | Appointments | `Operations.tsx` | Yes | Book, reschedule, cancel, add times | [before](screens/before/appointments.webp), [after](screens/after/appointments.webp) |
| 8 | `/feedback` | Feedback | `Operations.tsx` | Yes | Read only | [before](screens/before/feedback.webp), [after](screens/after/feedback.webp) |
| 9 | `/referrals` | Referrals | `Engagement.tsx` | Yes | Patient picker, required fields, create, move stage (1) | [before](screens/before/referrals.webp), [after](screens/after/referrals.webp) |
| 10 | `/outreach` | Outreach | `Operations.tsx` | Yes | Create event, register with patient picker (1); no buttons for read-only roles | [before](screens/before/outreach.webp), [after](screens/after/outreach.webp) |
| 11 | `/campaigns` | Campaigns | `Extras.tsx` | Yes | Create, submit, approve, schedule (1) | [before](screens/before/campaigns.webp), [after](screens/after/campaigns.webp) |
| 12 | `/newsletters/email` | Newsletters | `Extras.tsx` | Yes | Create, write, preview, submit (1) | [before](screens/before/newsletters-email.webp), [after](screens/after/newsletters-email.webp) |
| 13 | `/newsletters/whatsapp` | WhatsApp | `Extras.tsx` | Yes | Copy templates: clear message that WhatsApp is not set up. New broadcast not tested, because there is no template | [before](screens/before/newsletters-whatsapp.webp), [after](screens/after/newsletters-whatsapp.webp) |
| 14 | `/webchat` | Web Chat | `Extras.tsx` | Yes | Copy code | [before](screens/before/webchat.webp), [after](screens/after/webchat.webp) |
| 15 | `/ai/agents` | AI Agents | `AI.tsx` | Yes | Edit, new version | [before](screens/before/ai-agents.webp), [after](screens/after/ai-agents.webp) |
| 16 | `/knowledge` | Knowledge Base | `Knowledge.tsx` | Yes | Draft, submit, approve, test the answers | [before](screens/before/knowledge.webp), [after](screens/after/knowledge.webp) |
| 17 | `/automation` | Automation | `Extras.tsx` | Yes | Send reminders, save | [before](screens/before/automation.webp), [after](screens/after/automation.webp) |
| 18 | `/workflows` | Workflows | `Engagement.tsx` | Yes | Create, publish, simulated run, history | [before](screens/before/workflows.webp), [after](screens/after/workflows.webp) |
| 19 | `/ai/playground` | Playground | `AI.tsx` | Yes | Answer; emergency | [before](screens/before/ai-playground.webp), [after](screens/after/ai-playground.webp) |
| 20 | `/ai/providers` | Providers | `AI.tsx` | Yes | Test provider | [before](screens/before/ai-providers.webp), [after](screens/after/ai-providers.webp) |
| 21 | `/ai/governance` | Governance | `AI.tsx` | Yes | Turn AI off with a reason, banner, turn on | [before](screens/before/ai-governance.webp), [after](screens/after/ai-governance.webp) |
| 22 | `/reports` | Reports | `Extras.tsx` | Yes | CSV, XLSX and PDF files are valid | [before](screens/before/reports.webp), [after](screens/after/reports.webp) |
| 23 | `/costs` | Costs | `Analytics.tsx` | Yes | Budget, simulator | [before](screens/before/costs.webp), [after](screens/after/costs.webp) |
| 24 | `/sentiment` | Sentiment | `Analytics.tsx` | Yes | Analyse, open conversation; no button for read-only roles | [before](screens/before/sentiment.webp), [after](screens/after/sentiment.webp) |
| 25 | `/workforce` | Workforce | `Engagement.tsx` | Yes | Read only | [before](screens/before/workforce.webp), [after](screens/after/workforce.webp) |
| 26 | `/qa` | QA | `Quality.tsx` | Yes | Draft, submit, review, approve, own evaluations, export | [before](screens/before/qa.webp), [after](screens/after/qa.webp) |
| 27 | `/bi-assistant` | BI Assistant | `Analytics.tsx` | Yes | All 8 questions compared with the server; typed HTML shown as text | [before](screens/before/bi-assistant.webp), [after](screens/after/bi-assistant.webp) |
| 28 | `/services` | Services & Pricing | `Operations.tsx` | Yes | Add service, add draft price | [before](screens/before/services.webp), [after](screens/after/services.webp) |
| 29 | `/sla` | SLA Policies | `Targets.tsx` | Yes | Create with working hours, delete, results, export | [before](screens/before/sla.webp), [after](screens/after/sla.webp) |
| 30 | `/users` | Users & Roles | `Admin.tsx` | Yes | Create, deactivate | [before](screens/before/users.webp), [after](screens/after/users.webp) |
| 31 | `/integrations` | Integrations | `Engagement.tsx` | Yes | Read only | [before](screens/before/integrations.webp), [after](screens/after/integrations.webp) |
| 32 | `/audit` | Audit Logs | `Admin.tsx` | Yes | Filter by action | [before](screens/before/audit.webp), [after](screens/after/audit.webp) |
| 33 | `/health` | System Health | `Admin.tsx` | Yes | Check again | [before](screens/before/health.webp), [after](screens/after/health.webp) |
| 34 | `/backups` | Backups | `Extras.tsx` | Yes | Create, verify | [before](screens/before/backups.webp), [after](screens/after/backups.webp) |
| 35 | `/settings` | Settings | `Admin.tsx` | Yes | Save, reload, wrong value refused | [before](screens/before/settings.webp), [after](screens/after/settings.webp) |
| 36 | `/account` | My Account | `Extras.tsx` | Yes | Two-step sign-in on and off, sign out | [before](screens/before/account.webp), [after](screens/after/account.webp) |
| 37 | Sign in | Sign in | `App.tsx` | Yes | Required fields, wrong password, wrong and right code, invalid session | |

## Defects

"Seen before" means that I reproduced it in the old interface.

| # | Defect | Seen before | Now |
|---|---|---|---|
| 1 | BI Assistant showed "N/A" and "?" because it read fields that do not exist, and it put typed text into the page as HTML | Yes | Fixed. Answers match the server |
| 2 | Opening a notification did nothing | Yes | Fixed. It opens the conversation and marks it as read |
| 3 | The unread count failed on every page (error 422, `limit=0`) | Yes | Fixed |
| 4 | Read-only Executive saw "Run analysis" in Sentiment, and the server refused it | Yes | Fixed |
| 5 | Auditor saw "New event" in Outreach | Yes | Fixed |
| 6 | Quality scores and Referrals asked for typed record IDs | Yes | Fixed with search by name or phone |
| 7 | Outreach registration asked for a typed patient ID | From the code | Fixed in the same way |
| 8 | Period comparison failed for 365 days | From the code | Fixed. No comparison is shown for that period |
| 9 | Referral status offered steps that the server refuses | From the code | Fixed. Only the next valid step is offered |
| 10 | A refused WhatsApp template copy was shown as a success | From the code | Fixed. The reason is shown |
| 11 | French was incomplete | Yes | Fixed for the interface. Text stored in the database is not translated |
| 12 | IT Administrator could open SLA Policies, but the server refused the data | Yes | Fixed. The server gives the data to IT |
| 13 | Demonstration password shown on the sign-in page in production | Yes | Shown only in development |
| 14 | Creating referrals, campaigns, newsletters, broadcasts and events fails | Yes | Fixed in the backend |

## Run the tests again

See `frontend/e2e/README.md`.
