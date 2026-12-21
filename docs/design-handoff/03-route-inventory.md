# 03 — Route Inventory

## Frontend Routes (38 total)

All routes use hash-based navigation (`window.location.hash`). The NAV array in `App.tsx` defines the sidebar structure.

### Section 1: Workspace
| Route Hash | Component | Page File | Permission |
|------------|-----------|-----------|------------|
| `#overview` | Dashboard | Analytics.tsx | dashboard.view |
| `#inbox` | Inbox | Inbox.tsx | conversations.view |
| `#calls` | Calls | Extras.tsx | conversations.view |
| `#tickets` | Tickets | Operations.tsx | tickets.view |
| `#notifications` | Notifications | Extras.tsx | conversations.view |

### Section 2: Patient Engagement
| Route Hash | Component | Page File | Permission |
|------------|-----------|-----------|------------|
| `#contacts` | Contacts | Inbox.tsx | contacts.view |
| `#appointments` | Appointments | Operations.tsx | appointments.view |
| `#feedback` | PatientFeedback | Operations.tsx | dashboard.view |
| `#outreach` | Outreach | Operations.tsx | dashboard.view |
| `#referrals` | Referrals | Engagement.tsx | appointments.view |
| `#qa` | QAScorecard | Engagement.tsx | conversations.view |
| `#workforce` | Workforce | Engagement.tsx | conversations.view |
| `#sla` | SLAPolicies | Engagement.tsx | conversations.reply |

### Section 3: Marketing
| Route Hash | Component | Page File | Permission |
|------------|-----------|-----------|------------|
| `#campaigns` | Campaigns | Extras.tsx | dashboard.view |
| `#newsletters` | EmailNewsletter | Extras.tsx | dashboard.view |
| `#wa-broadcasts` | WhatsAppBroadcasts | Extras.tsx | dashboard.view |
| `#webchat` | WebChat | Extras.tsx | settings.manage |

### Section 4: AI & Automation
| Route Hash | Component | Page File | Permission |
|------------|-----------|-----------|------------|
| `#agents` | Agents | AI.tsx | ai.view |
| `#knowledge` | Knowledge | Knowledge.tsx | knowledge.view |
| `#automation` | Automation | Extras.tsx | settings.manage |
| `#workflows` | WorkflowBuilder | Engagement.tsx | settings.manage |
| `#playground` | Playground | AI.tsx | ai.playground |
| `#providers` | Providers | AI.tsx | ai.view |
| `#governance` | Governance | AI.tsx | ai.view |

### Section 5: Intelligence
| Route Hash | Component | Page File | Permission |
|------------|-----------|-----------|------------|
| `#reports` | Reports | Extras.tsx | dashboard.view |
| `#costs` | CostManagement | Analytics.tsx | costs.view |
| `#sentiment` | Sentiment | Analytics.tsx | dashboard.view |
| `#bi-assistant` | BIAssistant | Analytics.tsx | dashboard.view |
| `#integrations` | Integrations | Engagement.tsx | settings.manage |

### Section 6: Administration
| Route Hash | Component | Page File | Permission |
|------------|-----------|-----------|------------|
| `#services` | Services | Operations.tsx | services.view |
| `#users` | Users | Admin.tsx | users.manage |
| `#audit` | AuditLogs | Admin.tsx | audit.view |
| `#health` | Health | Admin.tsx | health.view |
| `#backups` | Backups | Extras.tsx | settings.manage |
| `#settings` | SettingsPage | Admin.tsx | settings.manage |
| `#account` | Account | Extras.tsx | (any authenticated) |

### Additional Routes (not in sidebar)
| Route Hash | Component | Page File | Notes |
|------------|-----------|-----------|-------|
| `#simulator` | WhatsAppSimulator | Inbox.tsx | Dev/demo tool, accessed from inbox |

## Backend API Routes

