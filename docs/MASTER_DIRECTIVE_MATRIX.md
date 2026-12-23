# Master directive: implementation matrix · updated 23 December 2026 (Phase 4)

## Independent review of 506225c with audit branch corrections

[Release decision and evidence](INDEPENDENT_RC_AUDIT.md) supersede the historical rows below.

| Area | Verified | Release gate |
|---|---|---|
| Bulk, workflow and wording approvals | Contributor checks, publication hash, independent wording review and conditional bulk approval | Historical provenance, worker verification and concurrency coverage incomplete |
| Retention | Mandatory separation and execution guard | Require signed policy, immutable preview binding and restore drill |
| Delivery | Shared durable request reservations, SMTP and bulk retry restrictions | Provider reconciliation, workflow replay, media and variable broadcasts unresolved |
| Access | Session and role regression tests, executive department request corrected | SEC-09 open for hospital approval |
| AI | Independent rerun of existing held-out set and pilot handoff | No autonomous replies |
| Data and deployment | SQLite and PostgreSQL 18, migration 0025 and synthetic restore | Docker, actual server recovery and media recovery unverified |
| Integrations | Simulated communications only | No provider or patient authorization |

## Historical Phase 4 assessment

**Phase 4 status follows.** The same seven states apply (Implemented, Simulated, Real, Awaiting approval, Blocked, Pilot, Production). **Nothing is "Real" or "Production".** Code completion is not operational readiness: every channel is tested with simulators only, and no real patient was ever messaged.

| Phase 4 section | Implemented | Simulated | Real | Still needed |
|---|---|---|---|---|
| 2 Two-person approval for bulk messages (campaigns, newsletters, WhatsApp broadcasts; workflows that message patients) | yes: submit, review, approve, schedule; creator and last editor excluded; editing cancels approvals; rejection with comment; history; server-enforced; worker re-checks | yes (`test_campaign_approval`, 17 tests) | no | hospital names the approver roles (Administrative Director and Deputy are proposed, configurable by a Super Administrator); browser test of the second person's own screen |
| 3 Session revocation | yes: server-side sessions, 15-minute access tokens, rotating refresh cookie, logout and logout-everywhere, administrator force sign-out, automatic revocation on deactivation, reset, role change, password or two-step change, one-time WebSocket tickets | yes (`test_sessions`, 19 tests; PostgreSQL suite) | no | trusted-proxy setting at the hospital |
| 4 Security findings SEC-01 to SEC-09 | SEC-01 to SEC-08 remediated; SEC-09 awaiting hospital decision | yes (`test_security_remediation`, `test_security_matrix`; the SEC-01 xfail became a passing test) | no | open items listed in `SECURITY_ASSESSMENT.md` (workflow publisher rule, template double-send index, worker signal handling) |
| 5, 6 WhatsApp templates and Inbox use | yes: 18 EN/FR local drafts, versions, wording approval, validation, status sync, 24-hour window rule, Inbox template picker | yes (`test_whatsapp_templates`, 20 tests) | **no**: Meta has approved nothing | Meta Business account, test number, public HTTPS, template approval; several Meta rules unverified; template variables not yet sent for broadcasts and reminders |
| 7 AI architecture and benchmark | yes (tool, dataset, report) | yes; tier-2 only for qwen2.5:1.5b on 24 items; gemma4:12b did not finish | no | clinician-written held-out safety set; model comparison on the hospital FAQ. **Held-out rule accuracy is low (intent 26%, safety 71%): the keyword screen is a safety net only** |
| 8 PostgreSQL and deployment specification | yes: compose services (db, backend, worker, ai, backup, web), env template, spec | yes: migrations 0001 to 0024 on PostgreSQL 16.2, drift 0, downgrade and upgrade, full suite 433 passed | no | **Docker images never built here** (no Docker on this laptop); pilot server |
| 9 Extended load tests | yes (`loadext.sh`) | yes: 50 / 100 / 200, 0 failures, duplicates create no rows | no | e-mail volume run, database restart, real media, PostgreSQL under extended scenarios |
| 10 Frontend design QA | yes: default theme MICEI Blue, approval, session and template screens | yes | n/a | hospital logo and exact blue; button visibility by permission |
| 11 Channel readiness (e-mail, AI, WhatsApp, STT, telephony, SMS, EHR) | requirements written (`EXTERNAL_INTEGRATION_REQUIREMENTS.md`) | simulated only | **no** | every external credential and decision |
| 12 Final regression | see `PHASE4_REPORT.md` | | | |
| 13 Controlled pilot mode | yes: allow-lists, banner, enforced on WhatsApp, SMS, bulk and staff e-mail | yes (`test_pilot`) | no | pilot team list and hospital sign-off |
| 14 Independent review | yes: three reviewers; every finding checked and fixed or recorded | n/a | n/a | open items recorded |

