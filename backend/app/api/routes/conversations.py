import asyncio
import json
from typing import Literal
import logging

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Query, Request, Response, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import String, func, or_, select, update
from sqlalchemy.orm import contains_eager
from app.core.security import has_permission
from sqlalchemy.orm import Session

from app.api.deps import Page, current_user, get_or_404, require
from app.channels import whatsapp
from app.core.config import get_settings
from app.db.models import AuthSession, Appointment, AppointmentSlot, Contact, Conversation, ConversationPin, ConversationTag, DemoOutbox, Escalation, Message, MessageStar, MessageMedia, Ticket, User
from app.db.session import SessionLocal, get_db
from app.services import conversation as svc
from app.services import media
from app.services import sessions
from app.services import sla
from app.services.common import audit, hub
from app.services.outbound import apply_receipt

router = APIRouter()
webhook_router = APIRouter()
log = logging.getLogger("micei.api")


def contact_out(c: Contact) -> dict:
    return {"id": c.id, "phone": c.phone, "display_name": c.display_name, "preferred_language": c.preferred_language,
            "consent_status": c.consent_status, "patient_ref": c.patient_ref, "tags": c.tags or [],
            "is_synthetic": c.is_synthetic,
            "identity_verified": bool(c.identity_verified_until and c.identity_verified_until > svc.utcnow())}


def conv_out(c: Conversation) -> dict:
    return {"id": c.id, "channel": c.channel, "status": c.status, "control": c.control, "priority": c.priority,
            "assigned_user_id": c.assigned_user_id, "department_id": c.department_id, "agent_key": c.agent_key, "last_intent": c.last_intent,
            "language": c.language, "unread": c.unread, "is_test": c.is_test, "is_synthetic": c.is_synthetic,
            "tags": c.tags or [], "created_at": c.created_at.isoformat(), "updated_at": c.updated_at.isoformat(),
            "contact": contact_out(c.contact)}


def msg_out(m: Message) -> dict:
    return {"id": m.id, "direction": m.direction, "sender_type": m.sender_type, "sender_user_id": m.sender_user_id,
            "body": m.body, "delivery_status": m.delivery_status, "meta": m.meta or {}, "created_at": m.created_at.isoformat(), "media": []}


def with_media(db: Session, items: list[dict]) -> list[dict]:
    found = media.for_messages(db, [m["id"] for m in items])
    for m in items:
        m["media"] = found.get(m["id"], [])
    return items


@router.get("/conversations")
def list_conversations(status: str | None = None, channel: str | None = None, q: str | None = Query(None, max_length=100),
                       mine: bool = False, include_test: bool = False,
                       assigned: str | None = Query(None, max_length=40, description="me | none | a user id"),
                       control: Literal["ai", "human"] | None = None, unread: bool = False, handover: bool = False,
                       priority: Literal["low", "normal", "high", "urgent"] | None = None, tag: str | None = Query(None, max_length=40),
                       in_messages: bool = False, archived: bool = False, pinned: bool = False, page: Page = Depends(),
                       user: User = Depends(require("conversations.view")), db: Session = Depends(get_db)):
    from app.api.deps import visible_threads
    stmt = select(Conversation).join(Contact).where(visible_threads(user))
    if not include_test:
        stmt = stmt.where(Conversation.is_test.is_(False))
    from app.db.models import ConversationArchive
    away = select(ConversationArchive.conversation_id)
    stmt = stmt.where(Conversation.id.in_(away) if archived else Conversation.id.notin_(away))
    if status == "open":
        stmt = stmt.where(Conversation.status.in_(svc.OPEN_STATUSES))
    elif status == "needs_human":
        stmt = stmt.where(Conversation.status.in_(("awaiting_human", "escalated")))
    elif status:
        stmt = stmt.where(Conversation.status == status)
    if channel:
        stmt = stmt.where(Conversation.channel == channel)
    if mine:
        stmt = stmt.where(Conversation.assigned_user_id == user.id)
    if assigned == "me":
        stmt = stmt.where(Conversation.assigned_user_id == user.id)
    elif assigned == "none":
        stmt = stmt.where(Conversation.assigned_user_id.is_(None))
    elif assigned:
        stmt = stmt.where(Conversation.assigned_user_id == assigned)
    if control:
        stmt = stmt.where(Conversation.control == control)
    if unread:
        stmt = stmt.where(Conversation.unread > 0)
    if handover:  # the AI has asked for a person and nobody has answered yet
        stmt = stmt.where(Conversation.status.in_(("awaiting_human", "escalated")))
    if priority:
        stmt = stmt.where(Conversation.priority == priority)
    if tag:
        stmt = stmt.where(Conversation.id.in_(select(ConversationTag.conversation_id).where(func.lower(ConversationTag.tag) == tag.strip().lower())))
    if q:
        like = f"%{q.lower()}%"
        match = [func.lower(Contact.display_name).like(like), Contact.phone.like(like)]
        if in_messages:  # searching the text of messages is opt-in: it is slower and shows more
            match.append(Conversation.id.in_(select(Message.conversation_id).where(Message.direction != "note", func.lower(Message.body).like(like))))
        stmt = stmt.where(or_(*match))
    if pinned:
        stmt = stmt.where(Conversation.id.in_(select(ConversationPin.conversation_id).where(ConversationPin.user_id == user.id)))
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    preview = (select(Message.body).where(Message.conversation_id == Conversation.id, Message.direction != "note")
               .order_by(Message.created_at.desc()).limit(1).scalar_subquery())
    rows = db.execute(stmt.options(contains_eager(Conversation.contact)).add_columns(preview)
                      .order_by(Conversation.updated_at.desc(), Conversation.id).limit(page.limit).offset(page.offset))
    rows = rows.all()
    targets = sla.evaluate_many(db, [c for c, _ in rows])
    from app.services import chat_state
    blocked = chat_state.blocked_contact_ids(db, [c.contact_id for c, _ in rows])
    pins = chat_state.pinned_ids(db, user.id, [c.id for c, _ in rows])
    items = [{**conv_out(c), "pinned": c.id in pins, "last_message": (last or "")[:140], "sla": sla.sla_out(targets.get(c.id)), "archived": archived, "blocked": c.contact_id in blocked} for c, last in rows]
    items.sort(key=lambda x: not x["pinned"])  # pinned first within the page; the sort is stable
    return {"total": total, "items": items}


