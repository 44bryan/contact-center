# Changelog

## 0.2.0 — 2026-11-27 (checkpoint 2)

Added
- Appointment rescheduling (AI flow with identity check, confirm-then-verify; staff API).
- Communication automation: idempotent appointment reminders (scheduler thread or `python -m app.worker`),
  satisfaction survey on resolution, complaint status notifications, STOP/START opt-out handling.
- Website chat: public rate-limited API, embeddable `widget.js`, test page, enable/disable switch.
- Voice framework: speech interfaces, speech-friendly reply formatting, call records and a call simulator.
- Reports: daily/weekly/monthly/annual operational report with CSV, Excel and PDF export; satisfaction summary.
- Encrypted backups with checksum + decrypt verification, and a command-line restore script.
- Staff two-step sign-in (TOTP authenticator apps); monthly AI budget with alert threshold and simple forecast.
- Generic HTTP SMS gateway adapter (used for verification codes outside demo mode) and SMTP adapter.

Changed
- Database schema: new tables (`call_records`, `automation_runs`, `survey_responses`, `backup_records`) and new
  `users.mfa_*` columns. **If you ran 0.1.0, start from a fresh database** (`docker compose down -v`, or delete
  `backend/micei_dev.db`); there is no incremental migration between the two checkpoints.

## 0.1.0 — 2026-11-27 (checkpoint 1, foundation)

AI orchestration engine, guardrails, provider adapters, knowledge base, WhatsApp adapter and simulator,
conversation engine with AI/human lock and kill switch, appointments, pricing, tickets, RBAC, audit,
dashboard, cost simulator, React UI, Docker Compose, Alembic baseline.
