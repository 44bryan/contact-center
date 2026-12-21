# 06 — Screen-by-Screen Specifications

This document specifies the layout, components, data sources, and interactions for every screen. Grouped by navigation section.

---

## 1. Login Page

**Layout:** Centered card on gradient background (canvas to surface)
**Components:**
- MICEI brand mark (SVG, 48px)
- "MICEI AI Contact Centre" heading
- Email input, Password input
- "Sign in" button (primary, full-width)
- Error notice (red) for invalid credentials
- MFA step: 6-digit TOTP code input (shown conditionally)
- Footer: "AI-Powered Healthcare Communication" tagline

**API:** `POST /api/v1/auth/login`

---

## 2. Workspace

### 2.1 Overview (Dashboard)
**Layout:** Page header + stat cards row + charts grid (2x3)
- 6 stat cards: Total Conversations, Open Threads, Avg Response Time, Resolution Rate, Est. AI Cost, Resolved by Human — each with Delta trend badge
- Charts: Daily volume AreaChart, Channel PieChart, Status BarChart, Intent BarChart, Language donut PieChart, Escalation reasons BarChart
- Controls: Days selector (7/14/30), channel filter dropdown
- **API:** `GET /analytics/dashboard`, `GET /analytics/comparison`

### 2.2 Inbox
See [08-unified-inbox.md](08-unified-inbox.md)

### 2.3 Calls
- Start call form (phone input + button)
- Active call panel: caller info, turn counter, duration, speech input, DTMF, hangup
- Call transcript: message bubbles
- Call history table
- **API:** `POST /calls/simulate/start`, `POST /calls/{id}/say`, `POST /calls/{id}/hangup`, `GET /calls`

### 2.4 Tickets
- Filter tabs: All/Open/In Progress/Resolved/Closed
- Ticket table: ref, kind badge, priority badge, description, status, overdue flag, date
- Create form: kind, description, priority, department, conversation link
- Detail panel: description, resolution textarea, status buttons, comment, assignment, history
- **API:** `GET /tickets`, `POST /tickets`, `PATCH /tickets/{id}`

### 2.5 Notifications
- Toggle: All / Unread only
- "Mark all as read" button
- Notification cards: icon, title, body, timestamp, link, read indicator
- **API:** `GET /notifications`, `POST /notifications/{id}/read`, `POST /notifications/read-all`

---

## 3. Patient Engagement

### 3.1 Contacts
- Search input (name or phone)
- Contact table: name, phone, language, consent, verified badge, date
- Contact Detail panel: info header, stats row (conversations/appointments/tickets), unified timeline
- **API:** `GET /contacts`, `GET /contacts/{id}`

### 3.2 Appointments
- Tabs: List / Time Slots / Book
- List: table with ref, patient, department, slot time, status, date
- Slots: date picker, department filter, slot grid with capacity
- Slot creation: department, specialist, date, time checkboxes, capacity
- Book: slot selector, patient name, phone, idempotency key
- Reschedule modal
- **API:** `GET /appointments`, `GET /appointments/slots`, `POST /appointments/slots`, `POST /appointments`, `POST /appointments/{ref}/reschedule`

### 3.3 Patient Feedback
- Stat cards: Total Responses, Average Rating, 5-star distribution bar
- Response list: rating stars, conversation link, timestamp
- **API:** `GET /feedback`

### 3.4 Outreach
- Event table: title, type badge, date, location, participant_count, status badge
- Create form: title, event_type, date, location, description, capacity
- **API:** `GET /outreach/events`, `POST /outreach/events`

### 3.5 Referrals
- Stats cards: Total, By Status, By Type, Conversion Rate
- Referral table: ref, referrer, type badge, patient, department, status, date
- Create form: contact, referrer details, reason, department
- Status transitions: received -> contacted -> booked -> completed (or -> lost)
- **API:** `GET /referrals/stats`, `GET /referrals`, `POST /referrals`, `PUT /referrals/{id}/status`

### 3.6 QA Scorecards
- Scorecard table: agent, conversation, score/max, status, date
- 9-dimension scoring: professionalism, accuracy, communication, empathy, timeliness, privacy, escalation, resolution, language (0-5 each)
- Coaching notes textarea
- **API:** `GET /qa/scorecards`, `POST /qa/scorecards`, `GET /qa/summary`

### 3.7 Workforce
- Agent list with availability status
- Current assignment counts
- **API:** `GET /users` (filtered by agent roles)

### 3.8 SLA Policies
- Policy table: name, priority badge, response target, resolution target, business hours, active
- Create/edit form
- Delete confirmation
- **API:** `GET /sla/policies`, `POST /sla/policies`, `PUT /sla/policies/{id}`, `DELETE /sla/policies/{id}`

---

## 4. Marketing

### 4.1 Campaigns
See [10-marketing-campaigns.md](10-marketing-campaigns.md)

### 4.2 Newsletters
- Table: subject, template, status badge, open_count, click_count, date
- Create: subject, template selector, HTML textarea, schedule datetime
- **API:** `GET /newsletters`, `POST /newsletters`

