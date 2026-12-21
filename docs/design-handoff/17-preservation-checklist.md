# 17 — Functional Preservation Checklist

Every item below MUST work identically in the redesigned frontend. The backend API remains unchanged — the new frontend must call the same endpoints with the same request/response shapes.

---

## Authentication & Session

- [ ] Login with email + password → JWT token stored in sessionStorage
- [ ] MFA flow: login returns `mfa_required`, second step submits TOTP code
- [ ] Auto-logout on 401 response from any API call
- [ ] Token attached as `Authorization: Bearer <token>` on every request
- [ ] WebSocket connection with `bearer` subprotocol carrying the same token
- [ ] Permission-based UI filtering via `can(permission)` check
- [ ] Session does NOT persist across browser tabs (sessionStorage, not localStorage)

## Navigation & Routing

- [ ] 38 routes accessible via hash-based URLs (or equivalent in new router)
- [ ] 6 sidebar sections with correct grouping of items
- [ ] Permission-based nav item visibility (items hidden when user lacks permission)
- [ ] Section collapse/expand behavior
- [ ] Notification badge on Notifications nav item showing unread count
- [ ] Search dialog (Cmd+K / Ctrl+K) filtering nav items
- [ ] Mobile responsive: drawer navigation below 768px
- [ ] Default route loads Dashboard/Overview

## Dark Mode

- [ ] Toggle in topbar persisted to localStorage
- [ ] `.dark` class on `<html>` element
- [ ] All UI elements adapt: backgrounds, text, borders, badges, charts
- [ ] No white flash on page load in dark mode

## Language Toggle

- [ ] EN/FR toggle in topbar
- [ ] All translated strings switch on toggle
- [ ] Saved replies use `body_fr` when language is French
- [ ] Language persisted across page navigations

## Inbox

- [ ] Three-panel layout: list / thread / contact sidebar
- [ ] Conversation list with status/channel filters, search, "mine" toggle
- [ ] Real-time updates via WebSocket (new messages appear without refresh)
- [ ] Thread view: message bubbles differentiated by sender type (patient/AI/agent/note)
- [ ] Escalation banners inline in thread
- [ ] Takeover / Release / Resolve buttons with correct state transitions
- [ ] Tag editor: add/remove tags with alphanumeric validation
- [ ] Saved replies picker: search, scope filter, insert body, track usage
- [ ] Internal notes: separate visual treatment (amber/dashed border)
- [ ] Contact detail sidebar: stats + unified timeline
- [ ] Mark as read on thread open
- [ ] Mobile: single-panel with back navigation

## Dashboard

- [ ] 6 stat cards with correct values from API
- [ ] Delta trend badges comparing current vs previous period
- [ ] Days selector (7/14/30) refreshes all data
- [ ] Channel filter refreshes all data
- [ ] 6 charts: daily volume, channel pie, status bar, intent bar, language donut, escalation bar
- [ ] Charts use correct color constants (PALETTE, CH_COLOR, STS_COLOR)

## AI Management

- [ ] Agent list with inline editor (tools, model, temperature, instructions)
- [ ] Prompt versioning: changing instructions increments version, history viewable
- [ ] Provider management: CRUD, test connection, set default
- [ ] Governance kill switch: enable/disable with reason (required when disabling)
- [ ] Playground: test messages through real pipeline as TEST traffic

## Knowledge Base

- [ ] Document CRUD with text entry and file upload
- [ ] Status workflow: draft → under_review → approved → published → archived
- [ ] Four-eyes rule enforcement (UI should show error when author tries to approve)
- [ ] Retrieval testing with scored results
- [ ] Category selector with 21 predefined categories

## Operations

- [ ] Appointment slot creation with date/time/capacity
- [ ] Appointment booking with idempotency key
- [ ] Appointment reschedule and cancel
- [ ] Service CRUD with department association
- [ ] Price proposal → approval → retirement workflow
- [ ] Ticket CRUD with status transitions
- [ ] Resolution required before resolving/closing tickets
- [ ] Ticket history timeline
- [ ] Patient feedback display with rating distribution

## Marketing

- [ ] Campaign CRUD with status workflow (draft → pending → approved → scheduled)
- [ ] Newsletter CRUD with HTML editor
- [ ] WhatsApp template display (read-only)
- [ ] WhatsApp broadcast CRUD
- [ ] Outreach event CRUD with participant management

## Reports & Analytics

- [ ] Operational reports with period/days/channel filters
- [ ] Export formats: CSV, XLSX, PDF (download triggers)
- [ ] Cost management with budget tracking
- [ ] Sentiment dashboard with charts
- [ ] BI Assistant chat interface (stub — maintain UI even if backend not complete)

## Administration

- [ ] User CRUD with role assignment via dropdown
- [ ] Audit log with filterable event list
- [ ] System health with 13 component status checks
- [ ] Settings management
- [ ] Backup create and verify
- [ ] Automation settings and manual trigger
- [ ] SLA policy CRUD
- [ ] QA scorecard 9-dimension evaluation form
- [ ] Workflow builder CRUD with publish/pause/archive
- [ ] Referral management with status transitions
- [ ] Integration health view

## Miscellaneous

- [ ] Simulated voice calls (start, say, hangup) in demo/sandbox mode
- [ ] WhatsApp simulator in demo/sandbox mode
- [ ] WebChat widget configuration (enable/disable, embed snippet)
- [ ] My Account page with MFA setup/disable
- [ ] Currency formatting: XAF with fr-CM locale
- [ ] Date formatting: ISO format in API, locale-aware in display
- [ ] Pagination: limit/offset pattern on all list views

---

## API Contract Preservation Rules

1. **Do not change** any API endpoint paths — the backend is fixed
2. **Do not change** request body field names or types
3. **Do not change** how the JWT token is sent (Bearer header)
4. **Do not change** the WebSocket protocol (bearer subprotocol)
5. **Preserve** all query parameter names and types
6. **Preserve** error handling: 401 → logout, 403 → permission error display, 409 → conflict message, 422 → validation error display
7. **Preserve** the download mechanism for report exports (binary response with Content-Disposition)

---

## Verification Test Plan

After redesign, verify each checkbox above by:
1. Running the backend in demo mode: `cd backend && uvicorn app.main:app --reload`
2. Logging in with `admin@micei.local` / `ChangeMe-Demo-2026`
3. Visiting each of the 38 routes and confirming data loads
4. Testing each CRUD operation
5. Testing dark mode toggle
6. Testing language toggle
7. Testing mobile responsive layout (Chrome DevTools device mode)
8. Testing WebSocket updates (open two tabs, modify conversation in one)
9. Testing report downloads (CSV, XLSX, PDF)
10. Testing permission enforcement (create a limited-role user and verify hidden elements)
