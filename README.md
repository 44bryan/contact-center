# MICEI Intelligent Contact Centre

AI-powered omnichannel patient-engagement platform for Magrabi ICO Cameroon Eye Institute.
Hospital-owned code, provider-independent AI, WhatsApp first.

> **Local demo, December 2026.** The staff interface and synthetic workflows have been tested locally. See [current status](IMPLEMENTATION_STATUS.md), [browser tests](UI_UX_TEST_REPORT.md), [frontend changes](FRONTEND_CHANGELOG.md) and [outstanding work](KNOWN_ISSUES.md). Use fictional records only.

## Run it (Docker — recommended)

```bash
cp .env.example .env
docker compose up --build
```

- App: http://localhost:5173  — sign in with `admin@micei.local` / `ChangeMe-Demo-2026` (demo only; change it)
- API docs: http://localhost:8000/docs

The first start creates the tables, an administrator, and **synthetic demonstration data** (clearly
labelled in the UI). No cloud account, WhatsApp number or API key is needed: the default AI
provider is a deterministic mock and WhatsApp messages are simulated.

## Run it without Docker (VS Code terminals)

```bash
# Terminal 1 — backend (Python 3.11+). Uses a local SQLite file when DATABASE_URL is not set.
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
alembic upgrade head                                   # after every update; keeps the data
uvicorn app.main:app --reload --port 8000              # start only one backend for each database

# Terminal 2 — frontend (Node 20+)
cd frontend
npm install
npm run dev
```

## First things to try

1. **AI Playground** — click the example prompts: opening hours, a French booking, a price
   question, "when is my appointment?" (asks for a one-time code — read it in the *Demo SMS
   outbox* card), an emergency, a prompt-injection attempt. The trace panel shows intent, agent,
   sources, tool calls and guardrail flags for every turn.
2. **Unified Inbox** — use *Simulate an inbound WhatsApp message*, then *Take over*, reply as a
   human, and *Return to AI*.
3. **AI Governance** — flip the kill switch and send another simulated message.
4. **Live Calls** — start a simulated call and "speak" by typing; ask for a person to see the transfer.
5. **Website Chat** — open the test page and chat through the embeddable widget.
6. **Appointments → Time slots** — book for a test number, then **Automated Workflows → Run reminders now**.
7. **Contact Centre Reports** — download the PDF / Excel report. **Backups** needs `BACKUP_KEY` (see `.env.example`).
8. **Knowledge Base** — add an FAQ, walk it through review → approval → publication (a second
   user must approve), then find it in *Retrieval testing*.

## Run the tests

```bash
cd backend && pytest
```

Browser tests are in `frontend/e2e`. Run them on a test copy only, never on the real database. See `docs/redesign/IMPLEMENTATION_TRACKER.md`.

`tests/test_core.py` and `tests/test_core_v2.py` (107 tests: orchestrator, guardrails, RAG, WhatsApp,
OTP, rescheduling, reminders, TOTP, reports, backups, voice formatting) need no database.
`tests/test_api.py` (20 integration tests) runs against a temporary SQLite database. See the status file for which of these were executed before delivery.

## Repository map

| Path | What it is |
|---|---|
| `backend/app/ai/` | Orchestrator, intent + language detection, guardrails, typed tools, provider adapters |
| `backend/app/rag/` | Chunking, embeddings, hybrid retrieval, document text extraction |
| `backend/app/channels/` | WhatsApp Cloud API adapter (official API) + mock sender |
| `backend/app/services/` | Conversation engine, DB-backed hospital tools, identity (OTP), seed data |
| `backend/app/api/` | FastAPI routes (`/api/v1/...`, `/webhooks/whatsapp`, `/ws`) and RBAC dependencies |
| `backend/app/db/` | SQLAlchemy models, session; `backend/alembic/` migrations |
| `frontend/src/` | React + TypeScript + Tailwind dashboard |
| `backend/app/worker.py`, `backend/scripts/` | Standalone automation worker; backup restore script |
| `frontend/public/widget.js` | Embeddable website chat widget |
| `docs/` | Permission matrix, quality and reply targets, architecture (Mermaid), security & threat model, credentials, operations guide, voice notes, ADRs |
| `deploy/` | Nginx reverse-proxy example |

## Going beyond demo mode

1. Read `docs/SECURITY.md` and `docs/CREDENTIALS.md`.
2. Set a strong `JWT_SECRET`, `SEED_DEMO_DATA=false`, `APP_MODE=sandbox`, and run `alembic upgrade head`.
3. Add a real model provider in **Cloud Providers** (key by environment-variable name), *Test* it, then *Make default*.
4. Replace sample knowledge documents and illustrative prices with approved MICEI content.
5. Have clinicians approve the emergency rules and message (**System Settings**).
6. Only then configure WhatsApp credentials and set `WHATSAPP_LIVE_ENABLED=true`.

Nothing in this repository claims regulatory compliance. A privacy/legal review of Cameroonian
health-data rules, cross-border processing, Meta policies and cloud contracts is required before
any real patient data is processed.
