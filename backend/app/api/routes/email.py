"""Staff email: shared mailboxes, threads, drafts, scheduling, attachments, templates and signatures.

A new message goes to a patient chosen from the directory or to a typed address. Typed addresses are checked against the suppression list
and opted-out patients, and every send is audited. A reply goes to whoever wrote. Delivery is simulated unless
it has been deliberately turned on (services/mail.py).
"""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage as Mime
from statistics import median
from typing import Literal

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import Page, get_or_404, require
from app.core.config import get_settings
from app.core.security import has_permission, utcnow
from app.db.models import (Contact, Department, EmailSuppression, EmailAttachment, EmailMessage, EmailSignature, EmailTemplate, EmailThread,
                           Mailbox, User)
from app.db.session import get_db
from app.services import mail
from app.services.common import audit, notify

router = APIRouter(prefix="/email", tags=["email"])
writer = require("conversations.reply")


def _one_line(cls, v: str) -> str:
    if "\n" in v or "\r" in v:
        raise ValueError("A subject is one line")
    return v.strip()


class TemplateIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    subject: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=20_000)
    subject_fr: str = Field(default="", max_length=200)
    body_fr: str = Field(default="", max_length=20_000)
    _subjects = field_validator("subject", "subject_fr")(classmethod(_one_line))


def _template(t: EmailTemplate) -> dict:
    return {"id": t.id, "name": t.name, "subject": t.subject, "body": t.body, "subject_fr": t.subject_fr, "body_fr": t.body_fr}


def _save(db: Session, user: User, t: EmailTemplate, body: TemplateIn, action: str) -> dict:
    for key, value in body.model_dump().items():
        setattr(t, key, value)
    db.add(t)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "A template with this name exists") from None
    audit(db, user, action, "email_template", t.id, {"name": t.name})
    db.commit()
    return _template(t)


@router.get("/templates")
def templates(_: User = Depends(require("conversations.reply", "settings.manage")), db: Session = Depends(get_db)):
    return {"items": [_template(t) for t in db.scalars(select(EmailTemplate).order_by(EmailTemplate.name))]}