### Authentication
| Method | Path | Permission | Description |
|--------|------|------------|-------------|
| POST | `/api/v1/auth/login` | Public | Login with email/password, returns JWT |
| POST | `/api/v1/auth/mfa/setup` | Authenticated | Generate TOTP secret + QR |
| POST | `/api/v1/auth/mfa/enable` | Authenticated | Verify TOTP code and enable MFA |
| POST | `/api/v1/auth/mfa/disable` | Authenticated | Disable MFA with code verification |

### Conversations & Contacts
| Method | Path | Permission | Description |
|--------|------|------------|-------------|
| GET | `/api/v1/conversations` | conversations.view | List with filters (status, channel, search, mine) |
| GET | `/api/v1/conversations/{id}` | conversations.view | Full thread with messages, escalations |
| POST | `/api/v1/conversations/{id}/messages` | conversations.reply | Send reply or internal note |
| POST | `/api/v1/conversations/{id}/takeover` | conversations.reply | Agent takes control from AI |
| POST | `/api/v1/conversations/{id}/release` | conversations.reply | Release back to AI |
| POST | `/api/v1/conversations/{id}/resolve` | conversations.reply | Mark resolved |
| POST | `/api/v1/conversations/{id}/read` | conversations.view | Mark as read |
| GET/POST/DELETE | `/api/v1/conversations/{id}/tags` | conversations.view/reply | Tag management |
| GET | `/api/v1/contacts` | contacts.view | Contact directory with search |
| GET | `/api/v1/contacts/{id}` | contacts.view | Contact detail with unified timeline |
| GET | `/api/v1/escalations` | conversations.view | List escalations by status |

### Analytics & Dashboard
| Method | Path | Permission | Description |
|--------|------|------------|-------------|
| GET | `/api/v1/analytics/dashboard` | dashboard.view | KPIs, daily volume, by_channel, by_status, by_intent |
| GET | `/api/v1/analytics/comparison` | dashboard.view | Period-over-period comparison |
| GET | `/api/v1/costs/summary` | costs.view | Cost summary with budget tracking |
| GET | `/api/v1/sentiment/dashboard` | dashboard.view | Sentiment analysis aggregates |

### AI Management
| Method | Path | Permission | Description |
|--------|------|------------|-------------|
| GET | `/api/v1/ai/agents` | ai.view | List agents with available tools |
| PATCH | `/api/v1/ai/agents/{id}` | ai.manage | Update agent config (versioned instructions) |
| GET | `/api/v1/ai/agents/{id}/versions` | ai.view | Prompt version history |
| GET/POST/PATCH | `/api/v1/ai/providers` | ai.view/manage | Provider CRUD |
| POST | `/api/v1/ai/providers/{id}/test` | ai.manage | Health check |
| POST | `/api/v1/ai/providers/{id}/default` | ai.manage | Set as default provider |
| POST | `/api/v1/ai/playground` | ai.playground | Test message through pipeline |
| GET | `/api/v1/ai/governance` | ai.view | Current governance state |
| POST | `/api/v1/ai/governance/kill-switch` | governance.manage | Enable/disable AI with reason |
| GET | `/api/v1/ai/usage` | ai.view | Usage statistics by provider |

### Knowledge Base
| Method | Path | Permission | Description |
|--------|------|------------|-------------|
| GET | `/api/v1/knowledge/categories` | knowledge.view | Category list + statuses |
| GET | `/api/v1/knowledge/documents` | knowledge.view | List with status/category filter |
| POST | `/api/v1/knowledge/documents` | knowledge.manage | Create document (text) |
| POST | `/api/v1/knowledge/upload` | knowledge.manage | Upload file (PDF, DOCX, etc.) |
| GET | `/api/v1/knowledge/documents/{id}` | knowledge.view | Document detail with content |
| PATCH | `/api/v1/knowledge/documents/{id}` | knowledge.manage | Edit (resets to draft) |
| POST | `/api/v1/knowledge/documents/{id}/status` | knowledge.manage/approve | Status transition |
| POST | `/api/v1/knowledge/search` | knowledge.view | Retrieval test with scored results |

