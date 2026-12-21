# MICEI Contact Centre — Full System Audit
**Audit date:** 18 December 2026
**Auditor:** Principal Software Architect + Senior Full-Stack Engineer
**Scope:** Complete frontend, backend, database, integrations, security and UX review

---

## 1. Repository Structure

```
micei-contact-centre 2/
├── backend/
│   ├── app/
│   │   ├── ai/            — LLM orchestrator, agents, prompts
│   │   ├── api/routes/    — FastAPI routers (admin, ai, auth_users, conversations, extras, knowledge, operations)
│   │   ├── channels/      — WhatsApp Cloud API, voice simulator, SMS adapter
│   │   ├── core/          — config, security, reports, automation rules
│   │   ├── db/            — SQLAlchemy models, session
│   │   ├── rag/           — retrieval, embeddings, chunking
│   │   ├── services/      — conversation, automation, seed, common utilities
│   │   └── worker.py      — background scheduler
│   ├── tests/             — 133 tests (passed Dec 2026)
│   └── alembic/           — migrations (baseline only)
├── frontend/
│   └── src/
│       ├── pages/         — Analytics, AI, Admin, Extras, Inbox, Knowledge, Operations
│       ├── components/ui  — shared component library
│       ├── lib/api.ts     — API client
│       ├── lib/app.tsx    — AppProvider, useApp, FR translations
│       └── App.tsx        — routing, shell, login
├── docs/                  — Architecture, security, voice, credentials, operations
└── deploy/                — docker-compose, deployment config
```

---

## 2. Module Implementation Matrix

| # | Module | Existing Status | Frontend | Backend | Database | Integration | Security | Tests | Identified Gaps | Priority |
|---|--------|-----------------|----------|---------|----------|-------------|----------|-------|-----------------|----------|
| 01 | Executive Dashboard | Partially implemented | In Progress | In Progress | Partial | None | Basic | No | No sparklines, no drill-down, no agent/dept filters, placeholder period comparisons | HIGH |
| 02 | Unified Omnichannel Inbox | Partially implemented | In Progress | In Progress | Partial | WhatsApp only | Good | No | No tags, no saved replies, no attachments, no typing indicators, no collision detection, no SLA countdown | HIGH |
| 03 | WhatsApp Business Platform | Partially implemented | Blocked | In Progress | Partial | Blocked (no Meta credentials) | Good | Partial | No template management UI, no media messages, no interactive buttons, no broadcast UI | HIGH |
| 04 | AI Conversational Intelligence | Partially implemented | In Progress | In Progress | Partial | None live | Good | Partial | Adapters written but not live-tested, no per-operation model selection, no prompt injection protection UI | HIGH |
| 05 | Healthcare AI Agents | Partially implemented | In Progress | In Progress | Partial | None | Good | Partial | Only 6 agents (of 22 specified), no department-specific agents, no per-agent analytics | HIGH |
| 06 | RAG Knowledge Management | Partially implemented | In Progress | In Progress | Partial | Local only | Good | Partial | No OCR, no website ingestion, no reranker, no KB analytics dashboard, local embedder only | HIGH |
| 07 | Patient CRM | Partially implemented | Minimal | In Progress | Partial | None | Basic | No | No import/export, no deduplication, no segmentation, no timeline view, no guardian relationships | MEDIUM |
| 08 | Appointment Management | Partially implemented | In Progress | In Progress | Partial | Mock | Good | No | No calendar view, no waiting list, no no-show tracking, no specialist schedules UI, reschedule button missing | HIGH |
| 09 | Email Communication | Missing | Missing | Partial (SMTP stub) | None | Blocked | None | No | SMTP adapter exists but nothing sends email; no inbox, no threading, no templates | MEDIUM |
| 10 | Email Newsletter Studio | Missing | Missing | Missing | Missing | Missing | Missing | No | Entirely absent; no editor, no templates, no audience management | MEDIUM |
| 11 | WhatsApp Newsletter Studio | Missing | Missing | Missing | Missing | Missing | Missing | No | Entirely absent; no broadcast builder, no template selection | HIGH |
| 12 | Omnichannel Campaign Management | Missing | Missing | Missing | Missing | Missing | Missing | No | No campaign builder, no audience targeting, no scheduling, no reporting | MEDIUM |
| 13 | Visual Workflow Automation | Frontend stub | Stub | In Progress (scheduler+rules) | Partial | None | Basic | Partial | No drag-drop builder, no event triggers, no workflow versioning; only pre-defined automation rules | MEDIUM |
| 14 | Voice Contact Center | Simulator only | In Progress | In Progress | Partial | Blocked (no Asterisk) | Basic | No | Live telephony not connected; Issabel/Asterisk bridge pending | LOW |
| 15 | Ticketing & Complaint Management | Partially implemented | In Progress | In Progress | Partial | None | Basic | No | No attachments, no root-cause analysis, no SLA dashboard, no department routing | HIGH |
| 16 | Patient Feedback & Experience | Partially implemented | Missing page | In Progress | Partial | None | Basic | No | Survey captured on resolve but no dedicated page, no CSAT/NPS/CES dashboard | MEDIUM |
| 17 | Sentiment Intelligence | Missing | Missing | Missing | Missing | Missing | Missing | No | No sentiment analysis, no intelligence dashboard, no trend charts | MEDIUM |
| 18 | BI Platform | Partially implemented | In Progress | In Progress | Partial | None | Basic | No | Charts added (Recharts), but missing: sparklines, drill-down, heatmaps, funnel charts, comparative periods | HIGH |
| 19 | AI BI Assistant | Missing | Missing | Missing | Missing | Missing | Missing | No | No natural language query interface | LOW |
| 20 | Workforce Management | Missing | Missing | Missing | Missing | Missing | Missing | No | No agent schedules, no shift management, no capacity views | LOW |
| 21 | Quality Assurance | Missing | Missing | Missing | Missing | Missing | Missing | No | No conversation review, no scorecards, no calibration | LOW |
| 22 | Outreach & Community | Missing | Missing | Missing | Missing | Missing | Missing | No | No outreach events, no participant management, no screening records | MEDIUM |
| 23 | Referral & Partner Management | Missing | Missing | Missing | Missing | Missing | Missing | No | No referral records, no partner contacts | LOW |
| 24 | Website AI Chat Widget | Partially implemented | In Progress | In Progress | Partial | None | Good | Partial | Widget exists, rate-limited; no domain restrictions, no widget analytics | HIGH |
| 25 | Notification Center | Missing | Missing | Missing | Missing | Missing | Missing | No | No real-time notifications, no notification history, no preference management | HIGH |
| 26 | Integration Marketplace | Partially implemented | In Progress | In Progress | Partial | None | Basic | No | No integration health dashboard, no webhook logs viewer, no test-connection UI | MEDIUM |
| 27 | System Administration | Partially implemented | In Progress | In Progress | Partial | None | Good | Partial | No custom role editor, no LDAP/SSO, no department scoping | MEDIUM |
| 28 | Backup & Recovery | Partially implemented | In Progress | In Progress | Partial | None | Good | Partial | No scheduling, no off-site copy, no restore rehearsal, no retention policy UI | LOW |

