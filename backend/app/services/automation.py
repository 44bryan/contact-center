"""Scheduled communication automation, report data collection and database backups (database-backed)."""
from __future__ import annotations

import json
import logging
import os
import threading
from datetime import date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.ai.messages import AT, DAYS, msg
from app.core.automation import due_reminders
from app.core.config import get_settings
from app.core.reports import BackupError, decrypt_backup, encrypt_backup
from app.core.security import utcnow
from app.db.models import (AIUsageRecord, Appointment, AppointmentSlot, AutomationRun, BackupRecord, Base, Contact,
                           Conversation, Escalation, Message, SurveyResponse, Ticket)
from app.db.session import SessionLocal
from app.services.common import get_setting, local_now
from app.services.conversation import send_notification

log = logging.getLogger("micei.automation")


def _record(db: Session, kind: str, target_ref: str, contact_id: str | None, status: str, detail: str = "") -> bool:
    """Insert the idempotency row. Returns False when this automation already ran for the target."""
    db.add(AutomationRun(kind=kind, target_ref=target_ref, contact_id=contact_id, status=status, detail=detail[:300]))
    try:
        db.commit()
        return True
    except IntegrityError:
        db.rollback()
        return False


def run_automation(db: Session) -> dict:
    """Send every due appointment reminder exactly once. Safe to call as often as you like."""
    cfg = get_setting(db, "automation") or {}
    summary = {"reminders": 0, "skipped": 0, "enabled": bool(cfg.get("reminders_enabled"))}
    offsets = [int(h) for h in cfg.get("reminder_offsets_hours") or [] if 0 < int(h) <= 168]
    if not summary["enabled"] or not offsets:
        return summary
    now = local_now()
    rows = db.scalars(select(Appointment).join(AppointmentSlot).where(
        Appointment.status == "booked", AppointmentSlot.start_at > now,
        AppointmentSlot.start_at <= now + timedelta(hours=max(offsets)))).all()
    by_ref = {a.ref: a for a in rows}
    sent = {(r.target_ref, int(r.kind.split("_")[1][:-1])) for r in db.scalars(
        select(AutomationRun).where(AutomationRun.kind.like("reminder_%"), AutomationRun.target_ref.in_(list(by_ref) or [""]))).all()}
    candidates = [{"ref": a.ref, "status": a.status, "start_at": a.slot.start_at} for a in rows]
    for item, hours in due_reminders(candidates, now, offsets, sent):
        appt = by_ref[item["ref"]]
        contact: Contact = appt.contact
        lang = contact.preferred_language if contact.preferred_language in ("en", "fr") else "en"
        dt = appt.slot.start_at
        slot = f"{DAYS[lang][dt.weekday()]} {dt:%d/%m/%Y} {AT[lang]} {dt:%H:%M}"
        body = msg("reminder", lang, hospital=get_settings().hospital_name, ref=appt.ref, name=appt.patient_name, slot=slot)
        # Claim the run first so two workers can never send the same reminder twice.
        if not _record(db, f"reminder_{hours}h", appt.ref, contact.id, "pending"):
            continue
        try:
            status = send_notification(db, contact, body, "appointment_reminder", cfg.get("whatsapp_reminder_template") or "")
        except Exception:
            db.rollback()
            status = "unknown"
        run = db.scalar(select(AutomationRun).where(AutomationRun.kind == f"reminder_{hours}h", AutomationRun.target_ref == appt.ref))
        run.status = status
        db.commit()
        summary["reminders" if status in ("sent", "simulated") else "skipped"] += 1
    return summary


def notify_ticket_status(db: Session, ticket: Ticket) -> str | None:
    cfg = get_setting(db, "automation") or {}
    if not cfg.get("ticket_notifications_enabled") or not ticket.contact_id:
        return None
    contact = db.get(Contact, ticket.contact_id)
    if contact is None or not _record(db, "ticket_status", f"{ticket.ref}:{ticket.status}", contact.id, "pending"):
        return None
    lang = contact.preferred_language if contact.preferred_language in ("en", "fr") else "en"
    status = send_notification(db, contact, msg("ticket_update", lang, ref=ticket.ref, status=ticket.status.replace("_", " ")), "ticket_status")
    run = db.scalar(select(AutomationRun).where(AutomationRun.kind == "ticket_status", AutomationRun.target_ref == f"{ticket.ref}:{ticket.status}"))
    run.status = status
    db.commit()
    return status


