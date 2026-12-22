# Load and concurrency test report

Run on 2026-12-22 on the development computer (Windows 11, one `uvicorn` process, SQLite, no Redis, no Docker). The AI provider is the
**built-in mock**, so AI latency here is not the latency of a real model. Everything ran against a throw-away test database on port 8020,
with synthetic phone numbers. No dev or hospital data was touched. The script is `backend/tools/load_test.py`.

## What was run

* 50 patients at the same moment, 4 messages each (200 messages) through the real inbound pipeline (`/simulator/inbound`):
  contact lookup, conversation, AI reply, intent, escalation, routing, notification, audit.
* 3 agents available, automatic routing on (limit 20 each).
* 20 WebSocket clients listening to the whole run.
* The in-process scheduler running (the normal production arrangement).
* Afterwards: read latency for the busiest screens, duplicate and routing checks, process CPU and memory.

## Results

| | Original settings (5 s lock wait) | Longer lock wait (15 s) | Lock wait 15 s + WAL (now the default) |
|---|---|---|---|
| Messages ok / sent | **196 / 200** | 200 / 200 | 200 / 200 |
| Failed (`database is locked`, HTTP 500) | **3** (4 lock errors logged) | 0 | 0 |
| Throughput | 16 msg/s | 16 msg/s | **27 msg/s** |
| Median latency | 1.06 s | 0.62 s | **0.27 s** |
| 95th percentile | 4.9 s | 4.9 s | **1.1 s** |
| 99th percentile / worst | 7.2 s / 7.3 s | 7.6 s / 7.8 s | **1.5 s / 1.7 s** |

Same in all three runs:

* WebSocket: 20 clients stayed connected, 4,000 events delivered, none dropped.
* Duplicates: 50 conversations for 50 patients, none duplicated.
* Routing: 34 conversations needed a person; all were given an owner, spread 12 / 11 / 11 across the three agents, none above the limit.
* Read screens after the load (median of 5): conversation list 9 ms, dashboard 9 ms, notifications 6 ms, workforce board 11 ms.
* CPU: about 3.7 s of CPU for the whole run. Memory: 127 MB before, 153 MB after.

## What this found, and what was changed

**A real fault.** With SQLite's default 5-second wait for the write lock, 3 of 200 messages (1.5 %) failed under 50 simultaneous
patients. A patient message that fails is a patient who is not answered. Fixed in `backend/app/db/session.py`:
the wait is now 15 seconds (`SQLITE_BUSY_MS`), and SQLite runs in write-ahead-log mode (`SQLITE_WAL=false` turns it off). With both,
nothing failed and the 95th percentile fell from 4.9 s to 1.1 s. Backups are unaffected: they are logical exports, not file copies
(`dump_database`). If anyone copies the database file by hand while the app runs, copy the `-wal` file too or use SQLite's backup command.

## Not measured, and why

* **Real AI latency.** No provider credentials. The mock answers instantly, so the figures above are the cost of everything else.
  Repeat with `--convs 50` once a provider is connected, and watch the provider's rate limits.
* **Real WhatsApp, SMS, email and telephony.** Not connected.
* **Database size.** The test database held a few hundred rows. A year of traffic is far larger; the indexes are in place for the
  busy queries, but this was not measured at scale.
* **More than one server process.** Not tested: SQLite allows one writer at a time, which is exactly why the next section matters.

## Is SQLite enough? Recommendation

* **Pilot, one hospital site, one server process: SQLite with WAL is adequate.** 50 simultaneous conversations ran cleanly at 27 msg/s.
* **Production: PostgreSQL is recommended.** Reasons: several worker processes (the scheduler can already run as its own process,
  `python -m app.worker`), no single-writer limit, point-in-time recovery, standard backup tooling, and the hospital's operations
  team will already know it. `psycopg` is in `requirements.txt`, and a search found no SQLite-only SQL in the application code.

### Requirements for moving to PostgreSQL (nothing has been migrated)

1. A PostgreSQL 15+ server that is **not reachable from the public internet**, with its own user, a strong secret kept outside Git, TLS, and automated backups with a tested restore.
2. Set `DATABASE_URL=postgresql+psycopg://…`. Run `alembic upgrade head` on an **empty** database. Every migration has been written with `batch_alter_table`, so they apply on both engines, but they have only been *exercised* on SQLite here.
3. Move the data with a one-off, reviewed script from the encrypted logical backup (`micei-backup-1` format, table by table, in foreign-key order), then compare row counts and a checksum per table.
4. Rehearse all of it on a **copy**, with synthetic data, before touching anything real. Keep the SQLite file untouched until the hospital has signed off.
5. Run the whole test suite and the browser checks against PostgreSQL, then repeat this load test with `--convs 50` and `--convs 200`.
6. Only then plan the production cut-over, with a rollback.

This machine has no PostgreSQL and no Docker, so steps 2 to 5 could not be run here. No destructive migration was performed and none
should be without the hospital's authorisation.
