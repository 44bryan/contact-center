# Permission matrix

Written from `backend/app/core/security.py`. The server checks every permission. The screens hide what a role cannot do, but that is only for comfort.
System roles are updated from the code each time the backend starts, so an existing database needs no manual change. Roles that the hospital created itself are not changed: give them `qa.view` if they must read evaluations.

## New permissions

| Permission | Super | IT | AI admin | Manager | Supervisor | Agent | KB manager | KB approver | Appointments | Department | Quality | Finance | Auditor | Executive |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `qa.view_own` | yes |  |  | yes | yes | yes |  |  |  |  | yes |  |  |  |
| `qa.create` | yes |  |  | yes | yes |  |  |  |  |  | yes |  |  |  |
| `qa.edit` | yes |  |  | yes | yes |  |  |  |  |  | yes |  |  |  |
| `qa.submit` | yes |  |  | yes | yes |  |  |  |  |  | yes |  |  |  |
| `qa.review` | yes |  |  | yes | yes |  |  |  |  |  | yes |  |  |  |
| `qa.approve` | yes |  |  | yes |  |  |  |  |  |  |  |  |  |  |
| `qa.delete` | yes |  |  | yes |  |  |  |  |  |  | yes |  |  |  |
| `qa.export` | yes |  |  | yes | yes |  |  |  |  |  | yes |  |  |  |
| `sla.supervise` | yes |  |  | yes | yes |  |  |  |  |  |  |  |  |  |

`qa.manage` is an older permission and still allows everything for quality except approval. No default role lost a permission (0).
Existing permissions that a role gained: AI Administrator: `qa.view`; Contact Centre Manager: `qa.view`; Contact Centre Supervisor: `qa.view`; Quality Assurance Officer: `qa.view`.

## What each role can do with quality evaluations

| Action | Who | Extra rule on the server |
|---|---|---|
| View all | Quality, Supervisor, Manager, Auditor, IT, AI admin, Super | An unfinished evaluation about yourself stays hidden |
| View own | Agent, Supervisor, Manager, Quality | Only after approval, only about themselves |
| Create, submit | Quality, Supervisor, Manager, Super | Never about yourself. Every area must be scored to submit |
| Edit | Create roles | Only the writer, only before review |
| Delete | Quality, Manager, Super | Only the writer or a manager, only before review, never about yourself |
| Review, return | Quality, Supervisor, Manager, Super | Never your own work, never about yourself |
| Approve | Manager, Super | Same, and only after review |
| Export | Quality, Supervisor, Manager, Super | The download is recorded |

## Access that was closed

These calls were allowed before and are now refused, because the role should only read.

| Call | Before | Now |
|---|---|---|
| Create or change an evaluation | Everyone who can read conversations, including Auditor and AI admin | The roles above |
| Read the evaluations of colleagues | An agent could read every evaluation | An agent sees only their own, after approval |
| Correct a sentiment result | Everyone who can open the dashboard, including Executive and Auditor | `ai.manage`, `qa.edit`, `qa.manage` or `settings.manage` |
| Mark a conversation as read | A reader cleared the unread count for the staff who answer | Only a role that can reply clears it. The call still succeeds for others |

## Added read access

| Call | Who | What it returns |
|---|---|---|
| `GET /staff` | Roles that work with conversations, tickets or quality | Name and whether the account is active. No email, no role |
| `GET /sla/performance` | `dashboard.view` or `sla.supervise` | Totals. The list of late patients needs `conversations.view` |
| `GET /integrations/status` | `settings.manage` or `health.view` | Names of settings and whether they are set. Never a value |

## All other permissions (unchanged)

| Permission | Super | IT | AI admin | Manager | Supervisor | Agent | KB manager | KB approver | Appointments | Department | Quality | Finance | Auditor | Executive |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `dashboard.view` | yes | yes | yes | yes | yes |  |  |  |  | yes | yes | yes | yes | yes |
| `conversations.view` | yes | yes | yes | yes | yes | yes |  |  |  |  | yes |  | yes |  |
| `conversations.reply` | yes |  |  | yes | yes | yes |  |  |  |  |  |  |  |  |
| `contacts.view` | yes | yes |  | yes | yes | yes |  |  | yes |  |  |  | yes |  |
| `knowledge.view` | yes | yes | yes | yes | yes | yes | yes | yes |  | yes | yes |  | yes |  |
| `knowledge.manage` | yes |  |  |  |  |  | yes |  |  |  |  |  |  |  |
| `knowledge.approve` | yes |  |  |  |  |  |  | yes |  |  |  |  |  |  |
| `appointments.view` | yes | yes |  | yes | yes | yes |  |  | yes | yes |  |  | yes |  |
| `appointments.manage` | yes |  |  | yes | yes | yes |  |  | yes |  |  |  |  |  |
| `services.view` | yes | yes |  | yes | yes | yes | yes | yes | yes | yes |  | yes | yes |  |
| `services.manage` | yes |  |  |  |  |  |  |  |  |  |  | yes |  |  |
| `pricing.approve` | yes |  |  |  |  |  |  | yes |  |  |  | yes |  |  |
| `tickets.view` | yes | yes |  | yes | yes | yes |  |  |  | yes | yes |  | yes |  |
| `tickets.manage` | yes |  |  | yes | yes | yes |  |  |  | yes |  |  |  |  |
| `ai.view` | yes | yes | yes | yes |  |  |  |  |  |  | yes |  | yes |  |
| `ai.manage` | yes | yes | yes |  |  |  |  |  |  |  |  |  |  |  |
| `ai.playground` | yes | yes | yes | yes |  |  | yes |  |  |  | yes |  |  |  |
| `governance.manage` | yes |  | yes | yes |  |  |  |  |  |  |  |  |  |  |
| `costs.view` | yes | yes | yes | yes |  |  |  |  |  |  |  | yes | yes | yes |
| `users.manage` | yes | yes |  |  |  |  |  |  |  |  |  |  |  |  |
| `audit.view` | yes | yes |  |  |  |  |  |  |  |  |  |  | yes |  |
| `settings.manage` | yes | yes |  |  |  |  |  |  |  |  |  |  |  |  |
| `health.view` | yes | yes | yes |  |  |  |  |  |  |  |  |  | yes |  |
| `campaigns.view` | yes | yes |  |  |  |  |  |  |  |  |  |  | yes |  |
| `campaigns.manage` | yes |  |  |  |  |  |  |  |  |  |  |  |  |  |
| `referrals.view` | yes | yes |  |  |  |  |  |  |  |  |  |  | yes |  |
| `referrals.manage` | yes |  |  |  |  |  |  |  |  |  |  |  |  |  |
| `qa.view` | yes | yes | yes | yes | yes |  |  |  |  |  | yes |  | yes |  |
| `qa.manage` | yes |  |  |  |  |  |  |  |  |  |  |  |  |  |
| `workflows.manage` | yes |  |  |  |  |  |  |  |  |  |  |  |  |  |
| `reports.view` | yes | yes |  |  |  |  |  |  |  |  |  |  | yes |  |
| `reports.export` | yes |  |  |  |  |  |  |  |  |  |  |  |  |  |