@router.post("/templates", status_code=201)
def create_template(body: TemplateIn, user: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
    return _save(db, user, EmailTemplate(), body, "email_template.create")


@router.put("/templates/{template_id}")
def update_template(template_id: str, body: TemplateIn, user: User = Depends(require("settings.manage")),
                    db: Session = Depends(get_db)):
    return _save(db, user, get_or_404(db, EmailTemplate, template_id), body, "email_template.update")


@router.delete("/templates/{template_id}", status_code=204)
def delete_template(template_id: str, user: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
    t = get_or_404(db, EmailTemplate, template_id)
    audit(db, user, "email_template.delete", "email_template", t.id, {"name": t.name})
    db.delete(t)
    db.commit()


class SignatureIn(BaseModel):
    body: str = Field(max_length=1000)


@router.get("/signature")
def signature(user: User = Depends(writer), db: Session = Depends(get_db)):
    row = db.get(EmailSignature, user.id)
    return {"body": row.body if row else ""}


@router.put("/signature")
def set_signature(body: SignatureIn, user: User = Depends(writer), db: Session = Depends(get_db)):
    row = db.get(EmailSignature, user.id) or EmailSignature(user_id=user.id)
    row.body = body.body.strip()
    db.add(row)
    db.commit()
    return {"body": row.body}


@router.get("/recipients")
def recipients(q: str = Query("", max_length=100), _: User = Depends(writer), db: Session = Depends(get_db)):
    """Patients who can be emailed: they have an address and have not refused."""
    stmt = select(Contact).where(Contact.email.is_not(None), Contact.email != "", Contact.email_consent != "opted_out")
    if q.strip():
        like = f"%{q.strip()}%"
        stmt = stmt.where(or_(Contact.display_name.ilike(like), Contact.email.ilike(like), Contact.phone.ilike(like)))
    return {"items": [{"id": c.id, "name": c.display_name or c.phone or c.email, "email": c.email,
                       "language": c.preferred_language} for c in db.scalars(stmt.order_by(Contact.display_name).limit(20))]}


# ---------------------------------------------------------------- who may see what
def _sees_all(user: User) -> bool:
    granted = user.role.permissions or []
    return has_permission(granted, "sla.supervise") or has_permission(granted, "settings.manage")


def _visible(user: User):
    """Threads in a mailbox of the user's department (or of no department), assigned to them, or started by them."""
    if _sees_all(user):
        return EmailThread.id.is_not(None)
    boxes = select(Mailbox.id)
    if user.department_id:
        boxes = boxes.where(or_(Mailbox.department_id.is_(None), Mailbox.department_id == user.department_id))
    return or_(EmailThread.mailbox_id.in_(boxes), EmailThread.assigned_user_id == user.id, EmailThread.created_by == user.id)


def _thread(db: Session, user: User, thread_id: str) -> EmailThread:
    t = db.scalar(select(EmailThread).where(EmailThread.id == thread_id, _visible(user)))
    if t is None:
        raise HTTPException(404, "Not found")
    return t


def _staff(db: Session) -> dict[str, str]:
    return dict(db.execute(select(User.id, User.full_name)).all())


def _message(db: Session, m: EmailMessage, staff: dict[str, str]) -> dict:
    files = db.scalars(select(EmailAttachment).where(EmailAttachment.message_id == m.id).order_by(EmailAttachment.created_at))
    return {"id": m.id, "thread_id": m.thread_id, "direction": m.direction, "contact_id": m.contact_id,
            "contact_name": (m.contact.display_name if m.contact else "") or (m.from_address if m.direction == "in" else m.address),
            "from_address": m.from_address, "address": m.address, "cc": m.cc or [], "bcc": m.bcc or [], "subject": m.subject,
            "body": m.body, "html": mail.render_html(m.body), "status": m.status, "error": m.error, "attempts": m.attempts,
            "schedule_at": m.schedule_at.isoformat() if m.schedule_at else None, "written_by": staff.get(m.created_by, ""),
            "attachments": [{"id": a.id, "filename": a.filename, "size": a.size} for a in files],
            "created_at": m.created_at.isoformat()}


def _thread_out(t: EmailThread, staff: dict[str, str], boxes: dict[str, str]) -> dict:
    return {"id": t.id, "subject": t.subject, "status": t.status, "mailbox_id": t.mailbox_id, "mailbox": boxes.get(t.mailbox_id, ""),
            "contact_id": t.contact_id, "contact_name": (t.contact.display_name or t.contact.phone) if t.contact else "",
            "assigned_user_id": t.assigned_user_id, "assigned_to": staff.get(t.assigned_user_id, ""), "category": t.category,
            "tags": t.tags or [], "unread": t.unread, "last_at": t.last_at.isoformat()}


def _boxes(db: Session) -> dict[str, str]:
    return dict(db.execute(select(Mailbox.id, Mailbox.name)).all())


# ---------------------------------------------------------------- mailboxes
class MailboxIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    address: str = Field(max_length=200, pattern=mail.ADDRESS.pattern)
    department_id: str | None = None
    is_active: bool = True


def _box(b: Mailbox) -> dict:
    return {"id": b.id, "name": b.name, "address": b.address, "department_id": b.department_id, "is_active": b.is_active}


@router.get("/mailboxes")
def mailboxes(user: User = Depends(require("conversations.reply", "settings.manage")), db: Session = Depends(get_db)):
    rows = db.scalars(select(Mailbox).order_by(Mailbox.name)).all()
    if not _sees_all(user):
        rows = [b for b in rows if not b.department_id or not user.department_id or b.department_id == user.department_id]
    return {"items": [_box(b) for b in rows]}


def _save_box(db: Session, user: User, box: Mailbox, body: MailboxIn) -> dict:
    if body.department_id:
        get_or_404(db, Department, body.department_id)
    box.name, box.address, box.department_id, box.is_active = body.name.strip(), body.address.lower(), body.department_id, body.is_active
    db.add(box)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "A mailbox with this name or address exists") from None
    audit(db, user, "mailbox.save", "mailbox", box.id, {"name": box.name})
    db.commit()
    return _box(box)


@router.post("/mailboxes", status_code=201)
def create_mailbox(body: MailboxIn, user: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
    return _save_box(db, user, Mailbox(), body)


@router.put("/mailboxes/{mailbox_id}")
def update_mailbox(mailbox_id: str, body: MailboxIn, user: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
    return _save_box(db, user, get_or_404(db, Mailbox, mailbox_id), body)


class IncomingIn(BaseModel):
    mailbox_id: str
    sender: str = Field(max_length=200, pattern=mail.ADDRESS.pattern)
    subject: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=20_000)
    _subject = field_validator("subject")(classmethod(_one_line))


@router.get("/delivery")
def delivery_state(_: User = Depends(writer)):
    """What will really happen to an email sent now, and why, in plain words. Never returns a value of a setting."""
    s = get_settings()
    why = []
    if s.app_mode == "demo":
        why.append("APP_MODE is demo. Use sandbox to send real email")
    if not s.outbound_bulk_enabled:
        why.append("OUTBOUND_BULK_ENABLED is not true on the server")
    if not (s.smtp_host and s.smtp_from):
        why.append("No mail service is set: add EMAIL_API_PROVIDER, EMAIL_API_KEY and SMTP_FROM, or SMTP_HOST and SMTP_FROM")
    incoming = bool(s.imap_host and s.imap_user) and s.app_mode != "demo"
    return {"sending_live": not why, "why_not": why, "incoming_live": incoming,
            "via": s.smtp_host[4:] if s.smtp_host.startswith("api:") else ("smtp" if s.smtp_host else "")}


@router.post("/simulate-incoming")
def simulate_incoming(body: IncomingIn, user: User = Depends(require("conversations.reply", "ai.playground")),
                      db: Session = Depends(get_db)):
    """Stand-in for a mail server, for demonstrations and training. Not available in production."""
    if get_settings().app_mode == "production":
        raise HTTPException(404, "Not available")
    box = get_or_404(db, Mailbox, body.mailbox_id)
    mime = Mime()
    mime["From"], mime["To"], mime["Subject"], mime["Message-ID"] = body.sender, box.address, body.subject, f"<sim-{uuid.uuid4().hex}@local>"
    mime.set_content(body.body)
    outcome = mail.receive(db, box, mime.as_bytes())
    db.commit()
    return {"outcome": outcome}


# ---------------------------------------------------------------- threads
@router.get("/threads")
def threads(folder: Literal["inbox", "mine", "sent", "drafts", "scheduled", "closed", "problems"] = "inbox",
            mailbox_id: str | None = None, q: str = Query("", max_length=100), tag: str = Query("", max_length=40),
            page: Page = Depends(), user: User = Depends(writer), db: Session = Depends(get_db)):
    def has(*conditions):
        return EmailThread.id.in_(select(EmailMessage.thread_id).where(*conditions))

    by_folder = {
        "inbox": (EmailThread.status == "open", has(EmailMessage.direction == "in")),
        "mine": (EmailThread.status == "open", EmailThread.assigned_user_id == user.id),
        "sent": (has(EmailMessage.status.in_(("sent", "simulated", "sending"))),),
        "drafts": (has(EmailMessage.status == "draft", EmailMessage.created_by == user.id),),
        "scheduled": (has(EmailMessage.status == "scheduled"),),
        "closed": (EmailThread.status == "closed",),
        "problems": (has(EmailMessage.status.in_(("failed", "bounced", "unknown"))),),
    }
    readable = or_(EmailMessage.status != "draft", EmailMessage.created_by == user.id)
    stmt = select(EmailThread).where(_visible(user), has(readable), *by_folder[folder])
    if mailbox_id:
        stmt = stmt.where(EmailThread.mailbox_id == mailbox_id)
    if q.strip():
        like = f"%{q.strip()}%"
        people = select(Contact.id).where(or_(Contact.display_name.ilike(like), Contact.email.ilike(like), Contact.phone.ilike(like)))
        text_found = has(readable, or_(EmailMessage.body.ilike(like), EmailMessage.from_address.ilike(like),
                                       EmailMessage.address.ilike(like)))
        stmt = stmt.where(or_(EmailThread.subject.ilike(like), EmailThread.contact_id.in_(people), text_found))
    rows = db.scalars(stmt.order_by(EmailThread.last_at.desc()).limit(1000)).all()
    if tag:
        rows = [t for t in rows if tag in (t.tags or [])]
    staff, boxes = _staff(db), _boxes(db)
    return {"items": [_thread_out(t, staff, boxes) for t in rows[page.offset:page.offset + page.limit]], "total": len(rows)}


@router.get("/threads/{thread_id}")
def thread(thread_id: str, user: User = Depends(writer), db: Session = Depends(get_db)):
    t = _thread(db, user, thread_id)
    rows = db.scalars(select(EmailMessage).where(EmailMessage.thread_id == t.id, or_(
        EmailMessage.status != "draft", EmailMessage.created_by == user.id)).order_by(EmailMessage.created_at, EmailMessage.id)).all()
    staff = _staff(db)
    out = {**_thread_out(t, staff, _boxes(db)), "messages": [_message(db, m, staff) for m in rows]}
    if t.unread:
        t.unread = False
        db.commit()
    return out


class ThreadPatch(BaseModel):
    assigned_user_id: str | None = None
    status: Literal["open", "closed"] | None = None
    category: str | None = Field(default=None, max_length=60)
    tags: list[str] | None = Field(default=None, max_length=10)


@router.patch("/threads/{thread_id}")
def update_thread(thread_id: str, body: ThreadPatch, user: User = Depends(writer), db: Session = Depends(get_db)):
    t = _thread(db, user, thread_id)
    changes = body.model_dump(exclude_unset=True)
    if "assigned_user_id" in changes:
        owner = changes["assigned_user_id"]
        if t.assigned_user_id and t.assigned_user_id != user.id and not _sees_all(user):
            raise HTTPException(409, "Another member of staff owns this email")
        if owner:
            target = db.get(User, owner)
            if not target or not target.is_active or not has_permission(target.role.permissions or [], "conversations.reply"):
                raise HTTPException(422, "This person cannot answer email")
            if owner != user.id:
                notify(db, owner, "email", "An email was assigned to you", t.subject[:200], link=f"/email?thread={t.id}",
                       entity_type="email_thread", entity_id=t.id)
        t.assigned_user_id = owner
    if changes.get("status"):
        t.status = changes["status"]
    if changes.get("category") is not None:
        t.category = changes["category"].strip()
    if changes.get("tags") is not None:
        t.tags = list(dict.fromkeys(x.strip()[:40] for x in changes["tags"] if x.strip()))
    audit(db, user, "email.thread", "email_thread", t.id, changes)
    db.commit()
    return _thread_out(t, _staff(db), _boxes(db))


# ---------------------------------------------------------------- writing
class DraftIn(BaseModel):
    contact_id: str | None = None
    to: str | None = Field(default=None, max_length=200)  # a typed address, for someone who is not a patient in the directory
    thread_id: str | None = None  # a reply
    mailbox_id: str | None = None
    cc: list[str] = Field(default_factory=list, max_length=10)
    bcc: list[str] = Field(default_factory=list, max_length=10)
    subject: str = Field(default="", max_length=200)
    body: str = Field(default="", max_length=20_000)
    _subject = field_validator("subject")(classmethod(_one_line))


def _checked_address(db: Session, raw: str) -> str:
    """A typed address is allowed to anyone, but never to an address that was unsubscribed, bounced or blocked, nor to a patient who refused email."""
    a = (raw or "").strip().lower()
    if not mail.ADDRESS.match(a) or len(a) > 200:
        raise HTTPException(422, f"This is not a valid email address: {a[:80]}")
    if db.scalar(select(EmailSuppression.id).where(EmailSuppression.email == a)):
        raise HTTPException(409, "This address asked not to receive email, or its mailbox does not exist")
    if db.scalar(select(Contact.id).where(func.lower(Contact.email) == a, Contact.email_consent == "opted_out")):
        raise HTTPException(409, "This patient refused email")
    return a


def _copies(db: Session, addresses: list[str]) -> list[str]:
    clean = list(dict.fromkeys(a.strip().lower() for a in addresses if a.strip()))
    return [_checked_address(db, a) for a in clean]


def _fill(db: Session, user: User, m: EmailMessage, body: DraftIn) -> None:
    """Check the recipient and put the draft's content on the message and its thread."""
    t = _thread(db, user, m.thread_id) if m.thread_id else None
    earlier = []
    if t is not None:
        earlier = db.scalars(select(EmailMessage).where(EmailMessage.thread_id == t.id, EmailMessage.status != "draft",
                                                        EmailMessage.id != m.id).order_by(EmailMessage.created_at)).all()
    if earlier:  # a reply goes to whoever wrote last, or else to whoever was written to first
        incoming = [x for x in earlier if x.direction == "in"]
        m.address = incoming[-1].from_address if incoming else earlier[0].address
        m.contact_id, m.in_reply_to = t.contact_id, (incoming or earlier)[-1].message_id
    else:  # a new conversation
        contact = db.get(Contact, body.contact_id) if body.contact_id else None
        if body.contact_id and contact is None:
            raise HTTPException(404, "Not found")
        m.contact_id, m.address = (contact.id, contact.email or "") if contact else (None, "")
        if contact is None and body.to:  # not chosen from the directory: a typed address
            m.address = _checked_address(db, body.to)
            known = db.scalar(select(Contact.id).where(func.lower(Contact.email) == m.address, Contact.merged_into_id.is_(None)).limit(1))
            m.contact_id = known  # a patient who happens to have this address keeps their history
        if body.mailbox_id:
            box = get_or_404(db, Mailbox, body.mailbox_id)
            if not box.is_active or not (_sees_all(user) or not box.department_id or not user.department_id
                                         or box.department_id == user.department_id):
                raise HTTPException(403, "You cannot write from this mailbox")
        if t is None:
            t = EmailThread(subject=body.subject or "(no subject)", created_by=user.id, assigned_user_id=user.id)
        t.mailbox_id, t.contact_id, t.subject = body.mailbox_id, m.contact_id, body.subject or "(no subject)"
        db.add(t)
        db.flush()
        m.thread_id = t.id
    box = db.get(Mailbox, t.mailbox_id) if t.mailbox_id else None
    m.from_address = box.address if box else get_settings().smtp_from
    m.cc, m.bcc = _copies(db, body.cc), _copies(db, body.bcc)
    m.subject, m.body = body.subject, body.body


def _own_draft(db: Session, user: User, message_id: str) -> EmailMessage:
    m = db.scalar(select(EmailMessage).where(EmailMessage.id == message_id, EmailMessage.created_by == user.id))
    if m is None:
        raise HTTPException(404, "Not found")
    if m.status != "draft":
        raise HTTPException(409, "This message is no longer a draft")
    return m


def _new_draft(user: User, thread_id: str | None, key: str) -> EmailMessage:
    return EmailMessage(thread_id=thread_id, direction="out", status="draft", address="", subject="", body="",
                        created_by=user.id, idempotency_key=key, message_id=f"<{uuid.uuid4().hex}@micei.local>")


@router.post("/drafts", status_code=201)
def create_draft(body: DraftIn, user: User = Depends(writer), db: Session = Depends(get_db)):
    t = _thread(db, user, body.thread_id) if body.thread_id else None
    m = _new_draft(user, t.id if t else None, uuid.uuid4().hex)
    _fill(db, user, m, body)
    db.add(m)
    db.commit()
    return _message(db, m, _staff(db))


@router.put("/drafts/{message_id}")
def save_draft(message_id: str, body: DraftIn, user: User = Depends(writer), db: Session = Depends(get_db)):
    m = _own_draft(db, user, message_id)
    _fill(db, user, m, body)
    db.commit()
    return _message(db, m, _staff(db))


@router.delete("/drafts/{message_id}", status_code=204)
def delete_draft(message_id: str, user: User = Depends(writer), db: Session = Depends(get_db)):
    m = _own_draft(db, user, message_id)
    thread_id = m.thread_id
    for a in db.scalars(select(EmailAttachment).where(EmailAttachment.message_id == m.id)).all():
        (mail.attachment_dir() / a.id).unlink(missing_ok=True)
        db.delete(a)
    db.flush()  # the files' rows first: they refer to the message
    db.delete(m)
    db.flush()
    if not db.scalar(select(EmailMessage.id).where(EmailMessage.thread_id == thread_id)):
        db.delete(db.get(EmailThread, thread_id))
    db.commit()


@router.post("/drafts/{message_id}/attachments", status_code=201)
def attach(message_id: str, file: UploadFile = File(...), user: User = Depends(writer), db: Session = Depends(get_db)):
    m = _own_draft(db, user, message_id)
    if db.scalar(select(func.count()).select_from(EmailAttachment).where(EmailAttachment.message_id == m.id)) >= mail.MAX_ATTACHMENTS:
        raise HTTPException(409, "A message can carry five files")
    try:
        mail.store_attachment(db, m.id, file.filename or "", file.file.read(mail.MAX_ATTACHMENT + 1))
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None
    db.commit()
    return _message(db, m, _staff(db))


@router.delete("/drafts/{message_id}/attachments/{attachment_id}")
def detach(message_id: str, attachment_id: str, user: User = Depends(writer), db: Session = Depends(get_db)):
    m = _own_draft(db, user, message_id)
    a = db.get(EmailAttachment, attachment_id)
    if a is None or a.message_id != m.id:
        raise HTTPException(404, "Not found")
    (mail.attachment_dir() / a.id).unlink(missing_ok=True)
    db.delete(a)
    db.commit()
    return _message(db, m, _staff(db))


@router.get("/attachments/{attachment_id}")
def download_attachment(attachment_id: str, user: User = Depends(writer), db: Session = Depends(get_db)):
    a = get_or_404(db, EmailAttachment, attachment_id)
    m = db.get(EmailMessage, a.message_id)
    _thread(db, user, m.thread_id)
    if m.status == "draft" and m.created_by != user.id:
        raise HTTPException(404, "Not found")
    audit(db, user, "email.attachment_download", "email_attachment", a.id)
    db.commit()
    # Always a download, never shown in the page: a file from outside must not run in this origin.
    return FileResponse(mail.attachment_dir() / a.id, filename=a.filename, media_type="application/octet-stream",
                        headers={"X-Content-Type-Options": "nosniff"})


def _sign_and_queue(db: Session, user: User, m: EmailMessage, schedule_at: datetime | None) -> dict:
    if not m.address:
        raise HTTPException(422, "Choose a patient or type an email address")
    if not m.subject.strip() or not m.body.strip():
        raise HTTPException(422, "Write a subject and a message")
    contact = db.get(Contact, m.contact_id) if m.contact_id else None
    if contact is not None and contact.email_consent == "opted_out":
        raise HTTPException(409, "This patient refused email")
    when = None
    if schedule_at:
        when = schedule_at.astimezone(timezone.utc).replace(tzinfo=None) if schedule_at.tzinfo else schedule_at
        if when <= utcnow():
            raise HTTPException(422, "Schedule time must be in the future")
    if not mail.claim(db, m, ("draft",)):
        raise HTTPException(409, "This message is no longer a draft")
    signed = db.get(EmailSignature, user.id)
    if signed and signed.body:
        m.body = m.body.rstrip() + f"\n\n-- \n{signed.body}"
    db.get(EmailThread, m.thread_id).last_at = utcnow()
    if when:
        m.status, m.schedule_at = "scheduled", when
    else:
        mail.deliver(db, m)
    audit(db, user, "email.send", "email_message", m.id, {"contact_id": m.contact_id, "status": m.status, "typed_address": m.contact_id is None})
    db.commit()
    return _message(db, m, _staff(db))


class SendDraftIn(BaseModel):
    schedule_at: datetime | None = None


@router.post("/drafts/{message_id}/send")
def send_draft(message_id: str, body: SendDraftIn, user: User = Depends(writer), db: Session = Depends(get_db)):
    return _sign_and_queue(db, user, _own_draft(db, user, message_id), body.schedule_at)


class SendIn(BaseModel):
    contact_id: str
    subject: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=20_000)
    idempotency_key: str = Field(min_length=8, max_length=64)  # generated once per composed message
    _subject = field_validator("subject")(classmethod(_one_line))


@router.post("/messages", status_code=201)
def send(body: SendIn, user: User = Depends(writer), db: Session = Depends(get_db)):
    """Write and send in one step."""
    contact = get_or_404(db, Contact, body.contact_id)
    if not contact.email:
        raise HTTPException(422, "This patient has no email address")
    if contact.email_consent == "opted_out":
        raise HTTPException(409, "This patient refused email")
    existing = db.scalar(select(EmailMessage).where(EmailMessage.idempotency_key == body.idempotency_key))
    if existing:
        if existing.created_by != user.id:
            raise HTTPException(409, "Please compose the message again")
        return _message(db, existing, _staff(db))
    m = _new_draft(user, None, body.idempotency_key)
    _fill(db, user, m, DraftIn(contact_id=contact.id, subject=body.subject, body=body.body))
    db.add(m)
    db.commit()
    return _sign_and_queue(db, user, m, None)


@router.get("/messages")
def messages(page: Page = Depends(), user: User = Depends(writer), db: Session = Depends(get_db)):
    """Your own outgoing messages. Supervisors and administrators see everyone's."""
    stmt = select(EmailMessage).where(EmailMessage.direction == "out", EmailMessage.status != "draft")
    if not _sees_all(user):
        stmt = stmt.where(EmailMessage.created_by == user.id)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.order_by(EmailMessage.created_at.desc()).limit(page.limit).offset(page.offset)).all()
    staff = _staff(db)
    return {"items": [_message(db, m, staff) for m in rows], "total": total}