@router.get("/conversations/{conv_id}")
def get_conversation(conv_id: str, user: User = Depends(require("conversations.view")), db: Session = Depends(get_db)):
    c = get_or_404(db, Conversation, conv_id)
    msgs = db.scalars(select(Message).where(Message.conversation_id == c.id).order_by(Message.created_at.desc()).limit(501)).all()
    escs = db.scalars(select(Escalation).where(Escalation.conversation_id == c.id).order_by(Escalation.created_at.desc())).all()
    from app.services import whatsapp_templates as wat
    from app.services import chat_state
    stars = chat_state.starred_ids(db, user.id, [m.id for m in msgs])
    return {**conv_out(c), "archived": c.id in chat_state.archived_ids(db, [c.id]), "blocked": chat_state.is_blocked(db, c.contact_id), "whatsapp_window": wat.window_info(c), "can_send_media": _media_ok(c), "sla": sla.sla_out(sla.evaluate_many(db, [c]).get(c.id)), "pinned": c.id in chat_state.pinned_ids(db, user.id, [c.id]), "messages": with_media(db, [{**msg_out(m), "starred": m.id in stars} for m in reversed(msgs[:500])]), "has_older": len(msgs) > 500,
            "escalations": [{"id": e.id, "reason": e.reason, "priority": e.priority, "status": e.status,
                             "created_at": e.created_at.isoformat()} for e in escs]}


class StartIn(BaseModel):
    contact_id: str


@router.post("/conversations/start", status_code=201)
def start_chat(body: StartIn, user: User = Depends(require("conversations.reply")), db: Session = Depends(get_db)):
    """Open a WhatsApp chat with a patient who has not written. Only an approved template can be sent first, as WhatsApp requires."""
    from app.services import chat_state
    contact = get_or_404(db, Contact, body.contact_id)
    conv = chat_state.start_whatsapp_chat(db, contact, user)
    audit(db, user, "conversation.start", "conversation", conv.id, {"channel": "whatsapp"})
    db.commit()
    hub.publish({"type": "conversation.updated", "id": conv.id})
    return conv_out(conv)


@router.post("/conversations/{conv_id}/archive")
def archive_conversation(conv_id: str, user: User = Depends(require("conversations.reply")), db: Session = Depends(get_db)):
    from app.services import chat_state
    c = get_or_404(db, Conversation, conv_id)
    chat_state.archive(db, c, user)
    audit(db, user, "conversation.archive", "conversation", c.id)
    db.commit()
    hub.publish({"type": "conversation.updated", "id": c.id})
    return {"archived": True}


@router.post("/conversations/{conv_id}/unarchive")
def unarchive_conversation(conv_id: str, user: User = Depends(require("conversations.reply")), db: Session = Depends(get_db)):
    from app.services import chat_state
    c = get_or_404(db, Conversation, conv_id)
    chat_state.unarchive(db, c)
    audit(db, user, "conversation.unarchive", "conversation", c.id)
    db.commit()
    hub.publish({"type": "conversation.updated", "id": c.id})
    return {"archived": False}


