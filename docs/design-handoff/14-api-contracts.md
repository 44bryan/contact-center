# 14 — API Contracts Required by Frontend

This document lists every API call made by the frontend, organized by page component. The redesigned frontend MUST call these same endpoints with the same request/response shapes.

---

## Authentication

### Login
```
POST /api/v1/auth/login
Request:  { email: string, password: string, mfa_code?: string }
Response: { token: string, user: { id, full_name, email, role: { name, permissions[] }, department_id, mfa_enabled }, mfa_required?: boolean }
```

### MFA Setup
```
POST /api/v1/auth/mfa/setup
Response: { secret: string, qr_uri: string }

POST /api/v1/auth/mfa/enable
Request:  { code: string }

POST /api/v1/auth/mfa/disable
Request:  { code: string }
```

---

## Dashboard (Analytics.tsx)

### Dashboard KPIs
```
GET /api/v1/analytics/dashboard?days=7&channel=whatsapp
Response: {
  total_conversations: number,
  open_threads: number,
  avg_response_seconds: number,
  resolution_rate: number,
  ai_cost_xaf: number,
  human_resolved: number,
  daily_conversations: [{ date: string, count: number }],
  by_channel: [{ channel: string, count: number }],
  by_status: [{ status: string, count: number }],
  by_intent: [{ intent: string, count: number }],
  by_language: [{ language: string, count: number }],
  escalation_reasons: [{ reason: string, count: number }]
}
```

### Period Comparison (for Delta badges)
```
GET /api/v1/analytics/comparison?days=7&channel=whatsapp
Response: {
  total_conversations: number,
  open_threads: number,
  avg_response_seconds: number,
  resolution_rate: number,
  ai_cost_xaf: number,
  human_resolved: number
}
```

### Cost Summary
```
GET /api/v1/costs/summary?days=30
Response: {
  total_usd: number,
  total_xaf: number,
  budget_xaf: number,
  utilization_pct: number,
  per_conversation_xaf: number,
  by_provider: [{ provider: string, model: string, cost_usd: number, requests: number }],
  daily: [{ date: string, cost_xaf: number }],
  assumptions: { exchange_rate: number, ... }
}
```

### Sentiment Dashboard
```
GET /api/v1/sentiment/dashboard?days=30
Response: {
  total_analyzed: number,
  positive_pct: number,
  negative_pct: number,
  neutral_pct: number,
  daily_trend: [{ date: string, positive: number, negative: number, neutral: number }],
  distribution: { positive: number, negative: number, neutral: number, mixed: number },
  recent: [{ conversation_id: string, score: number, label: string, snippet: string, created_at: string }]
}
```

---

## Inbox (Inbox.tsx)

### Conversations
```
GET /api/v1/conversations?status=open&channel=whatsapp&q=search&mine=true&limit=50&offset=0
Response: {
  total: number,
  items: [{
    id, channel, status, control, priority, assigned_user_id, agent_key,
    last_intent, language, unread, is_test, is_synthetic, tags: string[],
    created_at, updated_at,
    contact: { id, phone, display_name, preferred_language, consent_status, patient_ref, tags, is_synthetic, identity_verified },
    last_message: string
  }]
}
```

### Single Conversation (Thread)
```
GET /api/v1/conversations/{id}
Response: {
  ...conversation fields,
  messages: [{ id, direction, sender_type, sender_user_id, body, delivery_status, meta, created_at }],
  has_older: boolean,
  escalations: [{ id, reason, priority, status, created_at }]
}
```

### Send Message
```
POST /api/v1/conversations/{id}/messages
Request:  { body: string, note: boolean }
Response: { id, direction, sender_type, sender_user_id, body, delivery_status, meta, created_at }
```

### Actions
```
POST /api/v1/conversations/{id}/takeover   → conversation object
POST /api/v1/conversations/{id}/release    → conversation object
POST /api/v1/conversations/{id}/resolve    → conversation object
POST /api/v1/conversations/{id}/read       → { ok: true }
```

