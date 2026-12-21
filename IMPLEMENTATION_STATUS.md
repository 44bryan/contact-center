# Implementation status · 21 December 2026

## Master directive pass, 21 December 2026 (branch `feature/master-directive`)

Ten themes (and High Contrast) with saved personal choice and a hospital default; wall display; morning briefing;
delivery receipts reach broadcast figures. Run `alembic upgrade head` (now 0010). Details, the full matrix of what is
still missing and the test results: [docs/MASTER_DIRECTIVE_MATRIX.md](docs/MASTER_DIRECTIVE_MATRIX.md).
Backend 212 passed; every browser suite passed. Still not production ready (see docs/READINESS_REPORT.md).

## Stabilisation, 21 December 2026

Current state, test results and open items: [docs/READINESS_REPORT.md](docs/READINESS_REPORT.md). Backend 208 passed;
31 of 31 browser flows. Not production ready. Sections further down are the history of each phase; the module tracker
under "v0.2.0" is out of date.

Master prompt work is on branch `feature/agent-workspace`. Local demonstration only: synthetic data, mock AI, simulated channels.

## Latest: communication, routing, AI management, deployment files

| Item | Status |
|---|---|
| Shared mailboxes by department, inbox and folders, threading, assignment, category, tags, search | **Tested** |
| Drafts with autosave, scheduled sending, CC/BCC (staff and patients only), light formatting sent as safe HTML | **Tested**, sending **Simulated** |
| Attachments (PDF, PNG, JPG, DOCX, TXT; 5 MB; type checked). Not scanned for viruses | **Tested** |
| Retry, bounce reading, figures (volume, unanswered, reply time). No open or click tracking | **Tested** |
| Incoming mail over IMAP | **Tested with a stand-in only**; never run against a mail server |
| Microsoft Graph connector; AI email drafting; approval of outgoing email | Not Started |
| Routing by department, language, skill, priority and workload; reassignment; supervisor notice | **Tested**; off by default |
| Opening hours and out-of-hours notice | **Tested**; off by default, hours and wording need hospital approval |
| SLA alerts to supervisors | Implemented earlier, **Tested** |
| AI limits (requests, tokens, budget stop, replies per conversation) with daily alert | **Tested** |
| Summaries and reply drafts for staff, never sent automatically | **Tested** with the mock (rules and documents). Outside-model path tested with a stand-in, off unless authorised |
| Staff ratings of AI replies and governance report | **Tested** |
| Offline evaluation set of questions with expected answers | Not Started |
| Production compose, HTTPS proxy, backup and monitoring scripts, DEPLOYMENT.md, INTEGRATIONS.md | **Written, not run** (no Docker here) |
| Redis | Not used by the application; one instance only |

Database: migrations up to `0009_ai_feedback` (run `alembic upgrade head`), rehearsed on a copy of the development
database with no rows lost. A production-mode start from an empty SQLite database succeeded.

Checks: backend 201 passed; type check and build passed; all 31 browser flows passed (`backups` on a rerun, after the
test script had omitted its key); 228 page views without layout or accessibility errors; role, live, email, routing and
AI browser checks passed. PostgreSQL, Docker, Nginx and every external provider remain untested.

## Phase 4: appointments and patient engagement (partly done)

| Item | Status |
|---|---|
| Record attended / did not attend, with 30-day no-show rate | **Tested** |
| Waiting list with next free place; booking staff alerted when a place is freed by a cancellation | **Tested** (no automatic patient message) |
| Reminders and surveys | Implemented earlier, **Simulated** |
| Follow-up and referral messages, specialist calendars | Not Started |
| Records connector layer (named operations, read retries, no write retries, circuit breaker) | **Tested** |
| Mock records connector `EHR_CONNECTOR=mock_ehr`, refused in production; outage hands the patient to staff | **Tested**, **Simulated** |
| Real EHR connector | **Blocked** (supplier documents and access) |

Database: migration `0005_waiting_list` (run `alembic upgrade head`). Checks: backend 192 passed; 31 of 31 browser flows;
`e2e/waiting.mjs`, `e2e/attendance.mjs` and role checks passed.

## Phase 3: conversation management (partly done)

| Item | Status |
|---|---|
| Automatic assignment (available, least busy, department, per-agent limit); queue picked up by the worker | **Tested**; off by default |
| Routing settings screen; supervisor team workload panel | **Tested** |
| Fixed: a patient writing "agent" (as the greeting instructs) was not passed to staff | **Tested** (English and French) |
| Assignment, priority, summaries, suggested replies, internal notes, SLA targets, quality reviews | Implemented earlier |
| Skill-based routing, reassignment, out-of-hours rules | **Tested** (see above) |
| Patient follow-up tasks | Not Started |