class FreshIn(BaseModel):
    forget_memory: bool = False


@router.post("/conversations/{conv_id}/fresh")
def start_fresh(conv_id: str, body: FreshIn, user: User = Depends(require("conversations.reply")), db: Session = Depends(get_db)):
    """Close this conversation for good. The patient's next message opens a brand new one: no earlier messages are shown to the AI and it greets them again.
    Nothing is deleted: the old conversation stays in the history. Optionally the AI's memory of the patient is erased too (needs patient editing rights)."""
    c = _lock_thread(db, conv_id)
    if body.forget_memory and not has_permission(user.role.permissions or [], "contacts.manage"):
        raise HTTPException(403, "You are not allowed to erase what the assistant remembers")
    c.status, c.control, c.resolved_by, c.resolved_at = "closed", "ai", user.id, svc.utcnow()
    c.state = {}
    for e in db.scalars(select(Escalation).where(Escalation.conversation_id == c.id, Escalation.status == "open")):
        e.status = "resolved"
    db.add(Message(conversation_id=c.id, direction="note", sender_type="system", body=f"Closed by {user.full_name}. The patient's next message starts a new conversation."))
    if body.forget_memory:
        from app.services import memory
        memory.erase(db, c.contact_id)
    audit(db, user, "conversation.fresh", "conversation", c.id, {"forget_memory": body.forget_memory})
    db.commit()
    hub.publish({"type": "conversation.updated", "id": c.id})
    return {"closed": True}


class BlockIn(BaseModel):
    reason: str = Field(default="", max_length=300)


@router.post("/contacts/{contact_id}/block")
def block_contact(contact_id: str, body: BlockIn, user: User = Depends(require("contacts.manage", "sla.supervise")), db: Session = Depends(get_db)):
    from app.db.models import ContactBlock
    from app.services import chat_state
    c = get_or_404(db, Contact, contact_id)
    if not chat_state.is_blocked(db, c.id):
        db.add(ContactBlock(contact_id=c.id, reason=body.reason.strip(), blocked_by=user.id))
        for conv in db.scalars(select(Conversation).where(Conversation.contact_id == c.id)):
            chat_state.archive(db, conv, user)
    audit(db, user, "contact.block", "contact", c.id, {"has_reason": bool(body.reason.strip())})
    db.commit()
    hub.publish({"type": "conversation.updated", "id": c.id})
    return {"blocked": True}


@router.post("/contacts/{contact_id}/unblock")
def unblock_contact(contact_id: str, user: User = Depends(require("contacts.manage", "sla.supervise")), db: Session = Depends(get_db)):
    from app.db.models import ContactBlock
    c = get_or_404(db, Contact, contact_id)
    for b in db.scalars(select(ContactBlock).where(ContactBlock.contact_id == c.id)):
        db.delete(b)
    audit(db, user, "contact.unblock", "contact", c.id)
    db.commit()
    return {"blocked": False}


def _lock_thread(db: Session, conv_id: str) -> Conversation:
    # SQLite lacks SELECT FOR UPDATE. Acquire the write lock before reading ownership.
    if db.get_bind().dialect.name == "sqlite":
        db.execute(update(Conversation).where(Conversation.id == conv_id).values(updated_at=Conversation.updated_at))
    c = db.get(Conversation, conv_id, with_for_update={"of": Conversation})  # not the joined contact
    if not c:
        raise HTTPException(404, "Conversation not found")
    return c


def _action(conv_id: str, db: Session, fn, user: User) -> dict:
    c = _lock_thread(db, conv_id)
    if c.status in ("resolved", "closed"):
        raise HTTPException(409, "Conversation is already resolved")
    if c.assigned_user_id and c.assigned_user_id != user.id:
        raise HTTPException(409, "Another agent handles this conversation")
    if fn is svc.release_to_ai and c.assigned_user_id != user.id:
        raise HTTPException(409, "Take over the conversation before releasing it")
    fn(db, c, user)
    db.commit()
    hub.publish({"type": "conversation.updated", "id": c.id})
    return conv_out(c)


@router.post("/conversations/{conv_id}/takeover")
def takeover(conv_id: str, user: User = Depends(require("conversations.reply")), db: Session = Depends(get_db)):
    return _action(conv_id, db, svc.takeover, user)


@router.post("/conversations/{conv_id}/release")
def release(conv_id: str, user: User = Depends(require("conversations.reply")), db: Session = Depends(get_db)):
    return _action(conv_id, db, svc.release_to_ai, user)


