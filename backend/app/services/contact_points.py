"""Several phone numbers and emails per patient, and the rule that a phone number belongs to one patient only.

The first phone and the first email stay on the contact (everything else in the system reads them). Others are ContactPoints.
"""
from __future__ import annotations

import re

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.db.models import Contact, ContactPoint

PHONE_RE = re.compile(r"^\+\d{8,15}$")
MAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
SPLIT = re.compile(r"[;,/|\n]+")


def norm_phone(raw: str | None, default_country: str = "237") -> str | None:
    """One written form for a phone number: +<digits>. A bare Cameroon mobile (9 digits starting with 6) gets +237. None if it is not a number."""
    if raw is None:
        return None
    s = str(raw).strip()
    if s.endswith(".0") and s[:-2].isdigit():  # a spreadsheet cell that held a number
        s = s[:-2]
    plus = s.startswith("+")
    digits = re.sub(r"\D", "", s)
    if not plus and digits.startswith("00"):
        digits, plus = digits[2:], True
    if not digits:
        return None
    if not plus and len(digits) == 9 and digits[0] in "62":
        digits = default_country + digits
    out = "+" + digits
    return out if PHONE_RE.match(out) else None


def norm_email(raw: str | None) -> str | None:
    e = (raw or "").strip().lower()
    return e if e and len(e) <= 200 and MAIL_RE.match(e) else None


def split_cell(raw) -> list[str]:
    return [p.strip() for p in SPLIT.split(str(raw)) if p and p.strip()] if raw not in (None, "") else []


def forms(phone: str) -> set[str]:
    d = phone.lstrip("+")
    return {phone, d, "+" + d}


def owner_of_phone(db: Session, phone: str) -> str | None:
    """The id of the patient who already has this number (as main number, old merged number or extra number), or None."""
    f = forms(phone)
    c = db.scalar(select(Contact.id).where(or_(Contact.phone.in_(f), Contact.merged_phone.in_(f))))
    if c:
        return c
    return db.scalar(select(ContactPoint.contact_id).where(ContactPoint.kind == "phone", ContactPoint.value.in_(f)))


def points(db: Session, contact_id: str) -> list[ContactPoint]:
    return list(db.scalars(select(ContactPoint).where(ContactPoint.contact_id == contact_id).order_by(ContactPoint.created_at)))


def point_out(p: ContactPoint) -> dict:
    return {"id": p.id, "kind": p.kind, "value": p.value, "label": p.label}


def add_point(db: Session, contact: Contact, kind: str, value: str, label: str = "") -> ContactPoint | None:
    """Add an extra number or email. Returns None when the patient already has it. Raises ValueError if a phone belongs to someone else."""
    if kind == "phone":
        v = norm_phone(value)
        if not v:
            raise ValueError("This is not a valid phone number")
        owner = owner_of_phone(db, v)
        if owner and owner != contact.id:
            raise ValueError("Another patient already has this phone number")
        if owner == contact.id:
            return None
    else:
        v = norm_email(value)
        if not v:
            raise ValueError("This is not a valid email address")
        if v == (contact.email or "").lower() or db.scalar(select(ContactPoint.id).where(
                ContactPoint.contact_id == contact.id, ContactPoint.kind == "email", ContactPoint.value == v)):
            return None
    p = ContactPoint(contact_id=contact.id, kind=kind, value=v, label=(label or "").strip()[:40])
    db.add(p)
    db.flush()
    return p


def find_by_email(db: Session, email: str) -> Contact | None:
    c = db.scalar(select(Contact).where(Contact.email == email, Contact.merged_into_id.is_(None)).limit(1))
    if c:
        return c
    cid = db.scalar(select(ContactPoint.contact_id).where(ContactPoint.kind == "email", ContactPoint.value == email).limit(1))
    return db.get(Contact, cid) if cid else None
