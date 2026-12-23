"""Giving waiting conversations to staff.

Off by default. When on, a conversation that needs a person and has no owner goes to an available agent of its
department who is under the limit, preferring in order: speaks the patient's language, has a skill matching the request,
belongs to the department, has the fewest open conversations. Language and skill are preferences, so a patient is never
left waiting because nobody matches exactly.

Outside opening hours (when they are switched on) only urgent cases are handed out. A conversation routing assigned and
nobody took up can move to a colleague. Urgent cases still alert everyone.
"""
from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import utcnow
from app.db.models import Conversation, User
from app.services import workforce
from app.services.common import get_setting, local_now, notify, staff_with

CLOSED = ("resolved", "closed")
WAITING = ("awaiting_human", "escalated")
URGENT = ("high", "urgent")
RANK = {"urgent": 0, "high": 1, "normal": 2, "low": 3}


def is_open(db: Session, at: datetime | None = None) -> bool:
    """Is it within opening hours (hospital local time)? Always true when opening hours are not switched on."""
    from app.services.workforce import is_closed_day
    at = at or local_now()
    if is_closed_day(db, at.date()):  # a closed holiday is closed, whatever the weekly hours say
        return False
    cfg = get_setting(db, "opening_hours") or {}
    if not cfg.get("enabled"):
        return True
    return at.weekday() in cfg.get("days", []) and cfg.get("start", "00:00") <= at.strftime("%H:%M") < cfg.get("end", "24:00")


def open_load(db: Session) -> dict[str, int]:
    return dict(db.execute(select(Conversation.assigned_user_id, func.count()).where(
        Conversation.assigned_user_id.is_not(None), Conversation.status.notin_(CLOSED), Conversation.is_test.is_(False))
        .group_by(Conversation.assigned_user_id)).all())


def best_agent(db: Session, conv: Conversation, exclude: str | None = None) -> User | None:
    cfg = get_setting(db, "routing") or {}
    able = set(staff_with(db, "conversations.reply", conv.department_id)) - {exclude}
    load, limit = open_load(db), int(cfg.get("max_open_per_agent") or 8)
    free = [u for u in db.scalars(select(User).where(User.id.in_(able), User.availability == "available")
                                  .order_by(User.created_at, User.id)) if load.get(u.id, 0) < limit]
    if free and workforce.settings(db)["enforce"]:
        # Only people who are meant to be working now (on a shift, not on a break, not on leave) get a conversation.
        # An urgent case still goes to whoever is free, because a patient in danger must not wait for the rota.
        planned = workforce.on_shift_ids(db, department_id=conv.department_id)
        scheduled = [u for u in free if u.id in planned]
        free = scheduled or (free if (conv.priority in URGENT) else [])
    if not free:
        return None
    return min(free, key=lambda u: (
        bool(conv.language and u.languages and conv.language not in u.languages),
        (conv.last_intent or "").split("_")[0] not in (u.skills or []),  # appointment_book -> appointment
        bool(conv.department_id and u.department_id != conv.department_id),
        load.get(u.id, 0)))


def auto_assign(db: Session, conv: Conversation, priority: str | None = None) -> str | None:
    """Set an owner if the setting is on and someone is free. Returns the user id. The caller commits."""
    cfg = get_setting(db, "routing") or {}
    if not cfg.get("auto_assign") or conv.assigned_user_id or conv.is_test or conv.status in CLOSED:
        return None
    if (priority or conv.priority) not in URGENT and not is_open(db):
        return None
    chosen = best_agent(db, conv)
    if chosen is None:
        return None
    conv.assigned_user_id, conv.assigned_at = chosen.id, utcnow()
    return chosen.id


def _tell(db: Session, user_id: str, title: str, conv: Conversation) -> None:
    notify(db, user_id, "assignment", title, conv.contact.display_name or conv.contact.phone or "",
           link=f"/inbox?id={conv.id}", entity_type="conversation", entity_id=conv.id)


def reassign_unanswered(db: Session) -> int:
    """Move a conversation routing handed out if its owner has not taken it up and has left or waited too long."""
    cfg = get_setting(db, "routing") or {}
    minutes = int(cfg.get("reassign_minutes") or 0)
    if not cfg.get("auto_assign") or not minutes:
        return 0
    moved = 0
    for conv in db.scalars(select(Conversation).where(
            Conversation.assigned_user_id.is_not(None), Conversation.assigned_at.is_not(None),
            Conversation.status.in_(WAITING), Conversation.is_test.is_(False))).all():
        if conv.priority not in URGENT and not is_open(db):
            continue
        owner = db.get(User, conv.assigned_user_id)
        gone = owner is None or not owner.is_active or owner.availability in ("offline", "away")
        if not gone and utcnow() - conv.assigned_at < timedelta(minutes=minutes):
            continue
        other = best_agent(db, conv, exclude=conv.assigned_user_id)
        if other is None:  # better an owner who may return than nobody
            continue
        conv.assigned_user_id, conv.assigned_at = other.id, utcnow()
        _tell(db, other.id, "A conversation was assigned to you", conv)
        for uid in staff_with(db, "sla.supervise", conv.department_id):
            if uid != other.id:
                _tell(db, uid, "A waiting conversation was moved to another agent", conv)
        db.commit()
        moved += 1
    return moved


def run_routing(db: Session) -> dict:
    """Hand out conversations that waited, most urgent and then oldest first."""
    assigned = 0
    waiting = db.scalars(select(Conversation).where(
        Conversation.assigned_user_id.is_(None), Conversation.status.in_(WAITING), Conversation.is_test.is_(False))).all()
    for conv in sorted(waiting, key=lambda c: (RANK.get(c.priority, 2), c.updated_at)):
        uid = auto_assign(db, conv)
        if uid:
            _tell(db, uid, "A conversation was assigned to you", conv)
            db.commit()
            assigned += 1
    return {"assigned": assigned, "reassigned": reassign_unanswered(db)}