@router.post("/conversations/{conv_id}/resolve")
def resolve(conv_id: str, user: User = Depends(require("conversations.reply")), db: Session = Depends(get_db)):
    return _action(conv_id, db, svc.resolve, user)


@router.post("/conversations/{conv_id}/read")
def mark_read(conv_id: str, user: User = Depends(require("conversations.view")), db: Session = Depends(get_db)):
    c = get_or_404(db, Conversation, conv_id)
    # Reading by an auditor or reviewer must not hide a new message from the staff who answer.
    if has_permission(user.role.permissions or [], "conversations.reply"):
        c.unread = 0
        db.commit()
    return {"ok": True}


class MessageIn(BaseModel):
    idempotency_key: str = Field(default="", max_length=80)
    body: str = Field(min_length=1, max_length=4000)
    note: bool = False


@router.post("/conversations/{conv_id}/messages")
def send_message(conv_id: str, body: MessageIn, user: User = Depends(require("conversations.reply")), db: Session = Depends(get_db)):
    c = _lock_thread(db, conv_id)
    if not body.body.strip():
        raise HTTPException(422, "Enter a message")
    if not body.note and c.status in ("resolved", "closed"):
        raise HTTPException(409, "Conversation is already resolved")
    if body.note:
        m = Message(conversation_id=c.id, direction="note", sender_type="agent", sender_user_id=user.id, body=body.body)
        db.add(m)
    else:
        from app.services.send_claims import reserve
        settings = get_settings()
        live = (c.channel == "whatsapp" and settings.whatsapp_live_enabled) or (
            c.channel == "sms" and settings.sms_api_url and settings.app_mode != "demo")
        if live and not (c.is_test or c.is_synthetic) and not body.idempotency_key.strip():
            raise HTTPException(422, "A live reply requires an idempotency key")
        claim = None
        if body.idempotency_key:
            if c.control != "human" or c.assigned_user_id != user.id:
                raise HTTPException(409, "Take over the conversation before replying")
            claim, existing = reserve(db, c.id, "reply", body.idempotency_key, [user.id, body.body])
            if existing:
                return msg_out(existing)
            db.expire(c)
            c = _lock_thread(db, conv_id)
            if c.status in ("resolved", "closed"):
                raise HTTPException(409, "Conversation is already resolved")
        m = svc.agent_reply(db, c, user, body.body)
        if claim:
            db.flush()
            claim.message_id = m.id
    db.commit()
    hub.publish({"type": "conversation.updated", "id": c.id})
    return msg_out(m)


def _media_ok(c: Conversation) -> bool:
    """Files go only where they are really delivered. A channel that is not connected for files gets no send control."""
    if c.is_synthetic or c.is_test or c.channel == "playground":
        return True
    return c.channel == "whatsapp" and not get_settings().whatsapp_live_enabled  # recorded as simulated, never shown as delivered


def _media_allowed(c: Conversation) -> None:
    if not _media_ok(c):
        raise HTTPException(409, "Sending files on this channel is not connected yet. You can add the file as an internal note.")


@router.post("/conversations/{conv_id}/media")
def send_media(conv_id: str, file: UploadFile = File(...), caption: str = Form("", max_length=1000), note: bool = Form(False),
               duration_ms: int = Form(0, ge=0, le=media.MAX_VOICE_MS), waveform: str = Form("", max_length=600),
               user: User = Depends(require("conversations.reply")), db: Session = Depends(get_db)):
    c = _lock_thread(db, conv_id)
    if not note and c.status in ("resolved", "closed"):
        raise HTTPException(409, "Conversation is already resolved")
    data = file.file.read(max(media.MAX_BYTES.values()) + 1)
    if note:
        m = Message(conversation_id=c.id, direction="note", sender_type="agent", sender_user_id=user.id, body=caption.strip() or "File")
        db.add(m)
    else:
        _media_allowed(c)
        m = svc.agent_reply(db, c, user, caption.strip() or "File")
    db.flush()
    row = media.store(db, m.id, file.filename or "", data, duration_ms=duration_ms, waveform=waveform or None)
    m.meta = {**(m.meta or {}), "media_label": media.LABEL[row.kind]}
    if not caption.strip():
        m.body = media.LABEL[row.kind]
    row.transcript_status = "none" if row.kind != "audio" else "manual"  # what staff send is not transcribed
    audit(db, user, "media.send", "conversation", c.id, {"kind": row.kind, "size": row.size, "note": note})
    db.commit()
    hub.publish({"type": "conversation.updated", "id": c.id})
    return with_media(db, [msg_out(m)])[0]


