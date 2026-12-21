# Readiness report · stabilisation exercise · 21 December 2026

Branch `feature/agent-workspace`. Not merged, not pushed, not deployed. Synthetic data only.

## Assessment

**Ready for your review and for internal demonstration. Not ready for production or for real patient data.**
No external provider is connected, nothing has run on Docker or PostgreSQL, and clinical and policy decisions are
still open (see "Decisions needed").

## Database

| Step | Result |
|---|---|
| Database | SQLite, `backend/micei_dev.db` (no `.env`; default settings) |
| Backup | `backend/data/backups/pre-stabilisation-20261221-170744/` (database and uploads, git-ignored). SHA-256 of the database: `31262368f8de0837526bb3aaae7992294d7250a031632d7d9abff1c693d33343` |
| Rehearsal on a copy | 0002 → 0009 succeeded; second run changed nothing; no table, column or row lost; no drift from the models |
| Downgrade on a copy | 0009 → 0002 and up again succeeded, data kept |
| Applied to development database | Yes. Version 0009, integrity check passed, existing data unchanged |

**Rollback:** stop the backend, then copy `micei_dev.db` from the backup folder over `backend/micei_dev.db`, and start
the code version that matches it. Prefer this to `alembic downgrade`. Anything entered after the upgrade is lost.

## Application recovery

Obsolete development servers of this application were running old code; they were stopped, and one backend and one
frontend started. Open **http://127.0.0.1:5173**. They now listen on this computer only (before, they were reachable
from the local network with the demonstration password).

## Tests run

| Check | Result |
|---|---|
| Backend tests | 208 passed |
| Type check, production build | Passed (one bundle is over 500 kB) |
| Browser task flows | 31 of 31 |
| Role checks (agent, supervisor, auditor, executive), live checks (offline, server down, sign-in with two-step, live messaging) | Passed |
| Page sweep | 228 views, no layout or accessibility errors. 12 "untranslated" hits are already French or are timings |
| Feature checks: workspace, outbound, routing, waiting list, attendance, email, AI, quality | Passed |
| Six themes, light and dark | 144 views, no problems |
| Other widths; French | Passed; one untranslated audit label found and fixed |
| Production-mode start from an empty SQLite database | Passed |

The theme, width, quality and feature checks ran after the security fixes but before two last cosmetic changes (one
spacing margin, audit labels); the sweep and French check ran after them.

Failures met on the way, all resolved: two tests written for this exercise were wrong; the workspace check clicked the
wrong button; the outbound check needs the background worker switched on (one run also showed "Failed to fetch" through
the Kaspersky browser script on this computer and did not recur); the attendance check needed a past appointment.

**Not done:** there are no frontend unit tests; there is no pixel-comparison visual regression; screens were inspected
by eye only as a sample; the screens were not re-compared with the Stitch designs; no load test.

## Security defects fixed

| Severity | Defect |
|---|---|
| Critical | Replying or taking over would have failed on PostgreSQL (row lock on a joined query) |
| Critical | Outside demo, the first administrator could be created with a blank or the demonstration password |
| High | A provider setting could name any server secret and send it to any address |
| High | A user administrator could give themselves more permissions |
| Medium | Mail server certificates not verified; patient names sent to the AI model; the playground booked real places and opened real tickets; referral free text copied into the audit log; a user could write from another department's mailbox; over-long input would fail on PostgreSQL; the reply limit hid what had just been booked; upgrade from 0005 would fail on PostgreSQL |

PostgreSQL items were fixed from reading the code and the generated SQL; they have not run on PostgreSQL.

## Functional and visual defects fixed

- Appointment Officers could not see their own notifications.
- Successful sign-ins counted towards the sign-in limit, which would lock out a team sharing one address.
- AI drafts were recorded at zero cost.
- Backup script failed when no file had ever been uploaded.
- Tests wrote attachments into the real uploads folder (5 leftover test files remain in `backend/data/uploads/email`).
- Handover panel fields ran into the figures below them.

