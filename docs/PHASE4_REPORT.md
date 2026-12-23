# Phase 4 completion report · 23 December 2026

Branch `feature/master-directive`. Nothing was merged to `main`, pushed, deployed or connected to any hospital service. No real patient was messaged; every provider is a simulator. Phase 4 authorisation was development and isolated testing only.

## 1. Five different statements, never mixed

| Statement | Where Phase 4 stands |
|---|---|
| **Code completion** | Done for sections 2 to 6, 8 (files), 9, 13. Open items are listed in section 6 below |
| **Simulated verification** | Done and recorded in section 3 |
| **Real integration verification** | **None.** No e-mail server, WhatsApp account, SMS gateway, telephony, speech service, external AI or hospital system was contacted. A local AI model (qwen2.5:1.5b) answered synthetic questions |
| **Pilot readiness** | The code supports a controlled pilot (pilot mode, approvals, sessions). The pilot cannot start until the hospital supplies the items in `HOSPITAL_DECISIONS_CHECKLIST.md` and IT runs `PILOT_GUIDE.md` |
| **Production readiness** | **Not ready.** Docker images were never built on this machine, no real channel was tested, the AI safety screen is not validated clinically, and the hospital has not approved anything |

## 2. What was built

1. **Two-person approval for bulk messages** (campaigns, newsletters, WhatsApp broadcasts, and workflows that message patients): submit, review, approve, schedule; the author and the last editor cannot review or approve; any edit of audience, content, channel or variables cancels earlier approvals; rejection needs a comment; history is kept; enforced by the server and re-checked by the worker at send time. Approver roles are a setting (Super Administrator only); Administrative Director and Deputy Administrative Director exist as proposed roles. Routine automated reminders are exempt. Evidence: `PHASE4_TEST_EVIDENCE.md`.
2. **Session revocation**: server-side sessions, 15-minute access tokens, rotating refresh cookie with reuse detection, logout and logout-everywhere, administrator force sign-out, automatic revocation on deactivation, reset, role or password change, one-time WebSocket tickets, login throttling stored in the database.
3. **Security findings SEC-01 to SEC-08 remediated**, SEC-09 accepted: register in `SECURITY_ASSESSMENT.md` (including the independent review table).
4. **WhatsApp templates**: 18 EN/FR starter drafts, versions, wording approval, validation, status synchronisation design, 24-hour window rule, template sending from the Inbox. Guide: `WHATSAPP_TEMPLATES.md`.
5. **AI benchmark** and architecture: `AI_BENCHMARK.md`.
6. **Deployment**: `docker-compose.prod.yml` (db, backend, worker, ai, backup, web), `.env.production.example`, `DEPLOYMENT_SPEC_FINAL.md`.
7. **Extended load tests**: `LOAD_TEST_PHASE4.md`.
8. **Frontend**: default theme MICEI Blue, approval panel, approval policy, active sessions, template screens, pilot banner: `UI_UX_ASSESSMENT_PHASE4.md`.
9. **Pilot mode**: allow-lists for phones and e-mail addresses, banner, enforced on WhatsApp, SMS, bulk sending and staff e-mail. `PILOT_GUIDE.md` also holds the onboarding by role (the user onboarding guide).
10. **Documents**: `ADMIN_CONFIGURATION_GUIDE.md`, `HOSPITAL_DECISIONS_CHECKLIST.md`, `EXTERNAL_INTEGRATION_REQUIREMENTS.md`, updated `MASTER_DIRECTIVE_MATRIX.md`.

## 3. Verification results (exact)

