# 04 — User Roles, Personas & Permissions

## Permission Catalogue (32 permissions)

```
dashboard.view, conversations.view, conversations.reply, contacts.view,
knowledge.view, knowledge.manage, knowledge.approve,
appointments.view, appointments.manage, services.view, services.manage, pricing.approve,
tickets.view, tickets.manage, ai.view, ai.manage, ai.playground, governance.manage,
costs.view, users.manage, audit.view, settings.manage, health.view,
campaigns.view, campaigns.manage, referrals.view, referrals.manage,
qa.view, qa.manage, workflows.manage, reports.view, reports.export
```

## Role Definitions (14 roles)

| Role | Permissions | Persona |
|------|------------|---------|
| **Super Administrator** | `*` (all) | Hospital CIO / IT Director — full system control |
| **IT Administrator** | All `.view` + users.manage, settings.manage, ai.manage, ai.playground | IT staff managing infrastructure and user accounts |
| **AI Administrator** | dashboard, ai.*, governance, knowledge.view, conversations.view, costs, health | AI/ML engineer tuning agents and monitoring quality |
| **Contact Centre Manager** | dashboard, conversations.*, contacts, tickets.*, appointments.*, services.view, knowledge.view, ai.view, ai.playground, governance, costs | Oversees daily operations, can escalate and manage |
| **Contact Centre Supervisor** | dashboard, conversations.*, contacts, tickets.*, appointments.*, services, knowledge | Shift supervisor — monitors queues, handles escalations |
| **Contact Centre Agent** | conversations.*, contacts, tickets.*, appointments.*, services, knowledge | Frontline agent — answers messages, books appointments |
| **Knowledge Base Manager** | knowledge.view/manage, ai.playground, services.view | Creates and edits knowledge documents |
| **Knowledge Base Approver** | knowledge.view/approve, services.view, pricing.approve | Reviews and approves documents + pricing (four-eyes) |
| **Appointment Officer** | appointments.*, contacts, services.view | Manages appointment calendar and bookings |
| **Department Manager** | dashboard, appointments.view, tickets.*, services, knowledge | Department head — views own area's performance |
| **Quality Assurance Officer** | dashboard, conversations.view, tickets.view, ai.view, ai.playground, knowledge | Reviews conversation quality, runs QA evaluations |
| **Finance Manager** | dashboard, costs, services.*, pricing.approve | Monitors costs, approves service pricing |
| **Auditor** | All `.view` permissions | External/internal auditor — read-only access |
| **Read-only Executive** | dashboard.view, costs.view | C-suite — views KPIs and cost dashboards |

## Permission Enforcement
- **Backend:** Every route uses `Depends(require("permission.name"))` — permissions are checked server-side on every request
- **Frontend:** `useApp().can("permission")` controls UI visibility (hides nav items, buttons, tabs)
- **Wildcard:** `*` in role permissions grants all — only Super Administrator has this
- **OR logic:** `require("perm.a", "perm.b")` = user needs at least ONE of the listed permissions
- **Four-eyes rule:** A document author cannot approve their own document (enforced server-side in knowledge.py)

## Authentication Flow
1. User submits email + password to `POST /auth/login`
2. Server verifies scrypt hash, checks lockout status
3. If MFA enabled: returns `mfa_required: true`, user submits TOTP code
4. On success: returns JWT token (8-hour TTL) + user object with role + permissions
5. Frontend stores token in `sessionStorage`, attaches as `Bearer` header
6. WebSocket authenticates via `bearer` subprotocol with same token
7. On 401: frontend auto-logs out and redirects to login