# Master directive: implementation matrix · updated 22 December 2026 (Phase 3)

**Phase 3 status comes first.** Seven states are used and never mixed: **Implemented** (code exists) · **Simulated** (tested with simulated providers) · **Real** (tested with a real provider) · **Awaiting approval** (the hospital must decide) · **Blocked** (an outside dependency) · **Pilot** (ready for a controlled pilot) · **Production** (ready for production). Code completion is not operational readiness. **Nothing is at "Real" or "Production" yet**, apart from one local AI model tested with synthetic prompts. All work is on branch `feature/master-directive`; nothing is merged, pushed or deployed.

| Phase 3 section | Implemented | Simulated | Real | Still needed |
|---|---|---|---|---|
| 3 Saved AI conversation summaries (versions, handover and closing, edit, regenerate, audit, labelled as unverified) | yes | yes (`test_summaries`, `summary.mjs`) | no | none for the feature; a model-written narrative only with an approved model |
| 4 Regression: isolated runner with worker, honest exit codes, self-seeding tests | yes | yes: 29 of 29 browser checks pass (28 in one full run, `workforce` fixed and re-run alone) | n/a | none |
| 5 Sentiment: wording-based, bilingual, confidence, channel/department filters, complaint trend, supervisor review, corrections kept, "not enough data" states, voice-transcript ready | yes | yes (`test_sentiment`, `setup.mjs`) | local model tested with 3 synthetic messages (correct labels, 13 to 38 s each on this laptop) | speech-to-text provider for real voice transcripts |
| 6 AI cost and usage: by provider, model, task, latency, month by month, typed-in ledger separating billed from estimated, budget alerts | yes | yes (`test_costs_usage`) | no | real invoices to enter; WhatsApp, email and telephony costs only appear when someone types them in |
| 7 Stitch | partly | n/a | n/a | `docs/STITCH_PHASE3.md`: timeouts diagnosed (screens are created after the timeout); the supervisor screen was requested and not yet visible |
| 8 UI/UX audit | yes | full browser sweep and accessibility scans at several widths and all ten themes pass | n/a | human review of Unified Inbox by staff (UAT) |
| 9 PostgreSQL | tools, one real defect fixed | **yes, on a real PostgreSQL 16.2 (embedded, laptop):** 20 migrations, 0 drift, down and up, 347 tests passed, dev-data copy with all counts matching, 100-conversation load run | not on hospital hardware or Docker | **Blocked:** no Docker or hospital server. `docs/POSTGRESQL_MIGRATION.md` |
| 10 Load: 50, 100, 200 conversations with a separate worker | yes | yes: 0 failed messages, p95 1.2 to 1.6 s on SQLite, 0.98 s on PostgreSQL at 100 (`docs/LOAD_TEST_PHASE3.md`) | no | attachments, campaigns, webhook bursts at volume; PostgreSQL at 200 |
| 11 Enterprise AI: per-task provider, model, timeout, retries, fallbacks, external fallback off by default, tests, health, manual mode when AI is off | yes | yes (`test_ai_tasks`) | **local Ollama model tested** (synthetic only) | hospital authorisation before any external provider; speech tasks have no feature wired yet |
| 12 Email | yes (STARTTLS, SSL, local-only plain) | yes | no | **Blocked:** mailbox credentials. Test with an isolated mailbox first |
| 13 WhatsApp | yes | yes | no | **Blocked:** Meta account, test number, public HTTPS. Template creation and agent template sending are missing (see `docs/WHATSAPP_SETUP.md`) |
| 14 Telephony | design only | no | no | **Blocked:** PBX access, SIP details (`docs/TELEPHONY_INTEGRATION.md`) |
| 15 EHR | stand-in connector only | no | no | **Blocked:** supplier API specification (`docs/EHR_INTEGRATION_REQUIREMENTS.md`) |
| 16 Security and dependencies | yes | 34 direct-API security tests pass, 1 expected failure recorded as a finding | no | 9 open findings, two medium (`docs/SECURITY_ASSESSMENT.md`); npm audit 0 vulnerabilities (`docs/DEPENDENCY_AUDIT.md`) |
| 17 Deployment | compose files and runbook | not run | no | **Blocked:** a Docker server. `docs/PRODUCTION_RUNBOOK.md` |
| 18 Integration setup centre (status, test, last success and error, instructions) | yes | yes | no | credentials |
| 19 UAT checklist and defect log | yes | n/a | n/a | **Awaiting approval:** the hospital must run it and map its director and CEO titles to roles |

