# Load test, Phase 4 (after the security changes)

**All simulated.** Mock AI provider, simulated WhatsApp, signed fake webhook payloads, synthetic text files, a throw-away SQLite database per run, one API process and a separate worker process on one Windows laptop with little memory. Nothing was sent to a real person, no real provider was called, no hospital system was touched. Raw output is in `backend/data/loadrun-p4-*.out` and `backend/data/loadext-*` (not committed).

## 1. Standard run (patients writing in), repeated after the security work

Tool: `bash scripts/loadrun.sh <label> <conversations> 4`. Four messages per conversation, 20 live-update listeners, three available agents.

| Conversations | Messages | Failed | Duration | Messages/s | Median | 95th | Slowest | Server CPU s | Memory MB | Duplicate conversations | Handovers (per agent) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 50 | 200 | 0 | 10.9 s | 18.3 | 222 ms | 0.93 s | 1.8 s | 4.9 | 135 to 161 | 0 | 12 / 11 / 11 |
| 100 | 400 | 0 | 25.6 s | 15.6 | 1.4 s | 2.9 s | 5.9 s | 16.8 | 134 to 172 | 0 | 21 / 21 / 19 |
| 200 | 800 | 0 | 31.8 s | 25.1 | 543 ms | 2.7 s | 7.9 s | 20.2 | 135 to 190 | 0 | 21 / 20 / 19 |

Read-only pages stayed fast at 200 conversations (conversation list 13 ms, dashboard 29 ms, notifications 7 ms, workforce board 10 ms median). No "database is locked" errors. Live-update listeners dropped 0 times. Compared with Phase 3 (50, 100, 200 conversations, 0 failures), throughput and latency are in the same range; the 50 and 100 runs are noisier on this shared laptop.

### Two findings made by this run (both fixed)

1. **Connection pool too small for the number of request threads.** With the default pool (5 + 10 connections) and 40 request threads, a burst of 200 simultaneous conversations produced about 90 failures (HTTP 500, "QueuePool limit reached", 30 s waits). The Phase 3 code showed the **same** failures when run on the same day (88 errors at 200), so this was not caused by the Phase 4 changes; Phase 3's clean result was a lucky run. Fix: the SQLite development pool is now 20 + 25 (`DB_POOL_SIZE`, `DB_MAX_OVERFLOW`); the PostgreSQL pool was already configurable (10 + 10) and should be sized to the host (see the deployment specification).
2. **The new request limit was first written as a `BaseHTTPMiddleware`**, which adds a task per request. It was rewritten as a plain ASGI middleware (`app/core/ratelimit.py`). The 100-conversation run with the first version failed 165 of 400 requests; with the rewrite and the larger pool none failed. The load tool signs in as one person, so `loadrun.sh` sets `API_RATE_LIMIT_PER_MINUTE=0`; with the real default (600 a minute per person) one account is, correctly, refused after 600 requests a minute.

Runs that overlapped (a stray background loop started a second copy twice) were discarded and repeated alone; only solo runs are quoted.

## 2. Extended scenarios (new in Phase 4)

Tool: `bash scripts/loadext.sh <label> <phones>` (`backend/tools/load_extended.py`). Per phone number: 4 signed webhook posts at once (burst), then every id delivered again 3 times (duplicates). Then 30 simultaneous uploads, 30 simultaneous handovers, 8 people racing for one conversation, and 40 live-update clients reconnecting.

| Phones | Webhook burst accepted | Ack median / 95th | Messages stored | Rows created by 3x duplicate deliveries | Uploads ok | Handovers | Race for one conversation | Reconnect storm | 500 errors, locks, tracebacks |
|---|---|---|---|---|---|---|---|---|---|
| 50 | 200 / 200 | 6 ms / 91 ms | 300 | **0** (600 redeliveries) | 30 / 30 | 30 x 200 | 4 x 200, 4 x 409, one owner | 40 / 40 connected, 40 / 40 reused tickets refused | 0, 0, 0 |
| 100 | 400 / 400 | n/a / 302 ms | 600 | **0** (1200) | 30 / 30 | 30 x 200 | same | same | 0, 0, 0 |
| 200 | 800 / 800 | 7 ms / 122 ms | 1200 | **0** (2400) | 30 / 30 | 30 x 200 | same | same | 0, 0, 0 |

(The run at 200 phones took 133 s to feed 800 posts because the test machine was also answering them in the background; acknowledgements stayed fast because the app replies to Meta first and processes afterwards.)

## 3. Not measured, and why

| Scenario | Status |
|---|---|
| E-mail campaign processing at volume | **Not run.** Campaign sending is covered by the outbound tests with a recording sender; a volume run needs the approval flow scripted for thousands of audience rows. Next step |
| AI time-out and fallback under load | Covered by unit tests (`test_ai_tasks`, circuit breaker); not driven at volume because the mock provider cannot be made slow from the load tool |
| Database restart during load | **Not run** on this machine. Pool pre-ping and recycle are configured; restart and reconnect rehearsal needs the Docker stack on the pilot server |
| Worker queue backlog depth | Not measured (worker keeps up with these volumes) |
| Attachments with real media (images, PDF, voice) | Only small text uploads were run |
| PostgreSQL under the extended scenarios | **Not run** this phase; PostgreSQL ran the full test suite and the Phase 3 load run only |
| Real providers (WhatsApp, e-mail, SMS, AI) | **Not run, none authorised** |

These numbers describe a development laptop. They are not a capacity statement for the hospital's server.