### Tags
```
GET    /api/v1/conversations/{id}/tags     → { items: [{ id, tag, created_at }] }
POST   /api/v1/conversations/{id}/tags     → { id, tag, created_at }
  Request: { tag: string }
DELETE /api/v1/conversations/{id}/tags/{tag_id} → { ok: true }
```

### Contacts
```
GET /api/v1/contacts?q=search&limit=50&offset=0
Response: { items: [{ id, phone, display_name, preferred_language, consent_status, patient_ref, tags, is_synthetic, identity_verified, created_at }] }

GET /api/v1/contacts/{id}
Response: {
  ...contact fields,
  stats: { conversations: number, appointments: number, tickets: number },
  timeline: [{ type: "conversation"|"appointment"|"ticket", id, ...fields, at: string }]
}
```

### Saved Replies
```
GET /api/v1/saved-replies?scope=&q=&limit=&offset=
Response: { total: number, items: [{ id, title, body_en, body_fr, category, scope, owner_id, department_id, usage_count, created_at, updated_at }] }

POST /api/v1/saved-replies/{id}/use → { ok: true, usage_count: number }
```

### Simulator
```
POST /api/v1/simulator/inbound
Request:  { phone: string, name: string, text: string, channel: "whatsapp"|"webchat"|"sms" }
Response: { conversation_id, reply, intent, language, handled_by, ... }
```

---

## Operations (Operations.tsx)

### Services
```
GET /api/v1/services
Response: { items: [{ id, name_en, name_fr, kind, is_available, department, department_name, prices: [{ id, category, amount_xaf, price_type, status, effective_from, is_illustrative }] }], price_categories: string[], currency: "XAF" }

POST /api/v1/services
Request:  { department_id, name_en, name_fr, kind }

POST /api/v1/services/{id}/prices
Request:  { category, price_type, amount_xaf, effective_from }

POST /api/v1/prices/{id}/approve → price object
POST /api/v1/prices/{id}/retire  → price object
```

### Appointments
```
GET /api/v1/appointments?status=&date_from=&limit=&offset=
Response: { items: [{ id, ref, contact_id, contact_phone, slot details, status, is_synthetic, created_at }] }

GET /api/v1/appointments/slots?department=&date_from=&days=7
Response: { items: [{ id, department_id, department, specialist, start_at, capacity, booked, category }] }

POST /api/v1/appointments/slots
Request:  { department_id, specialist, day, times: ["09:00","10:00"], capacity, category }

POST /api/v1/appointments
Request:  { slot_id, patient_name, phone, idempotency_key }

POST /api/v1/appointments/{ref}/reschedule
Request:  { new_slot_id }

POST /api/v1/appointments/{ref}/cancel
```

### Tickets
```
GET /api/v1/tickets?status=&limit=&offset=
Response: { items: [{ id, ref, kind, status, priority, description, resolution, history, conversation_id, assigned_user_id, department_id, is_synthetic, due_at, overdue, created_at }] }

POST /api/v1/tickets
Request:  { kind, description, priority, department_id?, conversation_id? }

PATCH /api/v1/tickets/{id}
Request:  { status?, priority?, resolution?, assign_to_me?, comment? }
Response: { ...ticket, patient_notification: string|null }
```

### Feedback
```
GET /api/v1/feedback?limit=&offset=
Response: { responses: number, average: number|null, distribution: { "1"-"5": number }, items: [{ id, rating, conversation_id, is_synthetic, created_at }] }
```

### Outreach
```
GET /api/v1/outreach/events?status=&limit=&offset=
Response: { items: [{ id, title, event_type, description, location, event_date, max_participants, status, participant_count, created_by, created_at }] }

POST /api/v1/outreach/events
Request:  { title, event_type, description, location, event_date, max_participants }
```

### Departments
```
GET /api/v1/departments
Response: { items: [{ id, code, name_en, name_fr, is_active }] }
```

---

## AI (AI.tsx)