**Ready for a controlled pilot?** Only with simulated channels and synthetic or authorised-staff data, after UAT. **Ready for production?** No.

---

# Master directive: implementation matrix · updated 22 December 2026 (Phase 2)

**Phase 2 status comes first and overrides the older rows below it.** "Verified" means built on the server and in the screen,
covered by automated tests, and checked in a real browser against a throw-away test database. Nothing here is marked complete
because only a screen exists. All work is on branch `feature/master-directive`; nothing is merged, pushed or deployed.

| Phase 2 section | State | Evidence | Still open |
|---|---|---|---|
| 1 Administrator authority | **Verified** | `test_admin_authority.py` (12), browser `accounts.mjs`; migration 0011 | none |
| 3 Inbox filters, search, priorities, handover, notes | **Verified** | `test_inbox_filters.py`, `media.mjs` | none |
| 3 Attachments, voice notes, secure media | **Verified** | `test_media.py`, `media.mjs` (record, play, waveform, image, refused file type) | transcription needs a speech service (not connected) |
| 3 Quick replies with "/" and variables; drafts survive reload | **Verified** | `quick.mjs` | translation for agents needs a model |
| 3 AI conversation summary | Partial | existing summary and suggested replies | a stored, dated summary per conversation |
| 3 Real-time sync | Verified for the admin workspace | WebSocket held 20 clients, 4,000 events, none dropped (load test) | polling remains the fallback |
| 4 Patients: create, edit, tags, merge | **Verified** | `test_patients_tasks.py` | EHR link blocked on API specification |
| 5 Follow-up tasks | **Verified** | `test_patients_tasks.py`, `tasks.mjs` | none |
| 6 Newsletter Studio | **Verified in a test mailbox** | `test_newsletter_studio.py` (10), `studio.mjs`; migration 0014 | **No real sending**: no SMTP or provider credentials. Open and click tracking intentionally not built |
| 7 Workflow engine and editor | **Verified** | `test_workflows.py` (11), `workflows.mjs`; migration 0015 | live actions on patients stay simulated until channels are connected |
| 8 Workforce | **Verified** | `test_workforce.py` (7), `workforce.mjs`; migration 0016; routing follows the rota when switched on | none |
| 9 Data governance | **Verified**, no default retention periods | `test_governance.py` (8), `governance.mjs`; migration 0017 | **The hospital must set retention periods, legal bases and the second approver rule.** Clinical records are never touched |
| 10 Stitch completion | **Not achieved** | `docs/STITCH_PHASE2.md` | Four requests timed out and produced no screen; the rest were not attempted. Phase 2 screens were built from the existing design system |
| 11 BI audit | **Verified for the dashboard** | `test_bi_audit.py` (4), `bi.mjs`; department and date-range filters, AI versus staff first reply, KPI definitions in the API | Sentiment and Costs pages were reviewed, not re-engineered; "not measured" list kept honest |
| 12 Load and concurrency | **Verified** | `docs/LOAD_TEST_REPORT.md`; fault found and fixed | real AI latency, PostgreSQL run, 200-conversation run |
| 14 Final report | Delivered in the conversation | | |

## Phase 2 test results (22 December 2026)

| Check | Result |
|---|---|
| Backend tests | **288 passed** (full run, 51 s) |
| Type check | Clean |
| Browser, sequential, test database: flows (31 task flows), live, roles, widths, French, quality, workspace, routing, waiting list, email, AI, themes (264 views), wall display, page sweep (228 views, 0 problems) | Passed |
| Browser, new this phase: accounts, media, tasks, studio, workflows, workforce, governance, BI filters, quick replies and drafts, with axe accessibility scans | Passed |
| Browser: outbound | **Not passed in this run**: it needs the background worker, which the test server runs without. Not a code failure; not counted as verified now |
| Browser: attendance | Not re-run (consumes one past appointment per run) |
| Load, 50 conversations | See `docs/LOAD_TEST_REPORT.md` |
| Migrations 0011 to 0017 | Each rehearsed on a copy (upgrade, drift check, downgrade, upgrade), then applied to the development database after a backup |

Still dependent on outside parties: SMTP and mailbox, WhatsApp, SMS, AI provider and speech service, telephone system,
EHR, clinical wording for emergencies, retention rules, a PostgreSQL machine.

---

## Earlier matrix · 21 December 2026 (before Phase 2; rows marked Missing or Partial here may be done above)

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
