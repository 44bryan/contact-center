import asyncio
import json
import logging

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request, Response, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import contains_eager
from app.core.security import has_permission
from sqlalchemy.orm import Session

from app.api.deps import Page, current_user, get_or_404, require, user_from_token
from app.channels import whatsapp
from app.core.config import get_settings
from app.db.models import Appointment, AppointmentSlot, Contact, Conversation, ConversationTag, DemoOutbox, Escalation, Message, Ticket, User
from app.db.session import SessionLocal, get_db
from app.services import conversation as svc
from app.services import sla
from app.services.common import hub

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
            "assigned_user_id": c.assigned_user_id, "agent_key": c.agent_key, "last_intent": c.last_intent,
            "language": c.language, "unread": c.unread, "is_test": c.is_test, "is_synthetic": c.is_synthetic,
            "tags": c.tags or [], "created_at": c.created_at.isoformat(), "updated_at": c.updated_at.isoformat(),
            "contact": contact_out(c.contact)}


def msg_out(m: Message) -> dict:
    return {"id": m.id, "direction": m.direction, "sender_type": m.sender_type, "sender_user_id": m.sender_user_id,
            "body": m.body, "delivery_status": m.delivery_status, "meta": m.meta or {}, "created_at": m.created_at.isoformat()}


@router.get("/conversations")
def list_conversations(status: str | None = None, channel: str | None = None, q: str | None = Query(None, max_length=100),
                       mine: bool = False, include_test: bool = False, page: Page = Depends(),
                       user: User = Depends(require("conversations.view")), db: Session = Depends(get_db)):
    stmt = select(Conversation).join(Contact)
    if not include_test:
        stmt = stmt.where(Conversation.is_test.is_(False))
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
    if q:
        like = f"%{q.lower()}%"
        stmt = stmt.where(or_(func.lower(Contact.display_name).like(like), Contact.phone.like(like)))
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    preview = (select(Message.body).where(Message.conversation_id == Conversation.id, Message.direction != "note")
               .order_by(Message.created_at.desc()).limit(1).scalar_subquery())
    rows = db.execute(stmt.options(contains_eager(Conversation.contact)).add_columns(preview)
                      .order_by(Conversation.updated_at.desc(), Conversation.id).limit(page.limit).offset(page.offset))
    rows = rows.all()
    targets = sla.evaluate_many(db, [c for c, _ in rows])
    items = [{**conv_out(c), "last_message": (last or "")[:140], "sla": sla.sla_out(targets.get(c.id))} for c, last in rows]
    return {"total": total, "items": items}


@router.get("/conversations/{conv_id}")
def get_conversation(conv_id: str, _: User = Depends(require("conversations.view")), db: Session = Depends(get_db)):
    c = get_or_404(db, Conversation, conv_id)
    msgs = db.scalars(select(Message).where(Message.conversation_id == c.id).order_by(Message.created_at.desc()).limit(501)).all()
    escs = db.scalars(select(Escalation).where(Escalation.conversation_id == c.id).order_by(Escalation.created_at.desc())).all()
    return {**conv_out(c), "sla": sla.sla_out(sla.evaluate_many(db, [c]).get(c.id)), "messages": [msg_out(m) for m in reversed(msgs[:500])], "has_older": len(msgs) > 500,
            "escalations": [{"id": e.id, "reason": e.reason, "priority": e.priority, "status": e.status,
                             "created_at": e.created_at.isoformat()} for e in escs]}


def _lock_thread(db: Session, conv_id: str) -> Conversation:
    # SQLite lacks SELECT FOR UPDATE. Acquire the write lock before reading ownership.
    if db.get_bind().dialect.name == "sqlite":
        db.execute(update(Conversation).where(Conversation.id == conv_id).values(updated_at=Conversation.updated_at))
    c = db.get(Conversation, conv_id, with_for_update=True)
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
        m = svc.agent_reply(db, c, user, body.body)
    db.commit()
    hub.publish({"type": "conversation.updated", "id": c.id})
    return msg_out(m)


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
def contacts(q: str | None = Query(None, max_length=100), page: Page = Depends(),
             _: User = Depends(require("contacts.view")), db: Session = Depends(get_db)):
    stmt = select(Contact).where(or_(Contact.phone.is_(None), ~Contact.phone.like("pg:%")))
    if q:
        like = f"%{q.lower()}%"
        stmt = stmt.where(or_(func.lower(Contact.display_name).like(like), Contact.phone.like(like)))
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
                m.delivery_status = s.status
        db.commit()
        for m in messages:
            text = m.text or f"[{m.type} message received — media handling is not enabled yet]"
            try:
                svc.handle_inbound(db, channel="whatsapp", sender=m.sender, text=text, sender_name=m.sender_name, external_id=m.external_id)
            except Exception:  # noqa: BLE001
                db.rollback()
                log.exception("failed to process WhatsApp message %s", m.external_id)
    finally:
        db.close()


@webhook_router.post("/webhooks/whatsapp")
async def whatsapp_webhook(request: Request, background: BackgroundTasks):
    s = get_settings()
    raw = await request.body()
    if not s.whatsapp_app_secret:
        raise HTTPException(503, "WhatsApp integration is not configured")
    if not whatsapp.verify_signature(s.whatsapp_app_secret, raw, request.headers.get("X-Hub-Signature-256")):
        raise HTTPException(401, "Invalid signature")
    try:
        payload = json.loads(raw)
    except ValueError:
        raise HTTPException(400, "Invalid JSON") from None
    background.add_task(_process_whatsapp, payload)  # acknowledge fast; Meta retries on slow responses
    return {"status": "received"}


@webhook_router.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    protocols = ws.scope.get("subprotocols", [])
    # Older callers supplied the token as a query parameter. Never fall back when a protocol was offered.
    if protocols and (len(protocols) != 2 or protocols[0] != "bearer"):
        await ws.close(code=4401)
        return
    token = protocols[1] if protocols else ws.query_params.get("token", "")

    def authorized():
        with SessionLocal() as db:
            user = user_from_token(db, token)
            if not user:
                return False
            allowed = {
                "conversation.updated": ("conversations.view",),
                "notification.created": ("conversations.view",),
                "governance.updated": ("governance.manage", "ai.view"),
                "settings.updated": ("settings.manage",),
            }
            ws.state.allowed = {key for key, perms in allowed.items()
                                if any(has_permission(user.role.permissions or [], p) for p in perms)}
            return True

    if not await asyncio.to_thread(authorized):
        await ws.close(code=4401)
        return
    await hub.connect(ws)
    try:
        while True:
            try:
                await asyncio.wait_for(ws.receive_text(), timeout=60)
            except asyncio.TimeoutError:
                pass
            if not await asyncio.to_thread(authorized):
                await ws.close(code=4401)
                break
    except WebSocketDisconnect:
        pass
    finally:
        hub.disconnect(ws)