@router.get("/media/{media_id}")
def get_media(media_id: str, request: Request, download: bool = False, user: User = Depends(require("conversations.view")), db: Session = Depends(get_db)):
    row = get_or_404(db, MessageMedia, media_id)
    if row.content_type == "application/x-removed":
        raise HTTPException(410, "This file was removed under the retention policy")
    if not (media.media_dir() / row.id).exists():
        raise HTTPException(404, "The file is no longer available")
    if not request.headers.get("range"):  # one entry per opening, not one per streamed chunk
        audit(db, user, "media.view", "message_media", row.id, {"kind": row.kind, "download": download})
        db.commit()
    inline = row.kind in ("image", "audio") and not download
    return FileResponse(media.media_dir() / row.id, media_type=row.content_type, filename=row.filename,
                        content_disposition_type="inline" if inline else "attachment",
                        headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "private, no-store",
                                 "Content-Security-Policy": "default-src 'none'; sandbox"})


class TranscriptIn(BaseModel):
    text: str = Field(max_length=4000)


@router.put("/media/{media_id}/transcript")
def correct_transcript(media_id: str, body: TranscriptIn, user: User = Depends(require("conversations.reply")), db: Session = Depends(get_db)):
    """A person types or corrects what a voice note says. The original recording is kept."""
    row = get_or_404(db, MessageMedia, media_id)
    if row.kind != "audio":
        raise HTTPException(422, "Only voice notes have a transcript")
    row.transcript, row.transcript_status = body.text.strip(), "manual"
    audit(db, user, "media.transcript_edit", "message_media", row.id)
    db.commit()
    return media.media_out(row)


@router.get("/escalations")
def escalations(status: str = "open", page: Page = Depends(), _: User = Depends(require("conversations.view")),
                db: Session = Depends(get_db)):
    rows = db.scalars(select(Escalation).where(Escalation.status == status).order_by(Escalation.created_at.desc())
                      .limit(page.limit).offset(page.offset)).all()
    return {"items": [{"id": e.id, "conversation_id": e.conversation_id, "reason": e.reason, "priority": e.priority,
                       "status": e.status, "created_at": e.created_at.isoformat()} for e in rows]}


@router.get("/conversations/{conv_id}/tags")
def get_tags(conv_id: str, _: User = Depends(require("conversations.view")), db: Session = Depends(get_db)):
    get_or_404(db, Conversation, conv_id)
    rows = db.scalars(select(ConversationTag).where(ConversationTag.conversation_id == conv_id)
                      .order_by(ConversationTag.created_at)).all()
    return {"items": [{"id": t.id, "tag": t.tag, "created_at": t.created_at.isoformat()} for t in rows]}


class TagIn(BaseModel):
    tag: str = Field(min_length=1, max_length=60, pattern=r"^[a-zA-Z0-9_ -]+$")


def _sync_tags(db: Session, conv_id: str) -> None:
    """Keep Conversation.tags JSON in sync with the conversation_tags table."""
    conv = db.get(Conversation, conv_id)
    if conv:
        tags = [t.tag for t in db.scalars(
            select(ConversationTag).where(ConversationTag.conversation_id == conv_id)
            .order_by(ConversationTag.created_at)).all()]
        conv.tags = tags


@router.post("/conversations/{conv_id}/tags")
def add_tag(conv_id: str, body: TagIn, user: User = Depends(require("conversations.reply")),
            db: Session = Depends(get_db)):
    get_or_404(db, Conversation, conv_id)
    existing = db.scalar(select(ConversationTag).where(
        ConversationTag.conversation_id == conv_id, ConversationTag.tag == body.tag))
    if existing:
        return {"id": existing.id, "tag": existing.tag, "created_at": existing.created_at.isoformat()}
    t = ConversationTag(conversation_id=conv_id, tag=body.tag, created_by=user.id)
    db.add(t)
    db.flush()
    _sync_tags(db, conv_id)
    db.commit()
    hub.publish({"type": "conversation.updated", "id": conv_id})
    return {"id": t.id, "tag": t.tag, "created_at": t.created_at.isoformat()}


@router.delete("/conversations/{conv_id}/tags/{tag_id}")
def remove_tag(conv_id: str, tag_id: str, _: User = Depends(require("conversations.reply")),
               db: Session = Depends(get_db)):
    t = db.get(ConversationTag, tag_id)
    if not t or t.conversation_id != conv_id:
        raise HTTPException(404, "Tag not found")
    db.delete(t)
    db.flush()
    _sync_tags(db, conv_id)
    db.commit()
    hub.publish({"type": "conversation.updated", "id": conv_id})
    return {"ok": True}


