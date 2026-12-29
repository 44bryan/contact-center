"""Patient records: create, correct, tag, find duplicates and merge them. Administrative data only, never clinical."""
from typing import Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.api.deps import Page, get_or_404, require
from app.api.routes.conversations import contact_out
from app.db.models import AuditLog, Contact, FollowUpTask, User
from app.db.session import get_db
from app.services import accounts, contact_import, contact_points as cp, patients
from app.services.common import audit

router = APIRouter(tags=["patients"])
PHONE = r"^\+?\d{8,15}$"
MAIL = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


def full_out(c: Contact) -> dict:
    return {**contact_out(c), "email": c.email, "email_consent": c.email_consent, "preferred_channel": c.preferred_channel,
            "notes": c.notes, "created_at": c.created_at.isoformat()}


class ContactIn(BaseModel):
    display_name: str = Field(min_length=2, max_length=160)
    phone: str | None = Field(default=None, pattern=PHONE)
    email: str | None = Field(default=None, max_length=200, pattern=MAIL)
    preferred_language: Literal["en", "fr"] | None = None
    preferred_channel: Literal["", "whatsapp", "sms", "email", "voice"] = ""
    patient_ref: str | None = Field(default=None, max_length=60)
    tags: list[str] = Field(default_factory=list, max_length=20)
    notes: str = Field(default="", max_length=4000)


class ContactPatch(BaseModel):
    display_name: str | None = Field(default=None, min_length=2, max_length=160)
    phone: str | None = Field(default=None, pattern=PHONE)
    email: str | None = Field(default=None, max_length=200, pattern=MAIL)
    preferred_language: Literal["en", "fr"] | None = None
    preferred_channel: Literal["", "whatsapp", "sms", "email", "voice"] | None = None
    patient_ref: str | None = Field(default=None, max_length=60)
    consent_status: Literal["unknown", "opted_in", "opted_out"] | None = None
    email_consent: Literal["unknown", "opted_in", "opted_out"] | None = None
    consent_note: str = Field(default="", max_length=300)  # where the patient gave or withdrew consent
    tags: list[str] | None = Field(default=None, max_length=20)
    notes: str | None = Field(default=None, max_length=4000)


def clean_tags(tags: list[str]) -> list[str]:
    return sorted({t.strip().lower()[:40] for t in tags if t.strip()})


@router.post("/contacts", status_code=201)
def create_contact(body: ContactIn, user: User = Depends(require("contacts.manage")), db: Session = Depends(get_db)):
    if body.phone and cp.owner_of_phone(db, body.phone):
        raise HTTPException(409, "A patient with this phone number already exists")
    c = Contact(display_name=body.display_name.strip(), phone=body.phone, email=body.email.lower() if body.email else None,
                preferred_language=body.preferred_language, preferred_channel=body.preferred_channel, patient_ref=body.patient_ref,
                tags=clean_tags(body.tags), notes=body.notes)
    db.add(c)
    db.flush()
    audit(db, user, "contact.create", "contact", c.id, {"fields": sorted(body.model_fields_set)})
    db.commit()
    return full_out(c)


@router.patch("/contacts/{contact_id}")
def update_contact(contact_id: str, body: ContactPatch, user: User = Depends(require("contacts.manage")), db: Session = Depends(get_db)):
    c = get_or_404(db, Contact, contact_id)
    if c.merged_into_id:
        raise HTTPException(409, "This record was merged into another one")
    changed: dict = {}
    for field in body.model_fields_set - {"consent_note", "tags", "email", "consent_status", "email_consent"}:
        value = getattr(body, field)
        if field == "phone" and value and (cp.owner_of_phone(db, value) not in (None, c.id)):
            raise HTTPException(409, "Another patient already has this phone number")
        if value != getattr(c, field):
            setattr(c, field, value.strip() if isinstance(value, str) else value)
            changed[field] = "changed"  # who and which field, never the personal value itself
    if "email" in body.model_fields_set:
        value = body.email.lower() if body.email else None
        if value != c.email:
            c.email, changed["email"] = value, "changed"
    if body.tags is not None and clean_tags(body.tags) != (c.tags or []):
        c.tags, changed["tags"] = clean_tags(body.tags), "changed"
    for field in ("consent_status", "email_consent"):  # a legal fact: keep the old and new answer and where it came from
        value = getattr(body, field)
        if value and value != getattr(c, field):
            changed[field] = {"from": getattr(c, field), "to": value, "source": body.consent_note or "recorded by staff"}
            setattr(c, field, value)
    if changed:
        audit(db, user, "contact.update", "contact", c.id, changed)
    db.commit()
    return full_out(c)


