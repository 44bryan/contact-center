"""Archive, block and starting a chat. The WhatsApp rules apply: only an approved template can open a chat with someone who has not written."""
from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Contact, ContactBlock, Conversation, ConversationArchive, ConversationPin, Message, MessageStar


def is_blocked(db: Session, contact_id: str) -> bool:
    return db.scalar(select(ContactBlock.id).where(ContactBlock.contact_id == contact_id)) is not None


def archived_ids(db: Session, ids: list[str]) -> set[str]:
    return set(db.scalars(select(ConversationArchive.conversation_id).where(ConversationArchive.conversation_id.in_(ids)))) if ids else set()


def blocked_contact_ids(db: Session, ids: list[str]) -> set[str]:
    return set(db.scalars(select(ContactBlock.contact_id).where(ContactBlock.contact_id.in_(ids)))) if ids else set()


def archive(db: Session, conv: Conversation, user) -> None:
    if not db.scalar(select(ConversationArchive.id).where(ConversationArchive.conversation_id == conv.id)):
        db.add(ConversationArchive(conversation_id=conv.id, archived_by=user.id if user else None))


def unarchive(db: Session, conv: Conversation) -> None:
    for a in db.scalars(select(ConversationArchive).where(ConversationArchive.conversation_id == conv.id)):
        db.delete(a)


def on_inbound(db: Session, conv: Conversation, contact: Contact) -> bool:
    """A message arrived. A blocked contact's message is kept but put away quietly (returns True: no reply, no alert);
    anyone else's brings the conversation back to the inbox."""
    if is_blocked(db, contact.id):
        archive(db, conv, None)
        return True
    unarchive(db, conv)
    return False


def refuse_if_blocked(db: Session, contact_id: str | None) -> None:
    if contact_id and is_blocked(db, contact_id):
        raise HTTPException(409, "This contact is blocked. Unblock them before writing to them")


def start_whatsapp_chat(db: Session, contact: Contact, user) -> Conversation:
    """The conversation a staff member opens to write first. Returns the open WhatsApp conversation if there is one.
    The 24-hour window is closed for a new chat, so the Inbox then offers an approved template, as it already does for a chat whose window ended."""
    if contact.merged_into_id:
        raise HTTPException(409, "This record was merged into another one")
    if not contact.phone or contact.phone.startswith(("web:", "pg:")):
        raise HTTPException(422, "This patient has no phone number")
    refuse_if_blocked(db, contact.id)
    if contact.consent_status == "opted_out":
        raise HTTPException(409, "This patient asked not to be messaged")
    if contact.consent_status != "opted_in":
        raise HTTPException(409, "This patient has not agreed to WhatsApp messages yet. Record their consent on their record first")
    conv = db.scalar(select(Conversation).where(Conversation.contact_id == contact.id, Conversation.channel == "whatsapp",
                                                Conversation.status.notin_(("closed",))).order_by(Conversation.created_at.desc()))
    if conv is not None and conv.status != "resolved":
        unarchive(db, conv)
        return conv
    conv = Conversation(contact_id=contact.id, channel="whatsapp", is_synthetic=contact.is_synthetic, state={}, control="human",
                        assigned_user_id=user.id, status="in_progress")
    db.add(conv)
    db.flush()
    db.add(Message(conversation_id=conv.id, direction="note", sender_type="system", body=f"Chat started by {user.full_name}"))
    return conv


# ---- pinned conversations and starred messages (each person has their own) ----
def pinned_ids(db: Session, user_id: str, ids: list[str]) -> set[str]:
    return set(db.scalars(select(ConversationPin.conversation_id).where(ConversationPin.user_id == user_id, ConversationPin.conversation_id.in_(ids)))) if ids else set()


def set_pin(db: Session, conv_id: str, user_id: str, on: bool) -> None:
    row = db.scalar(select(ConversationPin).where(ConversationPin.conversation_id == conv_id, ConversationPin.user_id == user_id))
    if on and not row:
        count = db.scalar(select(func.count()).select_from(ConversationPin).where(ConversationPin.user_id == user_id)) or 0
        if count >= 5:
            raise HTTPException(409, "You can pin up to 5 conversations. Unpin one first")
        db.add(ConversationPin(conversation_id=conv_id, user_id=user_id))
    elif not on and row:
        db.delete(row)


