"""Finding and merging duplicate patient records.

A merge moves every record that points at the duplicate (conversations, appointments, tickets, consent and delivery
history, tasks, ...) to the record that stays. Nothing is deleted: the duplicate remains as a tombstone that remembers its
number, so new messages from it find the surviving record, and an audit entry lists what moved.
"""
from __future__ import annotations

import re
from collections import defaultdict

from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import Base, Contact

STRICTNESS = {"opted_out": 3, "opted_in": 2, "unknown": 1}


def digits(phone: str | None) -> str:
    d = re.sub(r"\D", "", phone or "")
    return d[-9:] if len(d) >= 9 else ""  # compare on the last nine digits, so +237 6.. and 06.. match


def name_key(name: str | None) -> str:
    return " ".join(sorted(re.sub(r"[^a-z ]", "", (name or "").lower().replace("-", " ")).split()))


def find_duplicates(db: Session, only: Contact | None = None) -> list[dict]:
    """Groups of records that look like the same person, with the reason. A person decides; nothing is merged automatically."""
    rows = db.scalars(select(Contact).where(Contact.merged_into_id.is_(None), Contact.is_synthetic.is_(False))).all()
    buckets: dict[tuple[str, str], list[Contact]] = defaultdict(list)
    for c in rows:
        for kind, key in (("same phone number", digits(c.phone)), ("same email address", (c.email or "").lower()),
                          ("same patient reference", (c.patient_ref or "").lower()),
                          ("same name", name_key(c.display_name) if len(name_key(c.display_name)) > 5 else "")):
            if key:
                buckets[(kind, key)].append(c)
    seen: set[frozenset] = set()
    out = []
    for (kind, _), members in buckets.items():
        if len(members) < 2 or (only and only.id not in {m.id for m in members}):
            continue
        ids = frozenset(m.id for m in members)
        if ids in seen:
            continue
        seen.add(ids)
        out.append({"reason": kind, "contacts": [{"id": m.id, "display_name": m.display_name, "phone": m.phone, "email": m.email,
                                                   "created_at": m.created_at.isoformat()} for m in members]})
    return out


def _fk_columns():
    for table in Base.metadata.sorted_tables:
        if table.name == "contacts":
            continue
        for col in table.columns:
            if any(fk.column.table.name == "contacts" and fk.column.name == "id" for fk in col.foreign_keys):
                yield table, col


def merge(db: Session, keep: Contact, drop: Contact) -> dict:
    if keep.id == drop.id:
        raise HTTPException(422, "Choose two different records")
    if keep.merged_into_id or drop.merged_into_id:
        raise HTTPException(409, "One of these records has already been merged")
    if keep.is_synthetic != drop.is_synthetic:
        raise HTTPException(409, "A demonstration record cannot be merged with a real one")
    moved: dict[str, int] = {}
    for table, col in _fk_columns():
        ids = [r[0] for r in db.execute(select(table.c.id).where(col == drop.id)).all()] if "id" in table.c else []
        if not ids:
            continue
        done = 0
        for i in ids:
            try:
                with db.begin_nested():
                    db.execute(update(table).where(table.c.id == i).values({col.name: keep.id}))
                done += 1
            except IntegrityError:  # the survivor already has this one (for example the same campaign): keep a single copy
                db.execute(table.delete().where(table.c.id == i))
        moved[f"{table.name}.{col.name}"] = done
    # What the survivor lacks, it takes from the duplicate. Consent keeps the stricter answer: an opt-out is never lost.
    snapshot = {"display_name": drop.display_name, "phone": drop.phone, "email": drop.email, "patient_ref": drop.patient_ref,
                "consent_status": drop.consent_status, "email_consent": drop.email_consent, "tags": drop.tags or [], "moved": moved}
    for field in ("consent_status", "email_consent"):
        a, b = getattr(keep, field), getattr(drop, field)
        setattr(keep, field, a if STRICTNESS.get(a, 1) >= STRICTNESS.get(b, 1) else b)
    for field in ("display_name", "preferred_language", "patient_ref", "preferred_channel"):
        if not getattr(keep, field) and getattr(drop, field):
            setattr(keep, field, getattr(drop, field))
    if drop.notes:
        keep.notes = f"{keep.notes}\n{drop.notes}".strip()[:4000]
    keep.tags = sorted(set(keep.tags or []) | set(drop.tags or []))
    phone, email = drop.phone, drop.email
    drop.merged_phone, drop.phone, drop.email, drop.merged_into_id, drop.merge_snapshot = phone, None, None, keep.id, snapshot
    db.flush()
    if not keep.phone and phone:
        keep.phone = phone
    if not keep.email and email:
        keep.email = email
    return moved


def resolve(db: Session, contact: Contact) -> Contact:
    """The surviving record for a contact that may have been merged away."""
    seen = 0
    while contact.merged_into_id and seen < 5:
        contact, seen = db.get(Contact, contact.merged_into_id) or contact, seen + 1
    return contact