class PointIn(BaseModel):
    kind: Literal["phone", "email"]
    value: str = Field(min_length=3, max_length=200)
    label: str = Field(default="", max_length=40)


@router.get("/contacts/{contact_id}/points")
def list_points(contact_id: str, _: User = Depends(require("contacts.view")), db: Session = Depends(get_db)):
    c = get_or_404(db, Contact, contact_id)
    return {"phone": c.phone, "email": c.email, "items": [cp.point_out(p) for p in cp.points(db, c.id)]}


@router.post("/contacts/{contact_id}/points", status_code=201)
def add_point(contact_id: str, body: PointIn, user: User = Depends(require("contacts.manage")), db: Session = Depends(get_db)):
    c = get_or_404(db, Contact, contact_id)
    if c.merged_into_id:
        raise HTTPException(409, "This record was merged into another one")
    try:
        p = cp.add_point(db, c, body.kind, body.value, body.label)
    except ValueError as exc:
        raise HTTPException(409 if "Another" in str(exc) else 422, str(exc)) from None
    if p is None:
        raise HTTPException(409, "This patient already has it")
    audit(db, user, "contact.point.add", "contact", c.id, {"kind": body.kind})
    db.commit()
    return cp.point_out(p)


@router.delete("/contacts/{contact_id}/points/{point_id}")
def remove_point(contact_id: str, point_id: str, user: User = Depends(require("contacts.manage")), db: Session = Depends(get_db)):
    from app.db.models import ContactPoint
    p = get_or_404(db, ContactPoint, point_id)
    if p.contact_id != contact_id:
        raise HTTPException(404, "Not found")
    db.delete(p)
    audit(db, user, "contact.point.remove", "contact", contact_id, {"kind": p.kind})
    db.commit()
    return {"ok": True}


@router.post("/contacts/{contact_id}/points/{point_id}/primary")
def make_primary(contact_id: str, point_id: str, user: User = Depends(require("contacts.manage")), db: Session = Depends(get_db)):
    """Swap an extra number or email with the main one. Messages and reminders use the main one."""
    from app.db.models import ContactPoint
    c, p = get_or_404(db, Contact, contact_id), get_or_404(db, ContactPoint, point_id)
    if p.contact_id != c.id:
        raise HTTPException(404, "Not found")
    new, field = p.value, ("phone" if p.kind == "phone" else "email")
    old = getattr(c, field)
    db.delete(p)
    db.flush()
    setattr(c, field, new)
    db.flush()
    if old:
        db.add(ContactPoint(contact_id=c.id, kind=p.kind, value=old, label=""))
    audit(db, user, "contact.point.primary", "contact", c.id, {"kind": p.kind})
    db.commit()
    return {"phone": c.phone, "email": c.email, "items": [cp.point_out(x) for x in cp.points(db, c.id)]}


@router.post("/contacts/import")
async def import_contacts(file: UploadFile = File(...), commit: bool = Form(False), user: User = Depends(require("contacts.manage")),
                          db: Session = Depends(get_db)):
    """Preview (commit=false) or save (commit=true) patients from a .csv or .xlsx file. Nothing is sent to anyone."""
    data = await file.read(contact_import.MAX_BYTES + 1)
    try:
        rows = contact_import.read_rows(file.filename or "", data)
        report = contact_import.run(db, rows, commit)
    except ValueError as exc:
        db.rollback()
        raise HTTPException(422, str(exc)) from None
    if commit:
        audit(db, user, "contact.import", "contact", "import", {k: report[k] for k in ("total", "created", "updated", "unchanged", "skipped")})
        db.commit()
    else:
        db.rollback()
    return report


@router.get("/contacts/duplicates")
def duplicates(_: User = Depends(require("contacts.merge")), db: Session = Depends(get_db)):
    return {"groups": patients.find_duplicates(db)}