Checks: backend 191 passed; 31 of 31 browser flows; 228 page views without errors; role checks and
`e2e/routing.mjs` passed.

## Phase 2: communication and marketing (partly done)

| Item | Status |
|---|---|
| Campaign, newsletter and broadcast sending by the background worker | **Tested**, **Simulated** |
| Only opted-in people; consent checked again when sending; audience by language | **Tested** |
| Email address and consent on the patient record; unsubscribe link with confirmation page | **Tested** |
| Retry with back-off, cancel while sending, one message per person | **Tested** (retry button not exercised in a browser) |
| Delivery numbers per item (simulated, sent, failed, skipped) | **Tested** |
| Real email, SMS or WhatsApp delivery | **Blocked** (credentials); off unless `OUTBOUND_BULK_ENABLED=true` |
| Open and click tracking, delivery receipts | Not Started |
| Email composer to one patient, templates (EN/FR), personal signatures, sent list | **Tested**, **Simulated** |
| Shared mailbox, threading, attachments | See above; a real mailbox is still needed |
| Segmentation beyond language and tag; second-person approval rule | Not Started (approval rule needs a hospital decision) |
| Communication analytics page | Email figures only |

Database: migration `0004_outbound` (two columns on `contacts`, new `deliveries` table). **Run `alembic upgrade head`
before restarting an existing installation**; start-up alone does not add columns.
Access change: marketing items need `campaigns.view`/`campaigns.manage` or `settings.manage` (was also `dashboard.view`);
recipient names need `contacts.view` or `settings.manage`.

Checks: backend 178 passed; build passed; 228 page views without errors; 30 of 31 flows, the remaining `campaigns` flow
passed after adding the now-required message; `e2e/outbound.mjs` and role checks passed.

## Phase 1: security and stabilisation

| Item | Status |
|---|---|
| Two-step secrets encrypted with their own key; migration `0003_mfa_secret`; rotation and reset commands | **Tested** (SQLite only) |
| Password change or reset ends existing sessions | **Tested** |
| Every endpoint except the public ones requires sign-in (automated test) | **Tested** |
| Notification task flow creates its own test alert | **Tested** |
| Server-side sign-out list, shared rate limiting | Not Started |
| Migration on PostgreSQL | Blocked (not installed here) |

Full browser run: 28 of 31; `users`, `calls` and `agents` failed with pages still loading and passed when rerun alone
(intermittent, cause not established).

## Earlier checkpoint: human agent workspace

| Item | Status |
|---|---|
| Assign, transfer, return to queue; notification to the new owner | **Tested** |
| Priority and department on a conversation | **Tested** |
| Handover summary built from the record (no AI model) | **Tested** |
| Suggested replies from published documents, edited by staff before sending (no AI model) | **Tested** |
| AI-written summaries and replies | Not Started (needs a real AI provider) |
| Attachments, archiving, reopening | Not Started |

No database migration: the columns already existed. New endpoints: `GET /assignees`, `POST /conversations/{id}/route`, `GET /conversations/{id}/assist`.
An agent can route only unowned conversations or their own; `sla.supervise` can route any.

Checks: backend 171 passed; type check and build passed; `e2e/workspace.mjs`, `live.mjs` and role checks passed;
30 of 31 flows (`notifications` had no alert to open).

## Next, in order (none needs outside credentials)

1. Patient follow-up tasks and appointment/referral messages.
2. Evaluation set for AI answers.
3. Segmentation for bulk messages.

Cannot be verified on this machine: Docker, PostgreSQL, Redis (not installed).

---

## Earlier record (16 December 2026)

Local demonstration only. The backend suite passed 133 tests with one Starlette TestClient dependency warning. TypeScript and the Vite production build passed. The Chrome checks covered 22 staff routes, synthetic agent messaging, booking and rescheduling. See [test evidence](UI_UX_TEST_REPORT.md), [frontend changes](FRONTEND_CHANGELOG.md) and [release blockers](KNOWN_ISSUES.md). No live integrations or production deployment were verified.

## Original delivery record · historical

The following checkpoint predates local installation and testing. The December results above supersede its test counts, frontend checks and missing rescheduling control.

## Implementation status — v0.2.0 (checkpoint 2)