### Operations
| Method | Path | Permission | Description |
|--------|------|------------|-------------|
| GET | `/api/v1/departments` | services.view | Department list |
| GET/POST | `/api/v1/services` | services.view/manage | Service CRUD |
| POST | `/api/v1/services/{id}/prices` | services.manage | Propose price |
| POST | `/api/v1/prices/{id}/approve` | pricing.approve | Approve price |
| POST | `/api/v1/prices/{id}/retire` | pricing.approve | Retire price |
| GET/POST | `/api/v1/appointments/slots` | appointments.view/manage | Slot management |
| GET/POST | `/api/v1/appointments` | appointments.view/manage | Appointment list/booking |
| POST | `/api/v1/appointments/{ref}/reschedule` | appointments.manage | Reschedule |
| POST | `/api/v1/appointments/{ref}/cancel` | appointments.manage | Cancel |
| GET/POST/PATCH | `/api/v1/tickets` | tickets.view/manage | Ticket CRUD with status/resolution |

### Campaigns & Marketing
| Method | Path | Permission | Description |
|--------|------|------------|-------------|
| GET/POST | `/api/v1/campaigns` | dashboard.view/settings.manage | Campaign CRUD |
| POST | `/api/v1/campaigns/{id}/submit` | settings.manage | Submit for approval |
| POST | `/api/v1/campaigns/{id}/approve` | settings.manage | Approve |
| POST | `/api/v1/campaigns/{id}/schedule` | settings.manage | Schedule |
| POST | `/api/v1/campaigns/{id}/cancel` | settings.manage | Cancel |
| GET/POST | `/api/v1/newsletters` | dashboard.view/settings.manage | Newsletter CRUD |
| GET | `/api/v1/whatsapp/templates` | dashboard.view | WhatsApp templates |
| GET/POST | `/api/v1/whatsapp/broadcasts` | dashboard.view/settings.manage | Broadcast CRUD |
| GET/POST | `/api/v1/outreach/events` | dashboard.view/settings.manage | Outreach event CRUD |

### Extras
| Method | Path | Permission | Description |
|--------|------|------------|-------------|
| GET | `/api/v1/notifications` | conversations.view | User notifications |
| GET/PUT | `/api/v1/automation` | settings.manage | Automation settings |
| GET | `/api/v1/reports/operational` | dashboard.view | Reports (JSON/CSV/XLSX/PDF) |
| GET | `/api/v1/feedback` | dashboard.view | Patient feedback stats |
| GET/POST | `/api/v1/backups` | settings.manage | Backup management |
| GET/POST/PUT/DELETE | `/api/v1/saved-replies` | conversations.reply | Saved reply CRUD |
| GET/POST/PUT/DELETE | `/api/v1/sla/policies` | conversations.reply/settings.manage | SLA policy CRUD |
| GET/POST/PUT | `/api/v1/qa/scorecards` | conversations.view | QA scorecard CRUD |
| GET/POST/PUT | `/api/v1/workflows` | settings.manage | Workflow CRUD |
| GET/POST | `/api/v1/referrals` | appointments.view/manage | Referral CRUD with status transitions |
| GET/POST | `/api/v1/calls` | conversations.view/reply | Simulated voice calls |

### Public (No Auth)
| Method | Path | Description |
|--------|------|-------------|
| GET | `/webhooks/whatsapp` | WhatsApp subscription verification |
| POST | `/webhooks/whatsapp` | WhatsApp message webhook |
| POST | `/public/webchat/session` | Start webchat session (consent required) |
| POST | `/public/webchat/message` | Send webchat message |
| POST/GET | `/public/webchat/messages` | Poll for webchat replies |

### WebSocket
| Path | Protocol | Description |
|------|----------|-------------|
| `/ws` | `bearer` subprotocol | Real-time events: conversation.updated, governance.updated, settings.updated |