def _own_or_lead(db: Session, user: User, message_id: str) -> EmailMessage:
    m = get_or_404(db, EmailMessage, message_id)
    _thread(db, user, m.thread_id)
    if m.created_by != user.id and not _sees_all(user):
        raise HTTPException(403, "Only the writer or a supervisor can do this")
    return m


@router.post("/messages/{message_id}/retry")
def retry(message_id: str, user: User = Depends(writer), db: Session = Depends(get_db)):
    m = _own_or_lead(db, user, message_id)
    if not mail.claim(db, m, ("failed", "scheduled")):
        raise HTTPException(409, "Only a failed or scheduled message can be sent now")
    m.attempts = 0
    mail.deliver(db, m)
    audit(db, user, "email.retry", "email_message", m.id, {"status": m.status})
    db.commit()
    return _message(db, m, _staff(db))


@router.post("/messages/{message_id}/cancel")
def cancel_scheduled(message_id: str, user: User = Depends(writer), db: Session = Depends(get_db)):
    m = _own_or_lead(db, user, message_id)
    if not mail.claim(db, m, ("scheduled",)):
        raise HTTPException(409, "Only a scheduled message can be cancelled")
    m.status, m.schedule_at = "cancelled", None
    m.error, m.attempts = "Cancelled before sending", mail.MAX_ATTEMPTS
    audit(db, user, "email.cancel", "email_message", m.id)
    db.commit()
    return _message(db, m, _staff(db))


@router.get("/analytics")
def analytics(days: int = Query(30, ge=1, le=366), user: User = Depends(require("sla.supervise", "settings.manage")),
              db: Session = Depends(get_db)):
    """Counts and reply time from the records. No open or click tracking is done."""
    rows = db.scalars(select(EmailMessage).where(EmailMessage.created_at >= utcnow() - timedelta(days=days),
                                                 EmailMessage.status != "draft").order_by(EmailMessage.created_at)).all()
    status: dict[str, int] = {}
    waiting: dict[str, datetime] = {}
    replies: list[float] = []
    for m in rows:
        status[m.status] = status.get(m.status, 0) + 1
        if m.direction == "in":
            waiting.setdefault(m.thread_id, m.created_at)
        elif m.thread_id in waiting:
            replies.append((m.created_at - waiting.pop(m.thread_id)).total_seconds() / 60)
    return {"days": days, "received": status.get("received", 0),
            "outgoing": sum(v for k, v in status.items() if k != "received"), "by_status": status,
            "unanswered": len(waiting), "median_reply_minutes": round(median(replies), 1) if replies else None}