### Agents
```
GET /api/v1/ai/agents
Response: { items: [{ id, key, name, description, system_instructions, tools, channels, languages, model, temperature, max_tokens, is_active, prompt_version }], available_tools: string[] }

PATCH /api/v1/ai/agents/{id}
Request:  { name?, description?, system_instructions?, tools?, model?, temperature?, max_tokens?, is_active? }

GET /api/v1/ai/agents/{id}/versions
Response: { items: [{ version, instructions, created_at }] }
```

### Providers
```
GET /api/v1/ai/providers
Response: { items: [{ id, name, kind, model, base_url, region, extra, secret_env, is_default, secret_present, usd_per_million_input, usd_per_million_output, last_health }], kinds: [{ kind, capabilities }] }

POST /api/v1/ai/providers
Request:  { name, kind, model, base_url, region, extra, secret_env, usd_per_million_input, usd_per_million_output }

PATCH /api/v1/ai/providers/{id}  (same body as POST)
POST  /api/v1/ai/providers/{id}/test    → { ok, error?, checked_at }
POST  /api/v1/ai/providers/{id}/default → provider object
```

### Playground
```
POST /api/v1/ai/playground
Request:  { text: string, session: string }
Response: { conversation_id, reply, intent, language, handled_by, trace?, ... }
```

### Governance
```
GET /api/v1/ai/governance
Response: { ai_enabled: boolean, reason: string, confidence_threshold, default_provider: { name, kind }, app_mode }

POST /api/v1/ai/governance/kill-switch
Request:  { enabled: boolean, reason: string }
Response: { ai_enabled: boolean }
```

---

## Extras (Extras.tsx)

### Notifications
```
GET  /api/v1/notifications?unread_only=true&limit=50&offset=0
Response: { total, unread, items: [{ id, kind, title, body, link, entity_type, entity_id, is_read, created_at }] }

POST /api/v1/notifications/{id}/read    → { ok: true }
POST /api/v1/notifications/read-all     → { ok: true }
```

### Automation
```
GET /api/v1/automation
Response: { settings: { reminders_enabled, reminder_offsets_hours, survey_enabled, ticket_notifications_enabled, whatsapp_reminder_template }, scheduler_in_process, whatsapp_live, runs: [...] }

PUT /api/v1/automation/settings
Request:  { reminders_enabled, reminder_offsets_hours, survey_enabled, ticket_notifications_enabled, whatsapp_reminder_template }

POST /api/v1/automation/run → { reminders_sent, surveys_sent, ... }
```

### Reports
```
GET /api/v1/reports/operational?period=daily&days=30&channel=&format=json
Response (JSON): { title, period, days, app_mode, columns: [{ key, label }], rows: [...], note }
Response (CSV/XLSX/PDF): Binary download with Content-Disposition header
```

### Calls
```
GET  /api/v1/calls?limit=&offset=
Response: { items: [{ id, phone, direction, status, disposition, turns, is_simulated, conversation_id, started_at, ended_at, duration_seconds }], live_voice: false, note }

POST /api/v1/calls/simulate/start
Request:  { phone: string }

POST /api/v1/calls/{id}/say
Request:  { text: string, dtmf: string }
Response: { call, heard, spoken, transferred, intent, language, note }

POST /api/v1/calls/{id}/hangup → call object
```

### Backups
```
GET  /api/v1/backups
Response: { key_configured, directory, items: [{ id, filename, size_bytes, sha256, status, detail, created_at }] }

POST /api/v1/backups/run          → backup object
POST /api/v1/backups/{id}/verify  → { ok, record }
```

### Saved Replies (full CRUD)
```
POST   /api/v1/saved-replies        → saved reply object
PUT    /api/v1/saved-replies/{id}   → saved reply object
DELETE /api/v1/saved-replies/{id}   → { ok: true }
```

### SLA Policies
```
GET    /api/v1/sla/policies
POST   /api/v1/sla/policies
PUT    /api/v1/sla/policies/{id}
DELETE /api/v1/sla/policies/{id}
GET    /api/v1/sla/status/{conversation_id}
Response: { policy_name, first_response_target_min, resolution_target_min, first_response_elapsed_min, resolution_elapsed_min, first_response_status, resolution_status, first_response_at, is_resolved }
```