_stop = threading.Event()


def run_all(db: Session) -> None:
    """Every periodic job. One failure does not stop the others."""
    from app.services.ai_control import run_budget_alert, run_limit_alert
    from app.services.briefing import run_briefing
    from app.services.mail import run_incoming, run_scheduled
    from app.services.outbound import run_outbound
    from app.services.updates import run_updates
    from app.services.routing import run_routing
    from app.services.sla import run_sla
    from app.services.tasks import run_tasks
    from app.services.workflows import run_workflows
    from app.services.governance import run_governance
    failed_jobs: list[str] = []
    for name, job in (("automation", run_automation), ("reply targets", run_sla), ("bulk messages", run_outbound), ("patient updates", run_updates),
                      ("routing", run_routing),
                      ("scheduled email", run_scheduled), ("incoming email", run_incoming),
                      ("AI limits", run_limit_alert), ("AI budget", run_budget_alert), ("morning briefing", run_briefing), ("follow-up tasks", run_tasks), ("workflows", run_workflows), ("data governance notices", run_governance)):
        try:
            result = job(db)
            if any(v for k, v in result.items() if k != "enabled"):
                log.info("%s: %s", name, result)
        except Exception:  # noqa: BLE001 - the loop must survive any single failure
            db.rollback()
            log.exception("%s failed", name)
            failed_jobs.append(name)
    try:  # a heartbeat so the setup screen can say whether the background worker is really running
        from app.services.common import set_setting
        set_setting(db, "worker_heartbeat", {"at": utcnow().isoformat(), "failed_jobs": failed_jobs})
        db.commit()
    except Exception:  # noqa: BLE001
        db.rollback()


def _loop(interval: int) -> None:
    while not _stop.wait(interval):
        db = SessionLocal()
        try:
            run_all(db)
        finally:
            db.close()


def start_scheduler(interval: int = 60) -> None:
    _stop.clear()
    threading.Thread(target=_loop, args=(interval,), name="automation", daemon=True).start()


def stop_scheduler() -> None:
    _stop.set()


# ---------------------------------------------------------------- report events
def collect_report_events(db: Session, since: datetime, channel: str | None = None) -> list[tuple[date, str, float]]:
    """Flatten stored records into (day, metric, value) events. Test (playground) traffic is excluded."""
    events: list[tuple[date, str, float]] = []
    stmt = select(Conversation).where(Conversation.is_test.is_(False), Conversation.created_at >= since)
    if channel:
        stmt = stmt.where(Conversation.channel == channel)
    convs = db.scalars(stmt).all()
    ids = [c.id for c in convs]
    ai, agent, escalated = set(), set(), set()
    if ids:
        for cid, sender in db.execute(select(Message.conversation_id, Message.sender_type).where(
                Message.conversation_id.in_(ids), Message.direction == "out")).all():
            (ai if sender == "ai" else agent if sender == "agent" else set()).add(cid)
        escalated = {cid for (cid,) in db.execute(select(Escalation.conversation_id).where(Escalation.conversation_id.in_(ids))).all()}
    for c in convs:
        day = c.created_at.date()
        events.append((day, "conversations", 1))
        if c.id in escalated:
            events.append((day, "escalated", 1))
        if c.id in ai and c.id not in escalated and c.id not in agent:
            events.append((day, "ai_contained", 1))
        if c.resolved_by == "human" and c.resolved_at:
            events.append((c.resolved_at.date(), "human_resolved", 1))
    if not channel:  # the remaining metrics are not channel-specific
        for a in db.scalars(select(Appointment).where(Appointment.created_at >= since)).all():
            events.append((a.created_at.date(), "appointments_booked", 1))
            if a.cancelled_at:
                events.append((a.cancelled_at.date(), "appointments_cancelled", 1))
        for t in db.scalars(select(Ticket).where(Ticket.created_at >= since)).all():
            events.append((t.created_at.date(), "tickets_opened", 1))
            if t.status in ("resolved", "closed"):
                events.append((t.updated_at.date(), "tickets_resolved", 1))
        for s in db.scalars(select(SurveyResponse).where(SurveyResponse.created_at >= since)).all():
            events.append((s.created_at.date(), "survey_responses", 1))
            events.append((s.created_at.date(), "survey_score", s.rating))
        for at, cost in db.execute(select(AIUsageRecord.created_at, AIUsageRecord.est_cost_usd).where(
                AIUsageRecord.is_test.is_(False), AIUsageRecord.created_at >= since)).all():
            events.append((at.date(), "est_ai_cost_usd", cost))
    return events


