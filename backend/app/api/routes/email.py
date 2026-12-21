"""Email a member of staff writes to one patient, with templates and a personal signature.

This sends only. Receiving mail into a shared mailbox is not built. Recipients must be patients in the directory, so
the screen cannot be used to send data to an arbitrary address. Delivery follows the same switch as bulk sending:
simulated unless it has been deliberately turned on.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import Page, get_or_404, require
from app.core.security import has_permission
from app.db.models import Contact, EmailMessage, EmailSignature, EmailTemplate, User
from app.db.session import get_db
from app.services import outbound
from app.services.common import audit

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


def _message(m: EmailMessage, staff: dict[str, str]) -> dict:
    return {"id": m.id, "contact_id": m.contact_id, "contact_name": m.contact.display_name or m.address,
            "address": m.address, "subject": m.subject, "body": m.body, "status": m.status, "error": m.error,
            "written_by": staff.get(m.created_by, ""), "created_at": m.created_at.isoformat()}


def _staff(db: Session) -> dict[str, str]:
    return dict(db.execute(select(User.id, User.full_name)).all())


class SendIn(BaseModel):
    contact_id: str
    subject: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=20_000)
    idempotency_key: str = Field(min_length=8, max_length=64)  # generated once per composed message
    _subject = field_validator("subject")(classmethod(_one_line))


@router.post("/messages", status_code=201)
def send(body: SendIn, user: User = Depends(writer), db: Session = Depends(get_db)):
    contact = get_or_404(db, Contact, body.contact_id)
    if not contact.email:
        raise HTTPException(422, "This patient has no email address")
    if contact.email_consent == "opted_out":
        raise HTTPException(409, "This patient refused email")
    existing = db.scalar(select(EmailMessage).where(EmailMessage.idempotency_key == body.idempotency_key))
    if existing:
        if existing.created_by != user.id:
            raise HTTPException(409, "Please compose the message again")
        return _message(existing, _staff(db))
    signed = db.get(EmailSignature, user.id)
    text = body.body.rstrip() + (f"\n\n-- \n{signed.body}" if signed and signed.body else "")
    m = EmailMessage(contact_id=contact.id, address=contact.email, subject=body.subject, body=text, status="sending",
                     idempotency_key=body.idempotency_key, created_by=user.id)
    db.add(m)
    db.commit()  # recorded before anything can leave, so a crash never hides a message
    try:
        result = outbound.transmit("email", contact, m.subject, m.body, "direct", None)
    except Exception as exc:  # noqa: BLE001 - shown to the writer as a failed message
        result = {"status": "failed", "error": type(exc).__name__}
    m.status, m.error = result["status"], (result.get("error") or "")[:300]
    audit(db, user, "email.send", "email_message", m.id, {"contact_id": contact.id, "status": m.status})
    db.commit()
    return _message(m, _staff(db))


@router.get("/messages")
def messages(page: Page = Depends(), user: User = Depends(writer), db: Session = Depends(get_db)):
    """Your own messages. Supervisors and administrators see everyone's."""
    stmt = select(EmailMessage)
    granted = user.role.permissions or []
    if not (has_permission(granted, "sla.supervise") or has_permission(granted, "settings.manage")):
        stmt = stmt.where(EmailMessage.created_by == user.id)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.order_by(EmailMessage.created_at.desc()).limit(page.limit).offset(page.offset)).all()
    staff = _staff(db)
    return {"items": [_message(m, staff) for m in rows], "total": total}