---

## 3. Critical Defects Found

### 3.1 Frontend Issues
| Issue | File | Severity | Status |
|-------|------|----------|--------|
| Left panel overflow-y-auto preventing conv-list flex-1 scroll | Inbox.tsx | HIGH | FIXED (this session) |
| Recharts gradients not CSS-variable-aware | Analytics.tsx | MEDIUM | FIXED (this session) |
| Contact sidebar hidden on non-XL screens with no toggle | Inbox.tsx | MEDIUM | Partially fixed |
| No loading/skeleton states on most pages | Multiple | MEDIUM | Open |
| Missing empty states on most list pages | Multiple | LOW | Open |
| Navigation does not match master directive groupings | App.tsx | HIGH | Open |

### 3.2 Backend Issues
| Issue | File | Severity | Status |
|-------|------|----------|--------|
| Alembic has only baseline migration (no incremental migrations) | alembic/ | HIGH | Open |
| MFA secrets stored unencrypted in DB | db/models.py | HIGH | Open |
| In-process scheduler (single replica only) | services/automation.py | MEDIUM | Open |
| No Redis cache layer | Throughout | MEDIUM | Open |
| SMTP adapter exists but nothing sends email | channels/ | MEDIUM | Open |
| No real WhatsApp credential validation at startup | channels/whatsapp.py | LOW | Open |

### 3.3 Security Issues
| Issue | Severity | Status |
|-------|----------|--------|
| MFA TOTP secrets unencrypted in database | HIGH | Open |
| No rate limiting on most staff API endpoints | MEDIUM | Open |
| No CSRF protection (CORS relies on SameSite) | MEDIUM | Open |
| File upload: no MIME type validation beyond extension | MEDIUM | Open |
| No secrets rotation mechanism | MEDIUM | Open |