@router.get("/contacts/{contact_id}/duplicates")
def contact_duplicates(contact_id: str, _: User = Depends(require("contacts.manage", "contacts.merge")), db: Session = Depends(get_db)):
    c = get_or_404(db, Contact, contact_id)
    return {"groups": patients.find_duplicates(db, only=c)}


class MergeIn(BaseModel):
    keep_id: str
    merge_id: str
    acting_password: str = Field(default="", max_length=200)
    confirm: bool = False


@router.post("/contacts/merge")
def merge_contacts(body: MergeIn, user: User = Depends(require("contacts.merge")), db: Session = Depends(get_db)):
    """Fold one record into another. The two must be named, confirmed and verified with the person's own password."""
    if not body.confirm:
        raise HTTPException(422, "Confirm that these two records are the same person")
    accounts.confirm_identity(user, body.acting_password)
    keep, drop = get_or_404(db, Contact, body.keep_id), get_or_404(db, Contact, body.merge_id)
    moved = patients.merge(db, keep, drop)
    audit(db, user, "contact.merge", "contact", keep.id, {"merged": drop.id, "moved": moved})
    db.commit()
    return {"kept": full_out(keep), "moved": moved}


@router.get("/contacts/{contact_id}/profile")
def profile(contact_id: str, user: User = Depends(require("contacts.view")), db: Session = Depends(get_db)):
    """Everything about one patient that staff need beside a conversation: details, consent history and open tasks."""
    c = patients.resolve(db, get_or_404(db, Contact, contact_id))
    history = db.scalars(select(AuditLog).where(AuditLog.entity == "contact", AuditLog.entity_id == c.id,
                                                AuditLog.action.in_(("contact.update", "contact.merge", "contact.create")))
                         .order_by(AuditLog.created_at.desc()).limit(30)).all()
    consent = [{"at": a.created_at.isoformat(), "by": a.actor, "changes": {k: v for k, v in (a.detail or {}).items() if "consent" in k}}
               for a in history if a.action == "contact.update" and any("consent" in k for k in (a.detail or {}))]
    aliases = db.scalars(select(Contact).where(Contact.merged_into_id == c.id)).all()
    tasks = db.scalars(select(FollowUpTask).where(FollowUpTask.contact_id == c.id).order_by(FollowUpTask.status, FollowUpTask.due_at).limit(20)).all()
    from app.api.routes.tasks import task_out
    return {**full_out(c), "consent_history": consent, "also_known_as": [a.merged_phone for a in aliases if a.merged_phone],
            "merged_records": len(aliases), "tasks": [task_out(t) for t in tasks],
            "changes": [{"at": a.created_at.isoformat(), "by": a.actor, "action": a.action, "fields": sorted((a.detail or {}).keys())} for a in history[:10]],
            "can_manage": "contacts.manage" in (user.role.permissions or []) or "*" in (user.role.permissions or [])}


@router.get("/segments")
def segments(_: User = Depends(require("contacts.view")), db: Session = Depends(get_db)):
    """Counted from the records, so the numbers are always real. Each segment can be opened from the contact list."""
    live = Contact.merged_into_id.is_(None), Contact.is_synthetic.is_(False)
    count = lambda *w: db.scalar(select(func.count()).select_from(Contact).where(*live, *w)) or 0  # noqa: E731
    tags = {}
    for (row,) in db.execute(select(Contact.tags).where(*live)):
        for t in row or []:
            tags[t] = tags.get(t, 0) + 1
    return {"items": [
        {"key": "all", "label": "All patients", "count": count()},
        {"key": "opted_in", "label": "Agreed to messages", "count": count(Contact.consent_status == "opted_in")},
        {"key": "opted_out", "label": "Asked not to be messaged", "count": count(Contact.consent_status == "opted_out")},
        {"key": "no_consent", "label": "No consent recorded", "count": count(Contact.consent_status == "unknown")},
        {"key": "french", "label": "Prefer French", "count": count(Contact.preferred_language == "fr")},
        {"key": "english", "label": "Prefer English", "count": count(Contact.preferred_language == "en")},
        {"key": "has_email", "label": "Have an email address", "count": count(Contact.email.is_not(None))},
    ], "tags": [{"tag": t, "count": n} for t, n in sorted(tags.items(), key=lambda x: -x[1])[:30]]}