@router.get("/contacts")
def contacts(q: str | None = Query(None, max_length=100), tag: str | None = Query(None, max_length=40),
             segment: str | None = Query(None, max_length=20), page: Page = Depends(),
             _: User = Depends(require("contacts.view")), db: Session = Depends(get_db)):
    stmt = select(Contact).where(or_(Contact.phone.is_(None), ~Contact.phone.like("pg:%")), Contact.merged_into_id.is_(None))
    stmt = {"opted_in": stmt.where(Contact.consent_status == "opted_in"), "opted_out": stmt.where(Contact.consent_status == "opted_out"),
            "no_consent": stmt.where(Contact.consent_status == "unknown"), "french": stmt.where(Contact.preferred_language == "fr"),
            "english": stmt.where(Contact.preferred_language == "en"), "has_email": stmt.where(Contact.email.is_not(None))}.get(segment or "", stmt)
    if tag:
        stmt = stmt.where(func.lower(func.cast(Contact.tags, String)).like(f'%"{tag.strip().lower()}"%'))
    if q:
        like = f"%{q.lower()}%"
        from app.db.models import ContactPoint
        extra = select(ContactPoint.contact_id).where(func.lower(ContactPoint.value).like(like))
        stmt = stmt.where(or_(func.lower(Contact.display_name).like(like), Contact.phone.like(like), func.lower(Contact.email).like(like), Contact.id.in_(extra)))
    rows = db.scalars(stmt.order_by(Contact.created_at.desc()).limit(page.limit).offset(page.offset)).all()
    return {"items": [{**contact_out(c), "created_at": c.created_at.isoformat()} for c in rows]}


@router.get("/contacts/{contact_id}")
def contact_detail(contact_id: str, _: User = Depends(require("contacts.view")), db: Session = Depends(get_db)):
    c = get_or_404(db, Contact, contact_id)
    convs = db.scalars(select(Conversation).where(Conversation.contact_id == c.id)
                       .order_by(Conversation.updated_at.desc()).limit(20)).all()
    appts = db.scalars(select(Appointment).where(Appointment.contact_id == c.id)
                       .order_by(Appointment.created_at.desc()).limit(10)).all()
    tickets = db.scalars(select(Ticket).where(Ticket.contact_id == c.id)
                         .order_by(Ticket.created_at.desc()).limit(10)).all()
    # Build a unified timeline
    timeline = []
    for cv in convs:
        timeline.append({"type": "conversation", "id": cv.id, "channel": cv.channel, "status": cv.status,
                         "intent": cv.last_intent, "at": cv.created_at.isoformat()})
    for a in appts:
        timeline.append({"type": "appointment", "id": a.id, "ref": a.ref, "status": a.status,
                         "at": a.created_at.isoformat()})
    for t in tickets:
        timeline.append({"type": "ticket", "id": t.id, "ref": t.ref, "status": t.status,
                         "kind": t.kind, "at": t.created_at.isoformat()})
    timeline.sort(key=lambda x: x["at"], reverse=True)
    return {**contact_out(c), "created_at": c.created_at.isoformat(),
            "stats": {"conversations": len(convs), "appointments": len(appts), "tickets": len(tickets)},
            "timeline": timeline[:30]}


# ---------------------------------------------------------------- simulator (demo / sandbox only)
class SimIn(BaseModel):
    phone: str = Field(pattern=r"^\+?\d{8,15}$")
    name: str = Field(default="", max_length=80)
    text: str = Field(min_length=1, max_length=2000)
    channel: str = Field(default="whatsapp", pattern="^(whatsapp|webchat|sms)$")


@router.post("/simulator/inbound")
def simulate_inbound(body: SimIn, _: User = Depends(require("conversations.reply", "ai.playground")), db: Session = Depends(get_db)):
    """Inject a SIMULATED patient message through the real pipeline. Disabled in production."""
    if get_settings().is_production:
        raise HTTPException(403, "The simulator is disabled in production mode")
    return svc.handle_inbound(db, channel=body.channel, sender=body.phone, text=body.text, sender_name=body.name, synthetic=True)


@router.post("/simulator/inbound-file")
def simulate_inbound_file(file: UploadFile = File(...), phone: str = Form(max_length=40), text: str = Form("", max_length=1000), name: str = Form("", max_length=120),
                          duration_ms: int = Form(0, ge=0, le=media.MAX_VOICE_MS), waveform: str = Form("", max_length=600),
                          _: User = Depends(require("conversations.reply", "ai.playground")), db: Session = Depends(get_db)):
    """A SIMULATED patient sends a file or a voice note, through the real pipeline. Disabled in production."""
    if get_settings().is_production:
        raise HTTPException(403, "The simulator is disabled in production mode")
    data = file.file.read(max(media.MAX_BYTES.values()) + 1)
    if not data or (media.sniff(data) or ("",))[0] == "":
        raise HTTPException(415, "Only images, documents and voice notes are accepted")
    return svc.handle_inbound(db, channel="whatsapp", sender=phone, text=text, sender_name=name, synthetic=True,
                              files=[{"filename": file.filename or "", "data": data, "duration_ms": duration_ms, "waveform": waveform}])