### QA Scorecards
```
GET  /api/v1/qa/scorecards?agent_id=&status=&limit=&offset=
Response: { total, items: [{ id, conversation_id, call_id, agent_id, reviewer_id, scores, overall_score, max_score, coaching_notes, status, ai_assisted, created_at, updated_at }] }

POST /api/v1/qa/scorecards
Request:  { conversation_id?, call_id?, agent_id, scores: { professionalism:0-5, accuracy:0-5, ... }, coaching_notes }

GET  /api/v1/qa/summary?days=30
Response: { total_evaluations, avg_score, avg_pct, by_dimension: { dim: avg }, by_agent: [{ agent_id, evaluations, avg_score }] }
```

### Workflows
```
GET    /api/v1/workflows?status=
POST   /api/v1/workflows
GET    /api/v1/workflows/{id}
PUT    /api/v1/workflows/{id}
POST   /api/v1/workflows/{id}/publish
POST   /api/v1/workflows/{id}/pause
POST   /api/v1/workflows/{id}/archive
POST   /api/v1/workflows/{id}/run
GET    /api/v1/workflows/{id}/runs?limit=&offset=
```

---

## Engagement (Engagement.tsx)

### Referrals
```
GET  /api/v1/referrals/stats
Response: { total, by_status: { received, contacted, booked, completed, lost }, by_type, conversion_rate }

GET  /api/v1/referrals?status=&limit=&offset=
POST /api/v1/referrals
PUT  /api/v1/referrals/{id}
PUT  /api/v1/referrals/{id}/status  Request: { status }

GET  /api/v1/referrals/{id}
```

### Integrations
```
GET /api/v1/health/status
Response: { components: [{ name, status, details }] }
```

---

## Admin (Admin.tsx)

### Users
```
GET  /api/v1/users
POST /api/v1/users  Request: { full_name, email, password, role_id, department_id? }
PATCH /api/v1/users/{id}  Request: { role_id?, is_active?, department_id? }
```

### Audit Logs
```
GET /api/v1/audit-logs?action=&user_id=&limit=&offset=
Response: { items: [{ id, user_id, user_name, action, entity_type, entity_id, details, created_at }] }
```

### Health
```
GET /api/v1/health
Response: { status: "healthy"|"degraded"|"unhealthy", components: [{ name, status, ... }], kpis: { ... } }
```

### Settings
```
GET /api/v1/settings
Response: { items: [{ key, value, updated_at }] }

PUT /api/v1/settings
Request:  { key: string, value: any }
```

---

## Campaigns (campaigns.py backend)

### Campaigns
```
GET  /api/v1/campaigns?status=&limit=&offset=
POST /api/v1/campaigns
GET  /api/v1/campaigns/{id}
PUT  /api/v1/campaigns/{id}
POST /api/v1/campaigns/{id}/submit
POST /api/v1/campaigns/{id}/approve
POST /api/v1/campaigns/{id}/schedule
POST /api/v1/campaigns/{id}/cancel
```

### Newsletters
```
GET  /api/v1/newsletters?status=&limit=&offset=
POST /api/v1/newsletters
GET  /api/v1/newsletters/{id}
PUT  /api/v1/newsletters/{id}
```

### WhatsApp Templates & Broadcasts
```
GET  /api/v1/whatsapp/templates
GET  /api/v1/whatsapp/broadcasts?status=&limit=
POST /api/v1/whatsapp/broadcasts
GET  /api/v1/whatsapp/broadcasts/{id}
```

---

## Common Patterns

### Authentication
All requests (except public webhooks/webchat) include:
```
Authorization: Bearer <jwt_token>
```

### Pagination
```
?limit=50&offset=0
```
Default limit: 50, max: 200

### Error Response
```json
{ "detail": "Error message string" }
```
HTTP status codes: 400, 401, 403, 404, 409, 422, 429, 503

### API Base
All paths prefixed with `/api/v1/`. The frontend `api()` function in `lib/api.ts` prepends this automatically.