# ---------------------------------------------------------------- backups
def dump_database(db: Session) -> bytes:
    """Portable logical export of every table (works on PostgreSQL and SQLite)."""
    def clean(v):
        return v.isoformat() if isinstance(v, (datetime, date)) else v
    tables = {}
    for table in Base.metadata.sorted_tables:
        tables[table.name] = [{k: clean(v) for k, v in row.items()} for row in db.execute(table.select()).mappings().all()]
    return json.dumps({"format": "micei-backup-1", "created_at": utcnow().isoformat(), "tables": tables},
                      ensure_ascii=False, default=str).encode()


def create_backup(db: Session, user_id: str | None) -> BackupRecord:
    s = get_settings()
    if not s.backup_key:
        raise BackupError("BACKUP_KEY is not set. Generate one (see .env.example) and store it OUTSIDE the server.")
    token, digest = encrypt_backup(dump_database(db), s.backup_key)
    os.makedirs(s.backup_dir, exist_ok=True)
    name = f"micei-backup-{utcnow():%Y%m%d-%H%M%S}.json.enc"
    with open(os.path.join(s.backup_dir, name), "wb") as fh:
        fh.write(token)
    rec = BackupRecord(filename=name, size_bytes=len(token), sha256=digest, created_by=user_id)
    db.add(rec)
    db.commit()
    return rec


def verify_backup(db: Session, rec: BackupRecord) -> dict:
    """Integrity check: re-read the file, compare the checksum, decrypt and count rows. Does not restore anything."""
    s = get_settings()
    try:
        with open(os.path.join(s.backup_dir, os.path.basename(rec.filename)), "rb") as fh:
            data = json.loads(decrypt_backup(fh.read(), s.backup_key, rec.sha256))
        counts = {name: len(rows) for name, rows in data["tables"].items()}
        rec.status, rec.detail = "verified", f"{len(counts)} tables, {sum(counts.values())} rows"
        result = {"ok": True, "tables": counts}
    except (OSError, BackupError, ValueError, KeyError) as exc:
        rec.status, rec.detail = "failed", str(exc)[:300]
        result = {"ok": False, "error": str(exc)[:300]}
    db.commit()
    return result


def _revive(table, row: dict) -> dict:
    """Turn the ISO strings written by dump_database back into date and datetime values for the target table."""
    out = dict(row)
    for col in table.columns:
        v = out.get(col.name)
        if isinstance(v, str) and v:
            kind = col.type.__class__.__name__
            if kind == "DateTime":
                out[col.name] = datetime.fromisoformat(v)
            elif kind == "Date":
                out[col.name] = date.fromisoformat(v[:10])
    return out


def restore_into(engine, payload: bytes) -> dict:
    """Load a decrypted backup into the EMPTY database behind `engine` and return the row count per table.
    This is only ever pointed at an isolated scratch database; it refuses a target that already holds rows."""
    data = json.loads(payload)
    if data.get("format") != "micei-backup-1":
        raise BackupError("Unknown backup format")
    Base.metadata.create_all(engine)
    counts: dict[str, int] = {}
    with engine.begin() as conn:
        for table in Base.metadata.sorted_tables:
            if conn.execute(table.select().limit(1)).first() is not None:
                raise BackupError(f"Restore target is not empty ({table.name}); refusing to overwrite")
        for table in Base.metadata.sorted_tables:
            rows = [_revive(table, r) for r in data["tables"].get(table.name, [])]
            if rows:
                conn.execute(table.insert(), rows)
            counts[table.name] = len(rows)
    return counts


