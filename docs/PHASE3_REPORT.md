# Phase 3 report: integration, quality and production readiness (22 December 2026)

Branch `feature/master-directive`. Nothing merged, pushed or deployed. Detailed documents are linked at the end. **Code completion is not operational readiness**: no real provider (WhatsApp, email, SMS, telephone, records system) has been tested.

## 1. Results of this phase
| Area | Result |
|---|---|
| Backend tests | 347 passed, 1 expected failure (security finding SEC-01), on SQLite and on real PostgreSQL 16.2 |
| Browser regression (isolated runner: fresh database, API, separate worker) | 29 of 29 checks pass (one full run of 29 had one failing check, a test that chose a random date; fixed and re-run alone) |
| Type check, production build | clean; `npm audit` 0 vulnerabilities (vite 6.4.6, react-router-dom 7.18.8) |
| Load (simulated) | 50, 100, 200 conversations: 0 failed messages; PostgreSQL at 100: 0 failed, p95 0.98 s |
| Local AI model (Ollama gemma4:12b, synthetic prompts only) | works through the app's provider code; 3 of 3 correct labels; 13 to 38 s per call on this laptop; a cold start took 131 s; thinking mode made calls 4 times slower, so a `reasoning_effort` option was added |

## 2. Defects found and fixed this phase
| Id | Defect | Fix |
|---|---|---|
| D1 | Supervisor task summary used SQLite-only `iif()`; "by person" list empty on PostgreSQL | portable `CASE` |
| D2 | A failure after a webhook's duplicate marker was saved made the provider's retry look like a duplicate, so the patient's message could be lost | marker removed on failure; test added |
| D3 | Newsletter and campaign emails ignored `SMTP_SECURITY` (always STARTTLS) | one shared connection function |
| D4 | Sentiment batch borrowed the default AI provider and could wait out a timeout for every conversation (found when the full suite stalled) | a provider is used only if chosen for the task, and the first failure switches the batch to rules |
| D5 | Sentiment labelled conversations by how they ended, not by wording | rewritten to read the patient's words |
| D6 | Workforce browser test chose a random date and passed only by luck | uses today |
| D7 | QA browser flow depended on another test's data and on one person evaluating their own reply | creates its own data with a second user |
| D8 | npm audit: vite critical (dev server), react-router high | upgraded, tested |

## 3. Open defects and gaps (not fixed)
- **SEC-01 (medium):** one person with `settings.manage` can create, approve and schedule a campaign or broadcast. Needs a hospital decision on two-person approval. **SEC-02 (medium):** a single sign-in token cannot be revoked (8 hours). Seven low findings. See `SECURITY_ASSESSMENT.md`.
- **WhatsApp:** no code creates message templates or syncs them from Meta, and agents cannot send a template from the inbox, so outside the 24-hour window live replies get a refusal. Staff cannot send files over live WhatsApp. (`WHATSAPP_SETUP.md`)
- **Speech to text** uses `STT_API_URL` directly, not the per-task routing; no text-to-speech feature exists.
- **Appointments** have no "confirmed" status. **No** `List-Unsubscribe` header, SPF or DKIM handling in code (a DNS task for the hospital).
- **No** roles named for the Administrative Director, Deputy or CEO; the hospital must map them.
- Backend dependencies are version ranges with no lock file (SEC-08).
- Stitch supervisor dashboard: requested, timed out, not visible (`STITCH_PHASE3.md`).
- Not load tested: attachments at volume, email campaigns at volume, webhook bursts, queue backlog, connection counts, 200 on PostgreSQL.

## 4. UI/UX assessment
The browser sweep and accessibility scans run at desktop, tablet and phone widths and all ten themes without violations or page errors. Phase 3 added: AI task panel, cost and usage panels, setup-centre test results, sentiment panels (all with French text). Unified Inbox received no redesign: it passes the checks, and a redesign without staff feedback would risk breaking a working screen. What automation cannot judge (whether agents find the inbox fast enough) belongs to UAT (`UAT_CHECKLIST.md`).

## 5. AI integration report
Each AI job has its own provider, model, time limit (1 to 120 s), retries (0 to 3), up to three fallbacks, a switch, a confidence threshold, a test button and a health stamp. Fallbacks outside this network are off unless allowed. If AI is off or down, conversations go to staff and the contact centre works manually (tested). Cost and usage by provider, model and task are reported, with budgets and alerts; billed amounts are only what someone types in. Patient text goes only to providers an administrator has configured; none is configured to an outside service. Tested for real: the local Ollama model only, with synthetic text.

## 6. External items still required (none can be done in code)
SMTP and IMAP mailbox credentials; Meta WhatsApp Business account, test phone number, public HTTPS address and approved templates; SMS gateway details; Issabel/Asterisk access, SIP and network details; speech-to-text and text-to-speech provider choice and credentials; hospital authorisation for any external AI provider; EHR API specification and a test environment; hospital decisions on retention periods, two-person approval and role names; clinical approval of out-of-hours and emergency wording; a Docker server or PostgreSQL host; TLS certificates; backup storage and an alert contact.

## 7. Readiness assessment
| Level | Verdict |
|---|---|
| Implemented | Yes for everything in the directive except telephony adapter, real EHR link, WhatsApp template sending |
| Tested with simulated providers | Yes (tests, browser checks, load) |
| Tested with real providers | Only a local AI model, synthetic text |
| Awaiting hospital approval | Retention periods, approval rules, role mapping, AI provider use, wording |
| Blocked by outside dependency | Everything in section 6 |
| **Ready for a controlled pilot** | **Yes, with conditions:** simulated or isolated test channels only, synthetic or staff-only data, UAT run first, SEC-01 decided |
| **Ready for production** | **No** |

## Documents
`MASTER_DIRECTIVE_MATRIX.md` · `SECURITY_ASSESSMENT.md` · `DEPENDENCY_AUDIT.md` · `POSTGRESQL_MIGRATION.md` · `LOAD_TEST_PHASE3.md` · `STITCH_PHASE3.md` · `PRODUCTION_RUNBOOK.md` · `WHATSAPP_SETUP.md` · `EMAIL_SETUP.md` · `TELEPHONY_INTEGRATION.md` · `EHR_INTEGRATION_REQUIREMENTS.md` · `UAT_CHECKLIST.md` and `uat/DEFECT_LOG.csv`.