### 4.3 WhatsApp Broadcasts
- Tabs: Templates / Broadcasts
- Templates: name, language, status badge, category (read-only)
- Broadcasts: name, template, status badge, recipient_count, synced_at
- Create: name, template selector, description
- **API:** `GET /whatsapp/templates`, `GET /whatsapp/broadcasts`, `POST /whatsapp/broadcasts`

### 4.4 Web Chat
- Enable/disable toggle
- Embed code snippet (HTML/JS)
- Preview
- **API:** `GET /settings` (webchat_enabled), `PUT /settings`

---

## 5. AI & Automation

### 5.1 AI Agents
- Agent card grid: name, description, model, active toggle, tools, channels
- Inline editor: instructions textarea, model, temperature slider, max tokens, tool checkboxes
- Version history list
- **API:** `GET /ai/agents`, `PATCH /ai/agents/{id}`, `GET /ai/agents/{id}/versions`

### 5.2 Knowledge Base
- Tabs: Documents / Add Document / Retrieval Testing
- Documents: table with title, category, language, status badge, version, actions
- Status transitions: Submit -> Approve -> Publish (four-eyes rule)
- Add: title, category, language, access level, content textarea or file upload
- Test: query input, language filter, scored results with chunk preview
- **API:** `GET /knowledge/documents`, `POST /knowledge/documents`, `POST /knowledge/upload`, `POST /knowledge/documents/{id}/status`, `POST /knowledge/search`

### 5.3 Automation
- Toggle switches: reminders, surveys, ticket notifications
- Reminder offsets input, template name input
- "Run Now" button
- Run history table
- **API:** `GET /automation`, `PUT /automation/settings`, `POST /automation/run`

### 5.4 Workflow Builder
- Workflow table: name, trigger type badge, status badge, version, runs, last run
- Create/edit: name, description, trigger type, config, nodes, edges
- Actions: Publish, Pause, Archive, Run
- Run history per workflow
- **API:** `GET /workflows`, `POST /workflows`, `PUT /workflows/{id}`, `POST /workflows/{id}/publish|pause|archive|run`

### 5.5 Playground
- Chat input + message bubbles
- Processing trace panel
- Session selector
- **API:** `POST /ai/playground`

### 5.6 Providers
- Provider table: name, kind, model, secret_present, is_default, health
- Create/edit form: name, kind, model, URL, region, secret env, pricing
- Actions: Test, Set Default
- **API:** `GET /ai/providers`, `POST /ai/providers`, `PATCH /ai/providers/{id}`, `POST /ai/providers/{id}/test|default`

### 5.7 Governance
- AI enabled/disabled toggle (prominent)
- Reason input (required when disabling)
- Current provider, app mode, confidence threshold
- **API:** `GET /ai/governance`, `POST /ai/governance/kill-switch`

---

## 6. Intelligence

### 6.1 Reports
- Period selector, days range, channel filter
- Format: JSON preview / CSV / XLSX / PDF download
- Report table preview
- **API:** `GET /reports/operational`

### 6.2 Cost Management
See [09-dashboard-analytics.md](09-dashboard-analytics.md)

### 6.3 Sentiment
- Days selector, stat cards (analyzed, positive%, negative%, neutral%)
- Trend AreaChart, Distribution PieChart
- Recent items table
- **API:** `GET /sentiment/dashboard`

### 6.4 BI Assistant
- Chat interface for natural language queries (stub)
- **API:** `POST /analytics/bi-query` (planned)

### 6.5 Integrations
- 8 integration cards: EHR, WhatsApp, Issabel PBX, SMS, Email, Payment, Calendar, Lab
- Each: name, description, status indicator, health check
- **API:** `GET /health/status`

---

## 7. Administration

### 7.1 Services & Pricing
- Service table: name (EN/FR), department, kind, availability
- Create: department, name_en, name_fr, kind
- Pricing rows per service: category, amount XAF, type, status, effective_from
- Actions: Propose price, Approve, Retire
- **API:** `GET /services`, `POST /services`, `POST /services/{id}/prices`, `POST /prices/{id}/approve|retire`

### 7.2 Users & Roles
- User table: name, email, role select, department, active toggle, MFA badge, last_login
- Create: name, email, password, role, department
- Role permissions display
- **API:** `GET /users`, `POST /users`, `PATCH /users/{id}`

### 7.3 Audit Logs
- Filters: action, user, date
- Log table: timestamp, user, action, entity, details
- **API:** `GET /audit-logs`

### 7.4 System Health
- 13 component cards: DB, AI Provider, WhatsApp, SMS, Email, Scheduler, Backup, KB, Queue, Storage, Cache, Cert, Rate Limiter
- Each: status badge, details
- KPI summary
- **API:** `GET /health`

### 7.5 Backups
- Encryption key status, directory display
- "Create Backup" button
- Backup table: filename, size, SHA256, status, date
- Verify button
- **API:** `GET /backups`, `POST /backups/run`, `POST /backups/{id}/verify`

### 7.6 Settings
- AI policy, emergency escalation, hospital contact, environment (read-only)
- **API:** `GET /settings`, `PUT /settings`

### 7.7 My Account
- User info display
- MFA: Setup (QR), Enable (verify code), Disable (verify code)
- **API:** `POST /auth/mfa/setup|enable|disable`
