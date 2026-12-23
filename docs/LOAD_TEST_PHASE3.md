# Load test, Phase 3

**All simulated.** Mock AI provider, simulated WhatsApp, synthetic contacts, a throw-away SQLite database, one API process and a separate worker process on one Windows laptop with little memory. Nothing here says how a real provider, PostgreSQL or the hospital's server will behave. Command: `bash scripts/loadrun.sh <label> <conversations> [messages]`.

| Conversations | Messages | Failed | Duration | Messages/s | Median | 95th percentile | Slowest | Server CPU s | Memory MB (before to after) | Duplicate conversations | Waiting for staff |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 50 | 200 | 0 | 11.9 s | 16.8 | 609 ms | 1.6 s | 2.7 s | 7.8 | 128 to 157 | 0 | 34 |
| 100 | 400 | 0 | 15.7 s | 25.5 | 259 ms | 1.2 s | 3.1 s | 8.5 | 124 to 157 | 0 | 75 |
| 200 | 800 | 0 | 32.0 s | 25.0 | 215 ms | 1.5 s | 3.4 s | 16.8 | 124 to 162 | 0 | 150 |

Also: no "database is locked" errors, live-update listeners dropped 0 times, handovers were shared evenly between three available agents (20/20/20 at 100 and 200). Read-only pages stayed fast under load (dashboard 18 to 36 ms median).

**Caveat:** a scripting mistake briefly left two copies of the run overlapping, so some of these numbers were measured under extra competition. They are, if anything, pessimistic. The leftover processes were stopped.

**PostgreSQL (embedded 16.2, same laptop):** 100 conversations, 400 messages, 0 failed, median 194 ms, p95 0.98 s, p99 1.2 s, max 1.2 s, 25.0 messages/s, server memory 136 to 158 MB, 0 duplicates, handovers shared 22/21/21. Not a statement about a production PostgreSQL server.

**Not measured yet:** real providers; attachment uploads at volume; email campaigns at volume; webhook bursts; database connection counts; queue backlog. The tool does not cover those, and no figure for them is claimed. See `docs/POSTGRESQL_MIGRATION.md` step 6 for the rerun on PostgreSQL.