| Check | Result |
|---|---|
| Backend tests, SQLite, final code | **433 passed**, 0 failed, 0 xfailed (126 s) |
| Backend tests, PostgreSQL 16.2 (embedded), fresh database, final code | **433 passed**, 0 failed (137 s) |
| Migrations on a fresh PostgreSQL database, 0001 to 0024 | clean; drift check 0 differences; downgrade to 0020 and upgrade again clean; same on SQLite copies of the development database (integrity ok) |
| Type check (`tsc --noEmit`), production build | clean; build succeeds |
| Browser regression, isolated runner, 29 scripts | One full run: **27 of 29 passed**. The two failures (`flows` call step, `quick` slash menu) were timing waits that fixed sleeps did not cover under load; both now wait for their element and **pass when rerun** (`flows` and `quick` together: 4 checks, 0 failed). An earlier full run failed 8 scripts because the runner reused a 15-minute token for an hour; the test server now allows 4-hour tokens (production stays at 15 minutes). **One uninterrupted all-green run on the final commit was not done**; the two reruns above were separate |
| Dependency audit | `npm audit`: 0 vulnerabilities. `pip-audit` on `requirements.lock`: 1 finding, Pillow 13.0.0 CVE-2026-137940, no upstream fix |
| Load, standard 50 / 100 / 200 conversations | 0 failures at each; see `LOAD_TEST_PHASE4.md` |
| Load, extended scenarios 50 / 100 / 200 phones | 0 refused webhooks, duplicates created 0 rows, 0 server errors |
| AI benchmark | `AI_BENCHMARK.md`; **held-out intent 25.8%, sentiment 44.4%, safety screen 71.4%** |
| Accessibility | Existing axe-based scripts (`widths`, `themes`, `sweep`) pass; no new manual screen-reader test |

Not executed: Docker image builds and `docker compose up`, a restore rehearsal from `deploy/backup.sh`, database restart under load, PostgreSQL under the extended load scenarios, a gemma4:12b benchmark (three attempts did not finish), any real-provider test.

## 4. Defects found and fixed during Phase 4 (selection)

- PostgreSQL enforces a foreign key that SQLite ignores: deleting a WhatsApp template draft failed on PostgreSQL only. Fixed (versions flushed first); the PostgreSQL run caught it.
- SQLite connection pool (5 + 10) failed under 200 simultaneous conversations (about 90 failures). Phase 3 code shows the same failures on the same day, so this predates Phase 4. Pool enlarged.
- The first version of the request limit used a middleware that made the 100-conversation load run fail; rewritten.
- Bulk SMS sending would have crashed on a missing method; staff e-mail bypassed pilot mode; the last editor of a draft could approve it; a broadcast could be approved on a paused template. All fixed with tests.
- Intent rule for "available" sent "free parking available?" to appointment booking; narrowed.
- Emergency, clinical and injection patterns: boundary, normalisation and coverage defects fixed (`SECURITY_ASSESSMENT.md`).

## 5. Honest limits

- The keyword safety screen is a safety net, not a clinical tool. Published "100%" figures came from the tuning set and are retracted; only held-out numbers count and the held-out set is small.
- Template variables are not yet sent to Meta for broadcasts and reminders. Several Meta rules are unverified until a real account exists.
- Simulated delivery is never shown as delivered to a real person.
- Load numbers come from a shared development laptop.

## 6. Open items (code)

Workflow publication rule can be gamed by alternating editors; WhatsApp template send needs a unique idempotency index and (name, language) uniqueness; template sync can revert an edited rejected draft; cancellation is not an approval event; the Dockerfile installs `requirements.txt` rather than the lock file; the worker has no SIGTERM handler; buttons are not yet hidden by permission on the marketing pages; no two-person rule on template wording; names reach an external model unmasked in the sentiment path (external AI is off); the chatbot ignores the per-task model setting.

## 7. Decisions needed from the hospital

See `HOSPITAL_DECISIONS_CHECKLIST.md` (approver roles, pilot team, logo and brand blue, retention, external AI authorisation, every external credential) and `EXTERNAL_INTEGRATION_REQUIREMENTS.md`.

## 8. Release candidate

The commit named in the final message of this phase (see `git log`). It is a local commit on `feature/master-directive`; merging, pushing and deploying each need separate approval.
