"""Giving waiting conversations to staff.

Off by default. When on, a conversation that needs a person and has no owner goes to the available agent with the
fewest open conversations, within its department, up to the configured limit. Ties go to the earliest account.
Urgent and high-priority escalations still alert everyone, so one busy person is never the only one who knows.
"""
from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Conversation, User
from app.services.common import get_setting, notify, staff_with

CLOSED = ("resolved", "closed")


def open_load(db: Session) -> dict[str, int]:
    return dict(db.execute(select(Conversation.assigned_user_id, func.count()).where(
        Conversation.assigned_user_id.is_not(None), Conversation.status.notin_(CLOSED), Conversation.is_test.is_(False))
        .group_by(Conversation.assigned_user_id)).all())


def auto_assign(db: Session, conv: Conversation) -> str | None:
    """Set an owner if the setting is on and someone is free. Returns the user id. The caller commits."""
    cfg = get_setting(db, "routing") or {}
    if not cfg.get("auto_assign") or conv.assigned_user_id or conv.is_test or conv.status in CLOSED:
        return None
    able = set(staff_with(db, "conversations.reply", conv.department_id))
    load, limit = open_load(db), int(cfg.get("max_open_per_agent") or 8)
    free = [u for u in db.scalars(select(User).where(User.id.in_(able), User.availability == "available")
                                  .order_by(User.created_at, User.id)) if load.get(u.id, 0) < limit]
    if not free:
        return None
    chosen = min(free, key=lambda u: load.get(u.id, 0))
    conv.assigned_user_id = chosen.id
    return chosen.id


def run_routing(db: Session) -> dict:
    """Hand out conversations that waited because nobody was free."""
    assigned = 0
    for conv in db.scalars(select(Conversation).where(
            Conversation.assigned_user_id.is_(None), Conversation.status.in_(("awaiting_human", "escalated")),
            Conversation.is_test.is_(False)).order_by(Conversation.updated_at)).all():
        uid = auto_assign(db, conv)
        if uid:
            notify(db, uid, "assignment", "A conversation was assigned to you", conv.contact.display_name or conv.contact.phone or "",
                   link=f"/inbox?id={conv.id}", entity_type="conversation", entity_id=conv.id)
            db.commit()
            assigned += 1
    return {"assigned": assigned}
