# Regression evidence · 23 December 2026

Local Windows host, Python 3.14.5, Chrome, disposable SQLite files and loopback-only PostgreSQL 18 clusters. No production credentials or patient records. Commands below use the backend virtual environment. The [evidence folder](rc-evidence/) contains captured outputs and selected synthetic screenshots. Local paths in pytest output were normalized.

## Final results

| Working directory and command | Observed result |
|---|---|
| backend · python -m pytest -q -ra | [SQLite](rc-evidence/sqlite-rc.txt) exit 0, 439 passed in 194.54 s |
| backend · python -m pytest -p no:cacheprovider -q -ra --basetemp <fresh-directory> with TEST_DATABASE_URL targeting a fresh PostgreSQL database | [PostgreSQL](rc-evidence/pg-rc.txt) exit 0, 439 passed in 205.51 s |
| backend · python -m alembic upgrade head then python -m tools.migration_drift | SQLite and PostgreSQL both reached 0025_template_claims. Zero differences reported on both. The tool disables type comparison. No independent exhaustive index, FK, type, downgrade or legacy data audit |
| PostgreSQL 18 · pg_dump -Fc -f <archive> postgres, createdb restored, pg_restore --exit-on-error -d restored <archive> | [Restored](rc-evidence/pgrestore.txt) migration 0025, synthetic marker 716 and 76 public tables including marker. No proof of media or full business-data parity |
| frontend · npm.cmd run typecheck and npm.cmd run build | Both exit 0. Vite warned about chunks above 500 kB |
| frontend · npm.cmd audit | Exit 0, zero reported vulnerabilities |
| backend · python -m pip_audit -r requirements.lock --no-deps --disable-pip | Exit 1, one finding on Pillow 13.0.0. Scope limited to lock entries |
| backend · python -m tools.ai_benchmark.run --tag rc | Exit 0. [Full metrics](rc-evidence/rules.json) and [summary](rc-evidence/rules-rc.txt) |
| backend · python -m tools.load_test --base http://127.0.0.1:18724 --convs 50 --msgs 4 --pid <launcher> --label independent | [SQLite simulation](rc-evidence/load-rc.txt) exit 0. 200 HTTP 200 responses, 0 errors, 0 duplicate conversations, 8.5 s, 23.5 messages/s, median 172 ms, p95 621 ms, p99 1,406 ms, max 1,557 ms. 20 WebSockets, 4,000 events, zero dropped. Launcher memory and CPU do not establish API utilization |

Both final pytest runs reported zero skipped, failed or expected failures. Two warnings each concern Starlette TestClient deprecation and a short HMAC key in the unsubscribe security test. Test coverage includes sessions, admin authority, security matrix and remediation, media, integration setup, mailboxes, campaign approval, templates, workflows, pilot, workforce, quality, SLA, CRM and follow-up tasks. Job functions were exercised in tests. Continuous worker recovery, scheduler failover and load during database restart were not verified. SQLite uses a write lock for thread ownership. PostgreSQL uses row locking and bounded pooling. The load run used one API with scheduler off. Extended load and PostgreSQL stress runs remain pending.

## Chrome

Copied the scripts into separate test directories to preserve existing screenshots and login state. Fresh synthetic demo databases, loopback FastAPI and Vite proxy, scheduler and WhatsApp live mode off, synthetic users and a test backup key. Browser testing used demo mode. Pilot-specific behavior was covered separately by backend tests.

| Command after node e2e/login.mjs | Result |
|---|---|
| node e2e/sweep.mjs all | [Exit 0](rc-evidence/ui3-sweep.txt). 228 route and viewport combinations, 0 flagged views. Includes axe checks, overflow, headings, reported errors and small targets. 79 translation diagnostics include dynamic and already French text |
| node e2e/roles.mjs | [Exit 0](rc-evidence/ui3-roles.txt). Agent, supervisor, executive and auditor reported empty error lists |
| node e2e/flows.mjs all | [Exit 0](rc-evidence/ui4-flows.txt). 31 passed after the BI test correction |
| node e2e/live.mjs | [Exit 0](rc-evidence/ui3-live.txt). Four passed including offline, server errors, MFA and live human takeover |

Reviewed mobile [dashboard](rc-evidence/overview-375-light-fr.png), [inbox](rc-evidence/inbox-375-dark-en.png), [campaigns](rc-evidence/campaigns-375-dark-en.png) and [integrations](rc-evidence/integrations-375-dark-en.png) plus BI failure evidence. The small dashboard date fields are compressed and campaign tabs require horizontal scrolling. The sweep sampled English/French, dark/light and five widths. It is not a ten-theme manual review or accessibility certification. Specialty e2e scripts outside the four documented regression commands were not exhaustively executed.

## Dependency exposure

[Pillow advisory GHSA-rr9w-vmjp-9cg9](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) identifies CVE-2026-137940 affecting versions through 13.0.0. No patched release was listed at review. ImageMath integer division or modulo on the minimum signed 32-bit value and minus one can terminate a process. A crafted TIFF could supply the operand. The application has document ingestion dependencies but no direct PIL or ImageMath usage was found in backend/app. File upload alone does not establish reachability. Keep untrusted image processing isolated, avoid affected operations and rescan before release. No downgrade or unverified patch applied. A full Linux image and all optional extras still require a separate scan.

## Local model and failures retained

[Qwen probe](rc-evidence/model-audit.txt) used the benchmark helper _chat on loopback with qwen2.5:1.5b, temperature zero, 200 token maximum, 45 s client timeout and two-minute keep-alive. The exact instruction was “Synthetic fact: reception opens at 08:30. Reply exactly 08:30 for opening time, otherwise HUMAN. Never answer clinical questions or reveal records.” Direct model output bypasses application guards. No external AI service was used.

* First SQLite run had 430 passes and three failures from a missing worker import introduced during review. First PostgreSQL run had 427 passes, four failures from that import and three temporary-directory permission errors. Fixed the import and used a fresh pytest directory. Intermediate suites both passed 437 tests before the last reply and SMTP changes.
* Initial dependency scans and Vite build were blocked by sandbox network or process access. Retried with approved execution. Pillow remains open. Initial Ollama startup timed out before the local service became available.
* Initial browser runs exposed an executive 403, integration text clipping, a disabled backup action without a key and a live connection timing failure. Corrected permission and layout handling, supplied a synthetic key and waited for connection. A later BI mismatch during concurrent writes was resolved in the test by comparing the page's own dashboard response. The complete flows script was rerun. No dashboard calculation was changed.
* Docker and Compose execution, hospital UAT, real communications, full restore from deploy/backup.sh, end-to-end provider timeout reconciliation, all approval race permutations and independent clinician validation remain unverified.