@router.get("/simulator/outbox")
def demo_outbox(_: User = Depends(require("conversations.reply", "ai.playground")), db: Session = Depends(get_db)):
    if get_settings().app_mode != "demo":
        return {"items": []}
    rows = db.scalars(select(DemoOutbox).order_by(DemoOutbox.created_at.desc()).limit(10)).all()
    return {"items": [{"channel": r.channel, "recipient": r.recipient, "body": r.body, "created_at": r.created_at.isoformat()} for r in rows]}


# ---------------------------------------------------------------- WhatsApp webhook (public, signature-protected)
@webhook_router.get("/webhooks/whatsapp")
def whatsapp_verify(request: Request):
    p = request.query_params
    if whatsapp.verify_subscription(p.get("hub.mode"), p.get("hub.verify_token"), get_settings().whatsapp_verify_token):
        return Response(content=p.get("hub.challenge", ""), media_type="text/plain")
    raise HTTPException(403, "Verification failed")


def _process_whatsapp(payload: dict) -> None:
    db = SessionLocal()
    try:
        messages, statuses = whatsapp.parse_webhook(payload)
        for s in statuses:
            m = db.scalar(select(Message).where(Message.external_id == s.external_id))
            if m:
                if m.delivery_status != "read" and (m.delivery_status != "delivered" or s.status == "read"):
                    if s.status in ("read", "delivered", "failed") or (s.status == "sent" and m.delivery_status != "failed"):
                        m.delivery_status = s.status
            else:
                apply_receipt(db, s.external_id, s.status)
        db.commit()
        for m in messages:
            files = []
            if m.media_id and m.type in ("image", "document", "audio"):
                s = get_settings()
                try:
                    data = whatsapp.download_media(m.media_id, s.whatsapp_access_token, s.whatsapp_graph_version, max(media.MAX_BYTES.values()))
                    files = [{"filename": m.type, "data": data, "external_media_id": m.media_id}]
                except ValueError:
                    log.warning("could not download %s for message %s", m.type, m.external_id)
            text = m.text or ("" if files else f"[{m.type} received, but the file could not be fetched]")
            try:
                svc.handle_inbound(db, channel="whatsapp", sender=m.sender, text=text, sender_name=m.sender_name, external_id=m.external_id, files=files or None)
            except Exception:  # noqa: BLE001
                db.rollback()
                log.exception("failed to process WhatsApp message %s", m.external_id)
    finally:
        db.close()


@webhook_router.post("/webhooks/whatsapp")
async def whatsapp_webhook(request: Request, background: BackgroundTasks):
    s = get_settings()
    if not s.whatsapp_app_secret:
        raise HTTPException(503, "WhatsApp integration is not configured")
    if int(request.headers.get("content-length") or 0) > 2_000_000:  # Meta's messages are small: refuse a huge body before reading it
        raise HTTPException(413, "Request too large")
    raw = await request.body()
    if not whatsapp.verify_signature(s.whatsapp_app_secret, raw, request.headers.get("X-Hub-Signature-256")):
        raise HTTPException(401, "Invalid signature")
    try:
        payload = json.loads(raw)
    except ValueError:
        raise HTTPException(400, "Invalid JSON") from None
    background.add_task(_process_whatsapp, payload)  # acknowledge fast; Meta retries on slow responses
    return {"status": "received"}


WS_RECHECK_SECONDS = 5  # a revoked session's socket is closed within this long (read from the database, so any process notices)


