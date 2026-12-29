"""Figures for the contact-centre wall display and the morning briefing.

Both return counts only: no patient name, phone number or message text, so they are safe on a shared screen.
"""
from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import utcnow
from app.db.models import Appointment, Conversation, Escalation, Message, Ticket, User
from app.services import sla
from app.services.common import get_setting, local_now, notify, set_setting, staff_with
from app.services.routing import CLOSED, WAITING, is_open

REAL = Conversation.is_test.is_(False)


def _offset() -> timedelta:
    """Hospital local time minus UTC, to the minute."""
    return timedelta(minutes=round((local_now() - utcnow()).total_seconds() / 60))


def to_utc(local: datetime) -> datetime:
    return local - _offset()


def handover_stats(db: Session, since: datetime) -> dict:
    """Patients handed to staff since `since`, and how many left without ever getting a staff reply (abandoned)."""
    rows = db.execute(select(Escalation.conversation_id, func.min(Escalation.created_at)).join(Conversation, Conversation.id == Escalation.conversation_id)
                      .where(REAL, Escalation.created_at >= since).group_by(Escalation.conversation_id)).all()
    abandoned = 0
    for conv_id, first_at in rows:
        conv = db.get(Conversation, conv_id)
        replied = db.scalar(select(func.count()).select_from(Message).where(
            Message.conversation_id == conv_id, Message.direction == "out", Message.sender_type == "agent", Message.created_at >= first_at)) or 0
        if not replied and conv.status in CLOSED:
            abandoned += 1
    return {"handovers": len(rows), "abandoned": abandoned, "abandon_rate_percent": round(100 * abandoned / len(rows)) if rows else None}


def wallboard(db: Session) -> dict:
    now = utcnow()
    live = [c for c in db.scalars(select(Conversation).where(REAL, Conversation.status.notin_(CLOSED))).all()]
    waiting = [c for c in live if c.status in WAITING]
    since = {e.conversation_id: e.created_at for e in db.scalars(select(Escalation).where(Escalation.status == "open").order_by(Escalation.created_at.desc()))}
    waits = [max(0, int((now - since.get(c.id, c.updated_at)).total_seconds() // 60)) for c in waiting]
    staff = db.scalars(select(User).where(User.is_active.is_(True))).all()
    able = set(staff_with(db, "conversations.reply"))
    agents = [u for u in staff if u.id in able]
    midnight = to_utc(local_now().replace(hour=0, minute=0, second=0, microsecond=0))
    hours = [0] * 24
    for (at,) in db.execute(select(Message.created_at).join(Conversation).where(REAL, Message.direction == "in", Message.created_at >= midnight)):
        hours[(at + _offset()).hour] += 1
    perf = sla.performance(db, 1)
    parts = [perf[p] for p in ("first_response", "resolution") if p in perf]
    met, missed = sum(p["met"] for p in parts), sum(p["missed"] for p in parts)
    urgent = db.scalar(select(func.count()).select_from(Escalation).where(
        Escalation.status == "open", Escalation.priority.in_(("high", "urgent")))) or 0
    alerts = []
    if urgent:
        alerts.append({"level": "urgent", "text": f"{urgent} urgent or high-priority escalations are waiting"})
    if any(w > 15 for w in waits):
        alerts.append({"level": "warn", "text": f"{sum(w > 15 for w in waits)} patients have waited over 15 minutes"})
    if perf.get("late_now"):
        alerts.append({"level": "warn", "text": f"{perf['late_now']} conversations are past their reply target"})
    if not get_setting(db, "ai_enabled"):
        alerts.append({"level": "warn", "text": "The AI assistant is switched off; staff only"})
    if not is_open(db):
        alerts.append({"level": "info", "text": "The contact centre is closed; no staff are expected"})
    return {
        "updated_at": now.isoformat(), "open_now": is_open(db),
        "waiting": len(waiting), "longest_wait_min": max(waits, default=0), "active": len(live),
        "with_ai": sum(c.control != "human" and c.status not in WAITING for c in live),
        "with_staff": sum(c.control == "human" and c.status not in WAITING for c in live),
        "agents_available": sum(u.availability == "available" for u in agents), "agents_total": len(agents),
        "waiting_by_channel": {ch: sum(c.channel == ch for c in waiting) for ch in sorted({c.channel for c in waiting})},
        "targets_met_percent": round(100 * met / (met + missed)) if met + missed else None,
        "service_level_percent": perf["first_response"]["met_percent"] if "first_response" in perf else None,  # first replies within their target, today
        "average_answer_min": perf["first_response"]["average_min"] if "first_response" in perf else None,
        **handover_stats(db, midnight),
        "received_by_hour": hours, "alerts": alerts,
    }


def _since(db: Session) -> datetime:
    """The last time the contact centre closed; 16 hours ago when opening hours are not switched on."""
    cfg = get_setting(db, "opening_hours") or {}
    now = local_now()
    if cfg.get("enabled") and cfg.get("days"):
        end = cfg.get("end", "17:00")
        for back in range(0, 8):
            day = (now - timedelta(days=back)).replace(hour=int(end[:2]) % 24, minute=int(end[3:5]), second=0, microsecond=0)
            if day <= now and day.weekday() in cfg["days"]:
                return day
    return now - timedelta(hours=16)


def briefing(db: Session) -> dict:
    local_since = _since(db)
    since = to_utc(local_since)
    fresh = db.scalars(select(Conversation).where(REAL, Conversation.created_at >= since)).all()
    still = [c for c in db.scalars(select(Conversation).where(REAL, Conversation.status.notin_(CLOSED), Conversation.updated_at >= since)).all()]
    cnt = lambda stmt: db.scalar(stmt) or 0  # noqa: E731
    return {
        "since": local_since.isoformat(timespec="minutes"),
        "new_conversations": len(fresh),
        "still_unresolved": len(still),
        "waiting_for_staff": sum(c.status in WAITING for c in still),
        "urgent_escalations": cnt(select(func.count()).select_from(Escalation).where(
            Escalation.created_at >= since, Escalation.priority.in_(("high", "urgent")), Escalation.status != "closed")),
        "ai_could_not_answer": cnt(select(func.count()).select_from(Escalation).where(
            Escalation.created_at >= since, Escalation.reason.in_(("insufficient_knowledge", "repeated_misunderstanding")))),
        "appointments_booked": cnt(select(func.count()).select_from(Appointment).where(
            Appointment.created_at >= since, Appointment.status == "booked", Appointment.is_synthetic.is_(False))),
        "open_complaints": cnt(select(func.count()).select_from(Ticket).where(
            Ticket.kind == "complaint", Ticket.status.in_(("open", "in_progress")), Ticket.is_synthetic.is_(False))),
    }


def run_briefing(db: Session) -> dict:
    """Once each opening day, tell the people who supervise or work the queue what came in while the centre was closed."""
    cfg = get_setting(db, "opening_hours") or {}
    now = local_now()
    today = now.date().isoformat()
    if not cfg.get("enabled") or not is_open(db) or get_setting(db, "briefing_day") == today:
        return {"sent": 0}
    set_setting(db, "briefing_day", today)
    b = briefing(db)
    body = (f"{b['new_conversations']} new conversations, {b['still_unresolved']} unresolved, "
            f"{b['urgent_escalations']} urgent, {b['appointments_booked']} appointments booked, {b['open_complaints']} open complaints.")
    people = set(staff_with(db, "sla.supervise")) | set(staff_with(db, "conversations.reply"))
    for uid in people:
        notify(db, uid, "briefing", "Morning briefing", body, link="/command")
    db.commit()
    return {"sent": len(people)}
