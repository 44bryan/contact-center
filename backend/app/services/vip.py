"""VIP patients: personal attention. Visible to staff only and never mentioned to the patient."""
from __future__ import annotations

from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import utcnow
from app.db.models import Contact, Conversation, Notification, VipProfile
from app.services.common import notify, staff_with

RANK = {"low": 0, "normal": 1, "high": 2, "urgent": 3}


def vip_ids(db: Session, contact_ids: list[str]) -> set[str]:
    return set(db.scalars(select(VipProfile.contact_id).where(VipProfile.contact_id.in_(contact_ids)))) if contact_ids else set()


def profile(db: Session, contact_id: str) -> VipProfile | None:
    return db.scalar(select(VipProfile).where(VipProfile.contact_id == contact_id))


def _recipients(db: Session, p: VipProfile) -> list[str]:
    return [p.coordinator_user_id] if p.coordinator_user_id else staff_with(db, "conversations.reply")[:5]


def on_inbound(db: Session, conv: Conversation, contact: Contact) -> bool:
    """A VIP wrote: the conversation is at least high priority and the coordinator is told (at most once every 6 hours per conversation)."""
    p = profile(db, contact.id)
    if not p:
        return False
    if RANK.get(conv.priority, 1) < RANK["high"]:
        conv.priority = "high"
    recent = db.scalar(select(Notification.id).where(Notification.kind == "vip", Notification.entity_id == conv.id, Notification.created_at >= utcnow() - timedelta(hours=6)))
    if not recent:
        for uid in _recipients(db, p):
            notify(db, uid, "vip", "A VIP patient wrote", contact.display_name or contact.phone or "", link=f"/inbox?id={conv.id}", entity_type="conversation", entity_id=conv.id)
    return True


def on_booking(db: Session, contact_id: str, when: str, ref: str) -> None:
    p = profile(db, contact_id)
    if not p:
        return
    contact = db.get(Contact, contact_id)
    for uid in _recipients(db, p):
        notify(db, uid, "vip", "A VIP patient booked an appointment", f"{contact.display_name or contact.phone}: {when}", link="/appointments", entity_type="appointment", entity_id=ref)
