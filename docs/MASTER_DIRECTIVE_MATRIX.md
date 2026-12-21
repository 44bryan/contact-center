# Master directive: implementation matrix · 21 December 2026

Branch `feature/master-directive` (from `feature/agent-workspace`). Not merged, pushed or deployed. Synthetic data only.

How this was made: an independent read-only review of the code against the directive, with each item checked for a screen
that calls an endpoint that stores something. It was not run. Items marked **built this session** were also tested.
"External" means it cannot be finished without a credential, a supplier document or a decision from the hospital.

## Built in this pass

| Directive section | What | Test |
|---|---|---|
| 8 Ten themes | MICEI Signature, Executive Blue, Ocean, Emerald, Royal Indigo, Platinum, Midnight, Graphite, Champagne, Amethyst, plus High Contrast kept for accessibility. Light and dark for each; preview cards; switching without reload; follows the device setting | 264 views (11 themes, light and dark, 12 pages): no accessibility or contrast problems |
| 8 Per-user and hospital default | Each person's theme and light/dark choice is saved with their account (migration 0010). Administrators set a hospital default. Order: own choice, hospital default, this browser | Backend test; browser check clears the browser and the choice remains |
| 32 Wall display | `/wallboard`: waiting, longest wait, active, staff available, waiting by channel, replies within target, messages by hour, alerts. Counts only; refreshes every 10 seconds; full screen | Browser check: no navigation, no phone numbers, no accessibility violations; role check |
| 33 Morning briefing | Once each opening day a notification to staff and supervisors, and `GET /briefing`: new, unresolved, urgent, appointments booked, open complaints | Backend tests (sent once a day, only when open) |
| 11 Delivery receipts | WhatsApp delivered/read/failed receipts now reach broadcast figures (they only updated the message before) | Backend test (repeated and out-of-order receipts) |

Google Stitch: connected and used for the December redesign project (`MICEI Contact Centre — Advanced Redesign`, 80 screens).
A request for a wall display design this session timed out and produced no screen; **the wall display was built from the
existing design system, not from a Stitch design.**

## Matrix

States: **Working**, **Improve** (exists but needs work), **Partial**, **Missing**. P0 to P3 follow section 40.

| Area | State | What is absent | Priority | Without credentials |
|---|---|---|---|---|
| Inbox filters | Partial | Unassigned, AI, staff, escalated-only, archived, spam, priority filters | P0 | Yes, medium |
| Reply-target chips | Working | | | |
| Chat media, voice notes | Missing | Only a text placeholder is stored; email attachments exist | P0 | Needs WhatsApp for media |
| Quick replies | Partial | "/" insertion, variables | P1 | Yes, small |
| Translation (agents) | Missing | | P2 | Needs a model |
| WhatsApp templates sync, 24-hour window shown to staff, setup wizard | Missing | | P0 | External |
| Telephony | Partial | Text simulator only; no telephone-system bridge | P2 | External |
| AI safety, English and French | Improve | Emergency wording awaits clinical approval | P0 | Decision |
| Knowledge approval, public/internal separation | Working | | | |
| Knowledge versions, expiry, editing | Partial | Overwrites without history; no edit or expiry in the screen | P0 | Yes, small |
| Scanned documents, unanswered-question list, knowledge dashboard | Missing | | P1 | Yes, medium |
| AI provider fallback, timeouts, model per task | Partial | No second provider; no timeout on real providers | P1 | Yes, small |
| Sentiment | Partial | Rules only; correction has no screen; no trend or gauge | P2 | Yes, medium |
| Agent copilot | Partial | Summary and draft only; no translate, grammar or tone | P2 | Needs a model |
| Routing | Improve | Manual or automatic assignment only; no round robin, overflow or supervisor escalation | P2 | Yes, medium |
| Patient records (CRM) | Partial | Create/edit, tags, merge, segments | P1 | Yes, medium |
| Appointments | Improve | Staff booking, change and cancellation send the patient nothing; no calendar view | P1 | Yes, small (simulated) |
| Follow-up tasks | Missing | | P1 | Yes, medium |
| Newsletter builder | Partial | Drag-and-drop blocks, test send | P1 | Yes, large |
| Campaigns | Partial | Pause, budget, calendar; "recurring" sends once | P1 | Yes, medium |
| Workflow builder | Partial | Step editor; a run completes without doing the steps | P2 | Yes, large |
| Tickets | Partial | Categories, attachments, root cause, restricted visibility | P1 | Yes, medium |
| Workforce | Partial | Shifts, breaks, coaching | P2 | Yes, medium |
| Quality assurance | Partial | Agent acknowledgment | P2 | Yes, small |
| Reply targets (SLA) | Working | Public holidays not handled | | |
| Analytics | Partial | Department and language filters, drill-down; some executive figures not measured | P1 | Yes, medium |
| Wall display | **Built** | | | |
| Morning briefing | **Built** (notification and figures); a panel in the Command Centre is not built | | | |
| Retention rules, access and deletion requests | Missing | | P0 | Decision and large |
| Rate limiting | Partial | Sign-in and web chat only; in memory | P0 | Yes, medium |
| Health page | Working | Some rows may be stale | | |
| Offline drafts | Improve | Chat drafts are lost on reload; email drafts persist | P1 | Yes, small |
| Multiple organisations | Not started | Single hospital by design | P3 | Decision |

## Directive items this pass did not reach

From the review's ten most valuable items that need no credential, only the morning briefing was built. Not built:
inbox filters, follow-up tasks, patient create/edit/merge, the unanswered-question list, knowledge edit and expiry, quick
replies with variables, ticket categories, appointment notices, retention and deletion requests. Also not built: the
newsletter block builder, workflow step editor, shifts and breaks, voice, WhatsApp media. Only WhatsApp media and the
model-based copilot need a credential.

## Next, in order

1. Inbox filters; appointment notices; knowledge edit and expiry (all small or medium, no credentials).
2. Follow-up tasks; patient edit, tags and merge; unanswered-question list.
3. Retention and access/deletion requests, after a decision on the rules.
4. Newsletter blocks; workflow step editor.

## Test results for this pass

| Check | Result |
|---|---|
| Backend tests | 212 passed |
| Type check, production build | Passed |
| Browser: 31 task flows, role checks, live checks (offline, server down, sign-in, live messaging) | Passed |
| Browser: workspace, routing, waiting list, attendance, email, AI, quality, outbound | Passed (attendance and outbound need test data and the worker; see below) |
| Browser: 11 themes, light and dark, 12 pages | 264 views, no problems |
| Browser: wall display and saved appearance | Passed |
| Page sweep | 228 views, no problems; 11 "untranslated" hits are already French or timings |
| Widths, French | Passed |
| Migration 0010 on a copy of the development database, then on the development database | No rows lost, no drift, integrity ok |

The attendance check consumes one past appointment, so the test database needs a fresh one before each run; the outbound
check needs the background worker switched on. The wall display page is not in the sweep's route list (it has no menu).
Not run: load test of 50 simultaneous conversations, PostgreSQL, Docker, any outside provider.

Rollback for migration 0010: stop the backend and restore `backend/data/backups/pre-directive-20261221-194153/micei_dev.db`
(SHA-256 `b693239e4e2439c8e1fb0f9626a798643d59f9d1bca1a57d36708c4ea1576e71`) over `backend/micei_dev.db`.