def starred_ids(db: Session, user_id: str, ids: list[str]) -> set[str]:
    return set(db.scalars(select(MessageStar.message_id).where(MessageStar.user_id == user_id, MessageStar.message_id.in_(ids)))) if ids else set()


def set_star(db: Session, message_id: str, user_id: str, on: bool) -> None:
    row = db.scalar(select(MessageStar).where(MessageStar.message_id == message_id, MessageStar.user_id == user_id))
    if on and not row:
        db.add(MessageStar(message_id=message_id, user_id=user_id))
    elif not on and row:
        db.delete(row)


# ---- things to share in a chat. Meta's WhatsApp Business API has no native poll or event message, so those go as clear text. ----
def share_text(kind: str, d: dict) -> tuple[str, dict]:
    """The message text a share becomes, and the structured details kept with it."""
    if kind == "location":
        try:
            lat, lng = float(d.get("lat")), float(d.get("lng"))
        except (TypeError, ValueError):
            raise HTTPException(422, "That position is not valid")
        if not (-90 <= lat <= 90 and -180 <= lng <= 180):
            raise HTTPException(422, "That position is not valid")
        name, address = (d.get("name") or "").strip()[:120], (d.get("address") or "").strip()[:200]
        lines = ["\U0001F4CD " + (name or "Location")] + ([address] if address else []) + [f"https://www.google.com/maps?q={lat:.6f},{lng:.6f}"]
        return "\n".join(lines), {"kind": "location", "lat": lat, "lng": lng, "name": name, "address": address}
    if kind == "contact":
        from app.services.contact_points import norm_phone
        name, phone = (d.get("name") or "").strip()[:120], norm_phone(d.get("phone") or "")
        if not name or not phone:
            raise HTTPException(422, "A contact needs a name and a valid phone number")
        return f"\U0001F464 {name}\n{phone}", {"kind": "contact", "name": name, "phone": phone}
    if kind == "poll":
        q = (d.get("question") or "").strip()[:200]
        opts = [str(o).strip()[:80] for o in (d.get("options") or []) if o and str(o).strip()]
        if not q or not 2 <= len(opts) <= 8:
            raise HTTPException(422, "A poll needs a question and 2 to 8 answers")
        return q + "\n" + "\n".join(f"{i}. {o}" for i, o in enumerate(opts, 1)) + "\nReply with the number of your answer.", {"kind": "poll", "question": q, "options": opts, "votes": {}}
    if kind == "event":
        title, start = (d.get("title") or "").strip()[:150], (d.get("start") or "").strip()[:40]
        if not title or not start:
            raise HTTPException(422, "An event needs a title and a start date and time")
        end, place, note = (d.get("end") or "").strip()[:40], (d.get("place") or "").strip()[:200], (d.get("note") or "").strip()[:400]
        lines = [f"\U0001F4C5 {title}", f"When: {start}" + (f" to {end}" if end else "")] + ([f"Where: {place}"] if place else []) + ([note] if note else [])
        return "\n".join(lines), {"kind": "event", "title": title, "start": start, "end": end, "place": place, "note": note}
    raise HTTPException(422, "Unknown kind of share")


def record_poll_vote(db: Session, conv: Conversation, text: str, contact_id: str) -> None:
    """A patient replying with a number to the latest poll in the chat counts as that answer (the last answer counts)."""
    t = (text or "").strip().rstrip(".")
    if not t.isdigit() or len(t) > 2:
        return
    for m in db.scalars(select(Message).where(Message.conversation_id == conv.id, Message.direction == "out").order_by(Message.created_at.desc()).limit(8)):
        share = (m.meta or {}).get("share")
        if share and share.get("kind") == "poll":
            if 1 <= int(t) <= len(share["options"]):
                m.meta = {**(m.meta or {}), "share": {**share, "votes": {**share.get("votes", {}), contact_id: int(t)}}}
            return