Statuses: **Not Started · In Progress · Implemented · Tested · Blocked**.
A module is never "Implemented" just because a screen exists, and never "Tested" unless its tests
were actually executed. Nothing below is marked "Implemented" yet, because the API and UI layers
have not been run end to end.

## What was and was not verified at delivery

| Check | Result |
|---|---|
| `tests/test_core.py` + `tests/test_core_v2.py` — 107 unit tests of the framework-free core | **Executed: 107 passed** |
| Python syntax compile of every backend file; static undefined-name check (pyright) | **Executed: clean** |
| Frontend: syntax check of every `.ts/.tsx/.js` file (esbuild) and loose type check (tsc with stub types) | **Executed: clean** |
| `tests/test_api.py` — 20 API integration tests | **Written, NOT executed** (FastAPI and SQLAlchemy could not be installed in the build sandbox) |
| Starting the API, `docker compose up`, `npm install`, `vite build`, any browser testing | **NOT executed** (no package registry or container access in the build sandbox) |
| Any real cloud model, WhatsApp, SMS, SMTP, EHR or PBX call | **NOT executed** (no credentials; by design) |

**Consequence:** the decision logic (orchestrator, guardrails, retrieval, rescheduling, reminders
selection, TOTP, report maths and exports, backup encryption, speech formatting, WhatsApp parsing)
is tested. The API, database and UI code is carefully written and statically checked but has never
been run — expect to fix first-run defects. First action after unzipping:

```bash
cd backend && pip install -r requirements.txt && pytest
```

Record the result in this file.

## Module tracker

| # | Module | Status | Built | Missing / blocked |
|---|---|---|---|---|
| — | AI orchestration engine (§31–33) | **Tested** | 19-step pipeline; EN/FR; intent routing; booking, rescheduling, cancellation, complaint, identity and survey flows; confirm-then-verify; clarify-then-escalate; graceful degradation | LLM intent fallback, LLM-driven tool selection, summarisation, evaluation dashboard |
| 20/21 | Guardrails, AI safety, governance | **Tested** (core) / In Progress | Emergency, clinical and injection screening; indirect-injection stripping; output validation; redaction; AI disclosure; kill switch; prompt versions; audited provider switch | Clinical sign-off; incident register; model-change approval workflow; malware scanning; secret rotation |
| 5 | RAG & knowledge base | **In Progress** | Ingestion (PDF, DOCX, XLSX, PPTX, CSV, TXT, MD), chunking, hybrid search, confidence, citations, approval workflow with four-eyes rule, versions, duplicate detection, expiry, access levels, retrieval testing (core **Tested**) | Provider embeddings + pgvector (currently local lexical embedder, JSON storage); OCR; reranker; website ingestion; KB analytics |
| 4 | AI model & cloud providers | **In Progress** | Adapter interface with capability flags; mock (tested); Anthropic, OpenAI/Ollama/compatible, Azure OpenAI, Bedrock, Google adapters; config UI; connection test; unit prices | Adapters never called live; per-operation model selection; provider speech/embeddings; managed RAG/guardrail services; automatic fallback (deliberately absent) |
| 3 | AI Agent Studio | **In Progress** | 6 agents; editable instructions, tool allow-list, model, temperature, active flag; version history; playground with trace | Department-specific agents; per-agent knowledge bases/schedules/analytics; create agents in UI |
| 2 / 12 | Inbox & agent workspace | **In Progress** | Unified list, filters, search, thread, AI↔human lock, takeover/release/resolve, notes, unread, delivery status, realtime + polling, availability | Tags, saved replies, attachments, suggested replies, summaries, transfers, archiving |
| 6 | WhatsApp Business | **In Progress** | Official Cloud API: verification, signatures, de-duplication, parsing, status updates, text + template send, 24 h window, STOP/START opt-out, simulator (parsing/signatures **Tested**) | Media, voice notes, interactive send, template management UI. **Blocked** on Meta credentials for a live test |
| 7 | Appointments | **In Progress** | Slots, atomic capacity, idempotent booking, AI + staff booking, rescheduling (AI + API), cancellation, reminders | Calendar view, waiting list, no-show tracking, specialist schedules, reschedule button in the UI |
| 15 | Communication automation | **In Progress** | Idempotent reminders (selection logic **Tested**), survey on resolve, complaint status notifications, opt-out enforcement, run history, scheduler thread + standalone worker | Workflow builder, campaigns, follow-ups, approvals, n8n hook |
| 16 | Website chat & portal | **In Progress** | Public API with consent + rate limits (limiter **Tested**), embeddable widget (EN/FR), test page, on/off switch, human takeover | Authenticated patient portal (**Not Started**) |
| 11 | AI voice contact centre | **In Progress** (simulator only) | Speech interfaces, mocks, speech formatting (**Tested**), DTMF, call records, simulated transfer, simulator UI | Live Asterisk bridge, real STT/TTS, barge-in, recording, queues. **Blocked** on Asterisk version and SIP access (docs/VOICE.md) |
| 17 | Reporting & BI | **In Progress** | Daily/weekly/monthly/annual report; CSV, Excel, PDF export (maths + exports **Tested**); satisfaction summary | Agent productivity, call metrics, SLA compliance, scheduled e-mail distribution |
| 18 | Cost & FinOps | **In Progress** | Per-request cost estimates, summary, simulator, monthly budget + alert + naive forecast, USD/FCFA (maths **Tested**) | Actual billing import, WhatsApp/voice metering, alert notifications |
| 14 | Complaints & feedback | **In Progress** | Auto ticket from AI, SLA due date, history, resolution required, patient status notification, 1–5 survey capture | Attachments, analytics, department routing |
| 13 | Escalation & routing | **In Progress** | All listed triggers except billing disputes; priorities; queue; hand-over vs notify-only | Configurable policies UI, skill/round-robin routing, supervisor escalation |
| 9 | Patient & contact management | **In Progress** | Directory, language, consent status (web consent, STOP/START), OTP verification with expiry/lockout/rate limit (logic **Tested**), SMS gateway adapter | Guardian access, restrictions, de-duplication; SMS adapter never called live |
| 10 | Services & pricing | **In Progress** | Catalogue, categories, fixed/estimate/assessment, effective dates, approval, AI quotes approved prices only | Insurance catalogue, bulk import |
| 1 | Executive dashboard | **In Progress** | Computed KPIs with formulas, filters, charts, CSV export, synthetic-data warning | Call metrics, handling time, drill-down, comparisons |
| 19 | Users & access control | **In Progress** | 14 roles, 23 server-enforced permissions, scrypt, password policy, lockout, TOTP two-step sign-in (**Tested** core), login audit | Custom-role editor UI, LDAP/SSO, department scoping |
| 23 | Backup & recovery | **In Progress** | Encrypted logical backup, checksum + decrypt verification (crypto **Tested**), restore script, records | Scheduling, off-site copy, retention; restore never rehearsed |
| 22 / 24 | Health & settings | **In Progress** | Liveness/readiness, component status with honest labels, settings UI | Metrics stack, alerting, branding, maintenance mode |
| 8 | EHR / database integration | **Not Started** (interface only) | `HospitalBackend` protocol, typed tool registry, local adapter, in-memory mock | EHR adapter, FHIR/HL7, sync, circuit breakers. **Blocked** on MICEI EHR API specifications |