### 3.4 Missing Backend Endpoints
| Endpoint | Required for | Priority |
|----------|-------------|---------|
| GET /sentiment/* | Sentiment Intelligence dashboard | MEDIUM |
| GET /campaigns/* | Campaign management | MEDIUM |
| GET /newsletters/* | Newsletter studio | MEDIUM |
| GET /outreach/* | Outreach management | LOW |
| GET /referrals/* | Referral management | LOW |
| GET /notifications | Notification center | HIGH |
| PUT /conversations/{id}/tags | Inbox conversation tagging | HIGH |
| POST /conversations/{id}/merge | Conversation merging | MEDIUM |
| GET /conversations/{id}/summary | AI conversation summary | MEDIUM |

---

## 4. Navigation Gaps

**Current navigation sections:** Overview, Contact Centre, Operations, AI & Channels, Analytics, Administration

**Master directive navigation:**
- Workspace (Overview, Inbox, Calls, Tickets, Notifications)
- Patient Engagement (Contacts, Appointments, Patient Feedback, Referrals, Outreach)
- Marketing (Campaigns, Email Newsletters, WhatsApp Newsletters, Audiences, Templates)
- AI & Automation (AI Agents, Knowledge Base, Workflow Builder, Chatbot Builder, AI Playground, AI Monitoring)
- Intelligence (Executive Analytics, Contact Center Analytics, Sentiment Intelligence, Campaign Analytics, Patient Experience, Workforce Analytics, Financial Analytics, Reports)
- Administration (Users & Roles, Departments, Integrations, Communication Channels, Security, Audit Logs, System Health, Backup & Recovery, Settings)

**Gap:** Current nav lacks: Notifications, Patient Feedback, Referrals, Outreach, Campaigns, Email Newsletters, WhatsApp Newsletters, Audiences, Templates, Contact Center Analytics, Sentiment Intelligence, Patient Experience, Workforce Analytics, Financial Analytics, Integrations, Communication Channels, Departments.

---

## 5. Database Model Review

| Table | Status | Issues |
|-------|--------|--------|
| users | Present | MFA secrets unencrypted |
| contacts | Present | No guardian/dependent relationships |
| conversations | Present | No SLA due_at field |
| messages | Present | No attachment references |
| appointments | Present | No waiting list table |
| appointment_slots | Present | No specialist availability table |
| knowledge_documents | Present | No document_permissions table |
| knowledge_chunks | Present | Vector storage is JSON (not pgvector) |
| ai_agents | Present | Complete |
| ai_agent_versions | Present | Complete |
| ai_providers | Present | Complete |
| call_records | Present | No queue/IVR fields |
| tickets | Present | No SLA fields |
| survey_responses | Present | No survey_templates table |
| automation_runs | Present | No workflow_definitions table |
| backup_records | Present | No retention policies |
| departments | Present | No capacity/schedule fields |
| services | Present | No insurance catalog |
| audit_log | Present | Complete |
| cost_entries | Present | No budget_periods table |
| demo_outbox | Present | Demo only |
| settings | Present | Complete |

**Missing tables:** campaigns, newsletters, newsletter_subscribers, outreach_events, referrals, partners, notifications, sentiment_analysis, workflow_definitions, media_attachments, saved_replies, conversation_tags

---

## 6. Performance Findings

| Issue | Impact | Status |
|-------|--------|--------|
| All queries N+1 on message list (contact loaded separately) | MEDIUM | Open |
| No query result caching (Redis not wired) | MEDIUM | Open |
| No conversation list pagination index | LOW | Open |
| Frontend: no virtualization on long lists | LOW | Open |
| Vite production build not tested | MEDIUM | Open |

---

## 7. Accessibility Findings

| Issue | WCAG | Status |
|-------|------|--------|
| Some icon-only buttons lack aria-label | 1.1.1 | Partially fixed |
| Chart tooltips not keyboard-accessible | 1.3.1 | Open |
| No visible focus rings on some interactive elements | 2.4.7 | Open |
| Dialog close button accessible | Compliant | Done |
| Skip to content link present | Compliant | Done |
| Color contrast — most text meets AA | Compliant | Done |

---

## 8. Recommended Implementation Order

### Immediate (this sprint)
1. Navigation restructure with proper master directive groups + stub pages for new modules
2. Add Sentiment Intelligence page (high value, partially backed by conversation data)
3. Add Notification Center (stub frontend wired to real API when available)
4. Add Patient Feedback page with CSAT/NPS display from existing survey data
5. Improve Dashboard KPI cards with period comparison and trends

### Short-term (next sprint)
1. WhatsApp Broadcast/Newsletter builder (backend: broadcast endpoint exists for messaging)
2. Campaign management (simple email/WhatsApp campaigns)
3. Conversation tagging and saved replies
4. SLA countdown in inbox
5. Ticket SLA fields and alerts

### Medium-term
1. Email integration (SMTP/IMAP) + shared mailbox UI
2. Visual workflow builder
3. Outreach event management
4. Referral management
5. MFA secret encryption
6. Redis + background worker separation

### Long-term
1. EHR integration (blocked on API specs)
2. Live WhatsApp (blocked on Meta credentials)
3. Live Asterisk/Issabel (blocked on PBX access)
4. AI BI assistant
5. Workforce management
6. Quality assurance scorecards

---

## 9. Credential Dependencies

| Integration | Required | Status |
|------------|---------|--------|
| WhatsApp Business API | WHATSAPP_TOKEN, WHATSAPP_PHONE_NUMBER_ID, WHATSAPP_VERIFY_TOKEN | Missing — blocked |
| AI Provider (any) | API key for OpenAI/Anthropic/Bedrock/etc. | Missing — blocked |
| SMS Gateway | Gateway URL + token | Missing — blocked |
| SMTP Email | Host, port, credentials | Missing — blocked |
| EHR System | API specification + test environment | Missing — blocked |
| Asterisk/Issabel | SIP credentials, AMI host | Missing — blocked |

---

*Maintained by the engineering team. Update after each sprint.*