## Open security and reliability items

| Item | Why open |
|---|---|
| A user administrator (IT Administrator) can still create accounts with built-in roles that have more access than theirs, or reset their passwords (never Super Administrator) | Policy decision |
| Frontend packages: Vite (critical) and esbuild affect the development server only; React Router (high) has redirect and slow-matching flaws. Notification links are already checked | Fixes are major version upgrades; do them next, with the full test run |
| An incoming WhatsApp message is lost if processing fails after receipt | Needs a retry queue |
| No second-person approval for campaigns; two-step sign-in not compulsory, codes can be reused within their window | Decision / next work |
| Public web chat can book places without verification beyond its rate limit | Decision |
| Any agent can publish a saved reply to everyone; knowledge editors with approval rights need review of who approves | Decision |
| Attachments are not scanned for viruses; incoming mail has no archive limit | Needs a scanner and a retention rule |
| Server-side sign-out list and shared rate limiting | Not built |

Not reviewed: record-system connectors, WhatsApp adapter, document search, intent rules, identity checks and cost code
beyond what is listed above, most frontend code, Python dependency vulnerabilities.

## Modules

| Module | State |
|---|---|
| Sign-in and two-step, roles, users, audit log | Working, tested |
| Dashboard, command centre, analytics, reports, costs | Working, tested on synthetic data |
| Inbox, agent workspace, assignment, routing, SLA alerts, quality reviews, notifications | Working, tested; automatic routing and opening hours off by default |
| Contacts, appointments, waiting list, attendance, tickets, referrals, outreach | Working, tested; waiting-list patients are not messaged automatically |
| Email, newsletters, campaigns, broadcasts | Working, **delivery simulated** |
| Knowledge base and document search, AI agents, limits, ratings, governance | Working with the **mock model** |
| Calls | **Simulator only** |
| Settings, themes, English/French | Working, tested |
| Records system (EHR) | **Mock only** |
| Sentiment | Rules, not an AI model |

**Partly done:** communication figures (email only), segmentation (language and tag only), incoming mail (tested with a
stand-in).

**Missing:** real records connector, patient follow-up tasks, AI evaluation question set, AI email drafting, approval of
outgoing email, open/click tracking, delivery receipts, Microsoft Graph mail, patient portal.

No button without an action was found. Seven calls with a computed address were not matched by the automatic route
check; each belongs to a screen action.

## Credentials and access needed

Email (SMTP/IMAP or Microsoft 365), WhatsApp Business, SMS gateway, an AI provider account and authorisation to send
data to it, Issabel/Asterisk access, speech provider, records-system documentation and test environment, a public HTTPS
name and certificate.

## Deployment

| Item | State |
|---|---|
| Compose file, backup and check scripts | Syntax checked only |
| Docker images, PostgreSQL, Nginx, HTTPS, health checks in containers, restore of a PostgreSQL backup | **Not testable here** (not installed) |
| Redis | Not used; run exactly one backend instance |
| Persistent storage | Named volumes for database and application data; copy backups off the server |
| Monitoring | A check script only; no metrics or alerting service |
| Environment | `.env.production.example`; secrets must be generated; first start refuses a weak administrator |

## Decisions needed

1. May a user administrator create or reset accounts with more access than their own?
2. Is a second approver required for campaigns, and must two-step sign-in be compulsory?
3. Approved opening hours and out-of-hours wording; clinician-approved emergency rules.
4. May patient messages go to an outside AI provider, and which?
5. Microsoft 365 or another mail service; official logo; a machine with Docker and PostgreSQL for rehearsal.

## Next priorities

1. Rehearse deployment on Docker and PostgreSQL, including backup and restore.
2. Upgrade Vite and React Router.
3. Connect one provider at a time in a test environment.
4. Retry queue for incoming messages; virus scanning.