## Other gaps against the master prompt

- Redis, MinIO/S3 and a queue are not wired; the scheduler, WebSocket hub and rate limiter are in-process (run one API replica).
- 28 of the ~45 listed tables exist. Alembic has only a baseline migration (creates the schema from the models).
- shadcn/ui is approximated by local primitives. French UI covers navigation and common labels; all patient-facing texts and the chat widget are fully bilingual.
- No lock files, Terraform, executed CI, load/security/browser tests, SRS/FRD/UAT documents.
- E-mail: SMTP adapter exists but nothing sends e-mail yet. MFA secrets are stored unencrypted in the database (encrypted in backups).

## Missing credentials / external dependencies

| Needed for | What |
|---|---|
| Real AI answers | One provider account (AWS Bedrock proposed) with a model enabled in an approved region |
| Live WhatsApp | Meta app secret, permanent token, phone-number ID, verify token, public HTTPS URL, approved reminder template |
| Verification codes outside demo | An SMS gateway (URL + token) and each patient's registered number |
| EHR adapter | MICEI EHR API documentation and a test environment |
| Voice | Asterisk/Issabel version, SIP access, a test line, a speech provider |
| Clinical safety | Clinician-approved emergency rules, message and escalation protocol |

## Recommended next steps

1. Install, run `pytest`, start the stack, click through every page; fix first-run defects; commit lock files.
2. Connect one real model provider in sandbox; review answers with contact-centre staff.
3. Load approved MICEI knowledge and prices; clinical review of safety rules.
4. WhatsApp sandbox with a Meta test number; create the reminder template.
5. Collect the PBX facts in docs/VOICE.md; obtain EHR specifications.
6. Move in-process pieces to Redis + worker before scaling out.
