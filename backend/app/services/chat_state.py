"""Archive, block and starting a chat. The WhatsApp rules apply: only an approved template can open a chat with someone who has not written."""
from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Contact, ContactBlock, Conversation, ConversationArchive, Message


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
