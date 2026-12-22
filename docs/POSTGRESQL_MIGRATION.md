# PostgreSQL migration

**Status: rehearsed on a real PostgreSQL 16.2 server (an embedded, throw-away one on this laptop, local only). Not yet run on the hospital's server, on Docker, or with real data.** This computer has no Docker. An embedded PostgreSQL 16.2 (the `pgserver` Python package, same major version as the compose file's image) was started in a temporary folder for the rehearsal and then stopped. What was run, and what was not, is listed plainly.

## What was done (Phase 3)
| Check | Result |
|---|---|
| Code searched for SQLite-only SQL (`iif`, `strftime`, `PRAGMA`, `INSERT OR`, `json_extract`, `autoincrement`, `COLLATE`) | One real defect found and fixed: the supervisor task summary used `iif()`, which PostgreSQL lacks, and the "by person" list was silently empty on PostgreSQL. It now uses a standard `CASE`. Everything else is portable SQLAlchemy. |
| SQLite-only branches | `PRAGMA` settings run only for SQLite. The conversation lock uses `SELECT ... FOR UPDATE` on PostgreSQL (SQLite takes the write lock first). |
| Keys, dates, JSON, booleans | Ids are text (no sequences to reset). Datetimes are naive UTC everywhere. JSON columns use the portable `JSON` type. |
| Connection setup | `postgres://` and `postgresql://` are accepted and use the installed psycopg 3 driver. A bounded pool is set from `DB_POOL_SIZE` (10), `DB_MAX_OVERFLOW` (10), `DB_POOL_TIMEOUT` (30 s), `DB_POOL_RECYCLE` (1800 s), `DB_CONNECT_TIMEOUT` (10 s). `pool_pre_ping` is on. |
| Migration files | **Run on PostgreSQL 16.2:** all 20 migrations (0001 to 0020) upgraded a clean database to head; `tools/migration_drift.py` reported **0 differences**; `alembic downgrade base` then `upgrade head` worked. Also run on SQLite earlier (same results). |
| Test suite on PostgreSQL | **347 passed, 1 expected failure** (a recorded security finding), 112 s, on a fresh PostgreSQL database (`TEST_DATABASE_URL=postgresql://... python -m pytest`). The same suite on SQLite: the same count. |
| Data copy tool | `backend/tools/copy_database.py`. **Copied a snapshot of the development database into PostgreSQL: 20 tables with rows, every row count matched.** A second run refuses a non-empty target (checked on SQLite). The snapshot is small (a few hundred rows), so this proves the method, not the time a large copy will take. |
| Load test on PostgreSQL | 100 conversations, 400 messages: 0 failed, median 194 ms, 95th percentile 0.98 s, 25 messages/s, no errors in the API or worker logs (see `LOAD_TEST_PHASE3.md`). |
| Docker environment | `docker-compose.prod.yml` defines `pgvector/pgvector:pg16` on an internal-only network. **Never run**; pgvector is not used by the code yet. |
| Not tested | Docker Compose itself; PostgreSQL under the hospital's real data volume; connection counts under load; backup and restore with `pg_dump`/`pg_restore`; a second API process; TLS to the database. |

## Exact steps for a machine that has Docker (rehearsal, synthetic or copied dev data only)
1. `docker run -d --name micei-pg-test -e POSTGRES_USER=micei -e POSTGRES_PASSWORD=<a throwaway> -e POSTGRES_DB=micei -p 127.0.0.1:55432:5432 pgvector/pgvector:pg16`
2. `cd backend` and set `DATABASE_URL=postgresql://micei:<password>@127.0.0.1:55432/micei`.
3. **Clean migration test:** `python -m alembic upgrade head`, then `python tools/migration_drift.py` (must print `0 differences`), then `python -m alembic downgrade base`, then `upgrade head` again.
4. **Test suite on PostgreSQL:** run `python -m pytest -q -p no:cacheprovider` with the same `DATABASE_URL` pointing at an empty test database. Record the result. Any failure here is a PostgreSQL-specific defect to fix before go-live.
5. **Data rehearsal:** take a copy of the development database (`sqlite3 micei_dev.db ".backup copy.db"`), then
   `python tools/copy_database.py --source sqlite:///copy.db --target postgresql://micei:<password>@127.0.0.1:55432/micei --dry-run`, then again without `--dry-run`. Every table must say `ok`.
6. Start the API against PostgreSQL and run the browser checks (`bash scripts/e2e.sh`) and the load test (`backend/tools/load_test.py`) there. The SQLite load results do not carry over.
7. Check connections: `SELECT count(*), state FROM pg_stat_activity WHERE datname='micei' GROUP BY state;` under load. Total pool use is (API processes + worker) x (`DB_POOL_SIZE` + `DB_MAX_OVERFLOW`), which must stay below `max_connections`.

## Going live (needs hospital approval; do not do it without it)
1. Announce a short pause. Stop the API and worker (so nothing writes).
2. Back up SQLite (`.backup`) and keep it unchanged. This is the rollback.
3. `alembic upgrade head` on the empty PostgreSQL database, then `copy_database.py` from the stopped SQLite file. Confirm all counts match.
4. Copy the uploaded files folder as it is.
5. Point `DATABASE_URL` at PostgreSQL and start. Check `/api/v1/health/ready`, sign in, open a conversation, send a test message to an authorised test number.
6. **Rollback:** stop, set `DATABASE_URL` back to the SQLite file. Nothing in the SQLite file was changed. Messages written to PostgreSQL after step 5 would need to be re-entered or copied back, so decide the cut-over time for a quiet hour.

## Known differences to watch
- SQLite allows one writer at a time; PostgreSQL does not, so the "database is locked" waits disappear but ordering assumptions in the code must hold. The conversation lock (`FOR UPDATE`) exists for this.
- Text matching: SQLite `LIKE` ignores case for ASCII; PostgreSQL `LIKE` does not. The code lower-cases both sides (`func.lower(...).like(...)`) in the search paths that were reviewed; email search uses `ilike`. French accents are not folded on either.
- A JSON column cast to text (contact tag search) works in both, but the text form differs. The test `tests` for tag search should be re-run on PostgreSQL (step 4).
- Time zone: the database stores UTC. The hospital's day boundaries are calculated in `Africa/Douala` in code.

## Not claimed
This is a rehearsal on a laptop, not approval to go live. PostgreSQL on the hospital's server, Docker Compose, restore from a dump and real data volumes remain untested; steps 1 to 7 above are the way to repeat the rehearsal there.