@webhook_router.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    """Needs a one-time ticket from POST /auth/ws-ticket, offered as the subprotocol pair ("bearer", ticket). The long-lived
    access token and the query string are never accepted here."""
    protocols = ws.scope.get("subprotocols", [])
    if len(protocols) != 2 or protocols[0] != "bearer":
        await ws.close(code=4401)
        return
    allowed_by_event = {
        "conversation.updated": ("conversations.view",),
        "notification.created": ("conversations.view",),
        "governance.updated": ("governance.manage", "ai.view"),
        "settings.updated": ("settings.manage",),
    }

    def grant(user):
        from app.api.deps import patient_scope
        if patient_scope(user) not in ("demo", "all"):
            ws.state.allowed = set()
            return
        ws.state.allowed = {key for key, perms in allowed_by_event.items() if any(has_permission(user.role.permissions or [], p) for p in perms)}

    def open_session():
        with SessionLocal() as db:
            found = sessions.redeem_ws_ticket(db, protocols[1])
            if not found:
                return None
            grant(found[0])
            return found[1].id

    def still_valid(sid: str):
        with SessionLocal() as db:
            sess = db.get(AuthSession, sid)
            found = sessions.session_user(db, sid, sess.user_id, touch=False) if sess else None
            if not found:
                return False
            grant(found[0])  # rights follow the role as it is now
            return True

    sid = await asyncio.to_thread(open_session)
    if not sid:
        await ws.close(code=4401)
        return
    await hub.connect(ws)
    try:
        while True:
            try:
                await asyncio.wait_for(ws.receive_text(), timeout=WS_RECHECK_SECONDS)
            except asyncio.TimeoutError:
                pass
            if not await asyncio.to_thread(still_valid, sid):
                await ws.close(code=4401)
                break
    except WebSocketDisconnect:
        pass
    finally:
        hub.disconnect(ws)


@router.post("/conversations/{conv_id}/pin")
def pin_conversation(conv_id: str, user: User = Depends(require("conversations.view")), db: Session = Depends(get_db)):
    from app.services import chat_state
    c = get_or_404(db, Conversation, conv_id)
    chat_state.set_pin(db, c.id, user.id, True)
    db.commit()
    return {"pinned": True}


@router.post("/conversations/{conv_id}/unpin")
def unpin_conversation(conv_id: str, user: User = Depends(require("conversations.view")), db: Session = Depends(get_db)):
    from app.services import chat_state
    c = get_or_404(db, Conversation, conv_id)
    chat_state.set_pin(db, c.id, user.id, False)
    db.commit()
    return {"pinned": False}


@router.post("/messages/{message_id}/star")
def star_message(message_id: str, user: User = Depends(require("conversations.view")), db: Session = Depends(get_db)):
    from app.api.deps import visible_threads
    from app.services import chat_state
    m = get_or_404(db, Message, message_id)
    if not db.scalar(select(Conversation.id).where(Conversation.id == m.conversation_id, visible_threads(user))):
        raise HTTPException(404, "Not found")
    chat_state.set_star(db, m.id, user.id, True)
    db.commit()
    return {"starred": True}


@router.post("/messages/{message_id}/unstar")
def unstar_message(message_id: str, user: User = Depends(require("conversations.view")), db: Session = Depends(get_db)):
    from app.services import chat_state
    m = get_or_404(db, Message, message_id)
    chat_state.set_star(db, m.id, user.id, False)
    db.commit()
    return {"starred": False}


@router.get("/messages/starred")
def starred_messages(user: User = Depends(require("conversations.view")), db: Session = Depends(get_db)):
    """The messages this person starred, newest first, only from conversations they may see."""
    from app.api.deps import visible_threads
    rows = db.execute(select(Message, Conversation, Contact).join(MessageStar, MessageStar.message_id == Message.id)
                      .join(Conversation, Conversation.id == Message.conversation_id).join(Contact, Contact.id == Conversation.contact_id)
                      .where(MessageStar.user_id == user.id, visible_threads(user)).order_by(MessageStar.created_at.desc()).limit(100)).all()
    return {"items": [{"id": m.id, "conversation_id": c.id, "patient": ct.display_name or ct.phone, "direction": m.direction, "body": m.body[:300], "created_at": m.created_at.isoformat()} for m, c, ct in rows]}


class ShareIn(BaseModel):
    kind: Literal["location", "contact", "poll", "event"]
    idempotency_key: str = Field(default="", max_length=80)
    note: bool = False
    data: dict = Field(default_factory=dict)


@router.post("/conversations/{conv_id}/share")
def share(conv_id: str, body: ShareIn, user: User = Depends(require("conversations.reply")), db: Session = Depends(get_db)):
    """Share a location, a contact, a poll or an event. It goes out as a normal message, so every rule for messages applies:
    the 24-hour window, blocked contacts, take-over and delivery status. Meta has no native poll or event message, so those are text."""
    from app.services import chat_state
    text, details = chat_state.share_text(body.kind, body.data)
    token = svc.NATIVE_SHARE.set(details if details.get("kind") in ("location", "contact") and not body.note else None)  # a real map pin or contact card
    try:
        out = send_message(conv_id, MessageIn(body=text, idempotency_key=body.idempotency_key, note=body.note), user, db)
    finally:
        svc.NATIVE_SHARE.reset(token)
    m = db.get(Message, out["id"])
    m.meta = {**(m.meta or {}), "share": details}
    db.commit()
    return msg_out(m)