def rehearse_restore(db: Session, rec: BackupRecord) -> dict:
    """Restore the backup into a throw-away SQLite file and compare it with the backup and with the live database.
    The live database is only read. Nothing is overwritten."""
    import tempfile
    from sqlalchemy import create_engine, func
    s = get_settings()
    scratch = tempfile.mkdtemp(prefix="micei-restore-")
    path = os.path.join(scratch, "restore-check.db")
    engine = create_engine(f"sqlite:///{path}")
    try:
        with open(os.path.join(s.backup_dir, os.path.basename(rec.filename)), "rb") as fh:
            payload = decrypt_backup(fh.read(), s.backup_key, rec.sha256)
        expected = {n: len(r) for n, r in json.loads(payload)["tables"].items()}
        restored = restore_into(engine, payload)
        with engine.connect() as conn:
            actual = {t.name: conn.execute(select(func.count()).select_from(t)).scalar_one() for t in Base.metadata.sorted_tables}
        live = {t.name: db.execute(select(func.count()).select_from(t)).scalar_one() for t in Base.metadata.sorted_tables}
        mismatched = [n for n, c in expected.items() if actual.get(n, 0) != c or restored.get(n, 0) != c]
        changed_since = {n: {"backup": c, "live_now": live.get(n, 0)} for n, c in expected.items() if live.get(n, 0) != c}
        result = {"ok": not mismatched, "tables": len(expected), "rows": sum(expected.values()),
                  "mismatched_tables": mismatched, "changed_since_backup": changed_since}
        rec.detail = (f"restore rehearsal ok: {result['tables']} tables, {result['rows']} rows" if result["ok"]
                      else f"restore rehearsal FAILED: {', '.join(mismatched)[:240]}")
        if result["ok"]:
            rec.status = "verified"
    except (OSError, BackupError, ValueError, KeyError) as exc:
        result = {"ok": False, "error": str(exc)[:300]}
        rec.status, rec.detail = "failed", ("restore rehearsal failed: " + str(exc))[:300]
    finally:
        engine.dispose()
        try:
            os.remove(path)
            os.rmdir(scratch)
        except OSError:
            pass
    db.commit()
    return result


def restore_live(engine, payload: bytes) -> dict:
    """Replace the content of the database behind `engine` with the backup, in ONE transaction.
    If anything fails the transaction rolls back and the current data is untouched."""
    from sqlalchemy import text
    data = json.loads(payload)
    if data.get("format") != "micei-backup-1":
        raise BackupError("Unknown backup format")
    tables = Base.metadata.sorted_tables
    counts: dict[str, int] = {}
    with engine.begin() as conn:
        if engine.dialect.name == "postgresql":
            names = ", ".join(f'"{t.name}"' for t in tables)
            conn.execute(text(f"TRUNCATE TABLE {names} RESTART IDENTITY CASCADE"))
        else:
            for table in reversed(tables):
                conn.execute(table.delete())
        for table in tables:
            rows = [_revive(table, r) for r in data["tables"].get(table.name, [])]
            if rows:
                conn.execute(table.insert(), rows)
            counts[table.name] = len(rows)
    return counts


def restore_backup(db: Session, rec: BackupRecord, user_id: str | None, engine=None) -> dict:
    """Restore a backup over the live database. Order: the file must pass a rehearsal into a scratch database,
    then a safety backup of the CURRENT data is written, then the live data is replaced in one transaction."""
    from app.db.session import engine as live_engine
    s = get_settings()
    rehearsal = rehearse_restore(db, rec)
    if not rehearsal.get("ok"):
        raise BackupError("The rehearsal failed, so nothing was changed: " + str(rehearsal.get("error") or rehearsal.get("mismatched_tables")))
    safety = create_backup(db, user_id)
    with open(os.path.join(s.backup_dir, os.path.basename(rec.filename)), "rb") as fh:
        payload = decrypt_backup(fh.read(), s.backup_key, rec.sha256)
    db.close()  # release this session's connection before the table swap
    counts = restore_live(engine or live_engine, payload)
    return {"ok": True, "tables": len(counts), "rows": sum(counts.values()), "safety_backup": safety.filename}
