"""What the assistant remembers about a patient, so it can talk like a person: the name to use, relatives they ask about, recent topics.
Administrative facts only, never clinical. Staff can read and erase it (Contact details)."""
from __future__ import annotations

import re
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import utcnow
from app.db.models import Contact, PatientMemory

QUIET = {"greeting", "opener", "how_are_you", "who_are_you", "ack", "bye", "thanks", "closing", "survey", "human", "unknown"}


def recall(db: Session, contact_id: str) -> dict:
    row = db.scalar(select(PatientMemory).where(PatientMemory.contact_id == contact_id))
    return dict(row.facts or {}) if row else {}


def _first_name(contact: Contact) -> str:
    n = (contact.display_name or "").strip()
    if not n or n[0].isdigit() or n[0] in "+(" or re.match(r"(?i)^(web|playground|pg|visitor|guest)\b", n):
        return ""
    return n.split()[0][:40]


def remember(db: Session, contact: Contact, *, language: str | None, intent: str | None, names: list[str]) -> None:
    row = db.scalar(select(PatientMemory).where(PatientMemory.contact_id == contact.id))
    facts = dict(row.facts or {}) if row else {}
    first = _first_name(contact)
    if first:
        facts["name"] = first
    if language in ("en", "fr"):
        facts["language"] = language
    rel = {r["name"]: r for r in facts.get("relatives", [])}
    for n in names:
        n = " ".join(str(n).split())[:60]
        if n and n.split()[0].lower() != (first or "").lower():
            rel[n] = {"name": n}
    facts["relatives"] = list(rel.values())[-5:]
    if intent and intent not in QUIET:
        topics = [t for t in facts.get("topics", []) if t.get("intent") != intent]
        topics.append({"intent": intent, "at": utcnow().date().isoformat()})
        facts["topics"] = topics[-5:]
    facts["last_seen"] = utcnow().isoformat()
    if row:
        row.facts = facts
    else:
        db.add(PatientMemory(contact_id=contact.id, facts=facts))


def erase(db: Session, contact_id: str) -> None:
    row = db.scalar(select(PatientMemory).where(PatientMemory.contact_id == contact_id))
    if row:
        db.delete(row)


def for_prompt(facts: dict) -> str:
    """A short, safe description for the model: names and topics only."""
    if not facts:
        return ""
    bits = []
    if facts.get("name"):
        bits.append(f"The patient's first name is {facts['name']}.")
    if facts.get("relatives"):
        bits.append("They have asked about: " + ", ".join(r["name"] for r in facts["relatives"]) + ".")
    if facts.get("topics"):
        bits.append("Recent topics: " + ", ".join(t["intent"].replace("_", " ") for t in facts["topics"]) + ".")
    return " ".join(bits)


def is_returning(facts: dict) -> bool:
    try:
        return bool(facts.get("last_seen")) and (utcnow() - datetime.fromisoformat(facts["last_seen"])).total_seconds() > 6 * 3600
    except ValueError:
        return False
