# Frontend route inventory (discovered from `frontend/src/App.tsx`)

| Section | Route | Page | Permission needed |
|---|---|---|---|
| Workspace | `/` | Overview | dashboard.view |
| Workspace | `/command` | Command Centre | conversations.view |
| Workspace | `/inbox` | Inbox | conversations.view |
| Workspace | `/email` | Email | conversations.reply |
| Workspace | `/calls` | Calls | conversations.view |
| Workspace | `/tickets` | Tickets | tickets.view |
| Workspace | `/tasks` | Follow-ups | tasks.view |
| Workspace | `/notifications` | Notifications | any signed-in user |
| Patient Engagement | `/contacts` | Contacts | contacts.view |
| Patient Engagement | `/appointments` | Appointments | appointments.view |
| Patient Engagement | `/feedback` | Feedback | dashboard.view, tickets.view |
| Patient Engagement | `/referrals` | Referrals | appointments.view |
| Patient Engagement | `/outreach` | Outreach | appointments.view |
| Marketing | `/campaigns` | Campaigns | settings.manage |
| Marketing | `/newsletters/email` | Newsletters | settings.manage |
| Marketing | `/newsletters/whatsapp` | WhatsApp | settings.manage |
| Marketing | `/whatsapp-templates` | WhatsApp Templates | whatsapp_templates.view, whatsapp_templates.manage, settings.manage |
| Marketing | `/webchat` | Web Chat | settings.manage |
| AI & Automation | `/ai/agents` | AI Agents | ai.view |
| AI & Automation | `/knowledge` | Knowledge Base | knowledge.view |
| AI & Automation | `/automation` | Automation | settings.manage |
| AI & Automation | `/workflows` | Workflows | settings.manage |
| AI & Automation | `/ai/playground` | Playground | ai.playground |
| AI & Automation | `/ai/providers` | Providers | ai.view |
| AI & Automation | `/ai/governance` | Governance | governance.manage, ai.view |
| Analytics | `/reports` | Reports | dashboard.view |
| Analytics | `/costs` | Costs | costs.view |
| Analytics | `/sentiment` | Sentiment | dashboard.view |
| Analytics | `/workforce` | Workforce | workforce.view |
| Analytics | `/my-schedule` | My schedule | conversations.reply |
| Analytics | `/qa` | QA | qa.view, qa.view_own, qa.manage |
| Analytics | `/bi-assistant` | BI Assistant | dashboard.view |
| Administration | `/services` | Services & Pricing | services.view |
| Administration | `/sla` | SLA Policies | settings.manage, sla.supervise, dashboard.view |
| Administration | `/users` | Users & Roles | users.manage |
| Administration | `/integrations` | Integrations | settings.manage |
| Administration | `/data-governance` | Data governance | governance.manage |
| Administration | `/audit` | Audit Logs | audit.view |
| Administration | `/health` | System Health | health.view |
| Administration | `/backups` | Backups | settings.manage |
| Administration | `/settings` | Settings | settings.manage |
| Administration | `/appearance` | Appearance | any signed-in user |
| Administration | `/account` | My Account | any signed-in user |

Also present: sign-in page (with multi-step verification when enabled), the wall display (`Wallboard.tsx`), the public web-chat widget (`public/widget.js`), and per-role scoped access (restricted accounts see only Overview, Inbox, My Account and Appearance).

Total pages in the navigation: 43.