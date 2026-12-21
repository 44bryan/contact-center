# 02 — Module Inventory

## Frontend Modules (Page Files)

| # | File | Exported Components | Lines | Description |
|---|------|-------------------|-------|-------------|
| 1 | `pages/Analytics.tsx` | Dashboard, CostManagement, Sentiment, BIAssistant | ~700 | KPI dashboard, cost tracking, sentiment intelligence, BI chat |
| 2 | `pages/Inbox.tsx` | Inbox, Contacts, WhatsAppSimulator | ~597 | Unified inbox with thread view, contact directory, demo simulator |
| 3 | `pages/Operations.tsx` | Appointments, Services, PatientFeedback, Outreach, Tickets | ~497 | Operational modules: booking, pricing, feedback, outreach, tickets |
| 4 | `pages/AI.tsx` | Agents, Playground, Providers, Governance | ~254 | AI agent config, testing playground, provider management, kill switch |
| 5 | `pages/Admin.tsx` | Users, AuditLogs, Health, SettingsPage | ~181 | User/role management, audit trail, system health, settings |
| 6 | `pages/Knowledge.tsx` | Knowledge (Documents, AddDocument, RetrievalTest) | ~141 | Knowledge base document lifecycle, file upload, retrieval testing |
| 7 | `pages/Extras.tsx` | Calls, Automation, WebChat, Reports, Backups, Notifications, Campaigns, EmailNewsletter, WhatsAppBroadcasts, Account | ~632 | Voice calls, automation, webchat config, reporting, backups, marketing, account |
| 8 | `pages/Engagement.tsx` | Referrals, QAScorecard, Workforce, WorkflowBuilder, SLAPolicies, Integrations | ~351 | Referral tracking, QA scoring, workforce view, workflow builder, SLA management |

## Shared Frontend Modules

| File | Purpose |
|------|---------|
| `components/ui.tsx` | 15+ shared components: Button, Input, Select, Textarea, Field, Card, Badge, Stat, Notice, ErrorText, QueryState, Table (sort/filter/pagination), Tabs, ConfirmButton |
| `lib/api.ts` | API client with Bearer auth, download helper, date/currency formatters |
| `lib/app.tsx` | AppProvider context: auth state, language (EN/FR), dark mode, WebSocket, permissions |
| `App.tsx` | Application shell: sidebar, topbar, breadcrumb, search, notifications, routing (38 routes) |

## Backend Route Modules

| # | File | Prefix | Endpoints | Description |
|---|------|--------|-----------|-------------|
| 1 | `routes/conversations.py` | `/conversations`, `/contacts`, `/escalations`, `/simulator` | 15+ | Conversation CRUD, messaging, tags, contacts, simulator, WhatsApp webhook, WebSocket |
| 2 | `routes/admin.py` | `/analytics`, `/settings`, `/health`, `/costs`, `/sentiment` | 15+ | Dashboard analytics, settings, health checks, cost management, sentiment |
| 3 | `routes/ai.py` | `/ai/agents`, `/ai/providers`, `/ai/playground`, `/ai/governance` | 12 | AI agent CRUD, provider management, playground, governance/kill-switch, usage stats |
| 4 | `routes/knowledge.py` | `/knowledge/documents`, `/knowledge/search`, `/knowledge/upload` | 8 | Document CRUD, file upload, status workflow, retrieval testing, categories |
| 5 | `routes/operations.py` | `/services`, `/appointments`, `/tickets`, `/departments` | 15+ | Services/pricing, appointment slots/booking/reschedule, ticket CRUD |
| 6 | `routes/extras.py` | `/notifications`, `/automation`, `/reports`, `/calls`, `/backups`, `/saved-replies`, `/sla`, `/qa`, `/workflows`, `/public/webchat` | 35+ | Notifications, automation, reports, voice sim, backups, saved replies, SLA, QA scorecards, workflows, public webchat |
| 7 | `routes/campaigns.py` | `/campaigns`, `/newsletters`, `/whatsapp/templates`, `/whatsapp/broadcasts`, `/outreach` | 25+ | Campaign lifecycle, newsletter CRUD, WhatsApp templates/broadcasts, outreach events |
| 8 | `routes/referrals.py` | `/referrals` | 6 | Referral CRUD with status transitions and stats |
| 9 | `routes/auth_users.py` | `/auth`, `/users` | 8 | Login, MFA setup, user CRUD, availability |

## Backend Service Modules

| File | Purpose |
|------|---------|
| `services/conversation.py` | Core message pipeline: inbound handling, AI dispatch, escalation, takeover/release/resolve |
| `services/hospital.py` | Hospital backend: appointment booking, document indexing, retrieval (RAG) |
| `services/automation.py` | Scheduler: appointment reminders, surveys, ticket notifications, backups |
| `services/common.py` | Shared utilities: audit logging, settings get/set, WebSocket hub, ref generation |

## Database Models (30+ tables)
See `backend/app/db/models.py` — 725 lines, 45+ model classes including:
Role, Department, User, Contact, Conversation, Message, WebhookEvent, AIAgent, PromptVersion, AIProviderConfig, Document, DocumentChunk, HospitalService, ServicePrice, AppointmentSlot, Appointment, Ticket, Escalation, AIUsageRecord, AIToolExecution, IdentitySession, DemoOutbox, AuditLog, AppSetting, CallRecord, AutomationRun, SurveyResponse, BackupRecord, Notification, ConversationTag, Campaign, CampaignRecipient, Newsletter, WhatsAppTemplate, WhatsAppBroadcast, OutreachEvent, OutreachParticipant, SavedReply, SLAPolicy, SentimentResult, Referral, QAScorecard, WorkflowDefinition, WorkflowRun
