"""Data governance: what is kept, for how long, and the controlled ways to let go of it.

Two rules shape everything here.

1. Nothing is disposed of automatically. A retention policy only describes; a clean-up is a *run* that a person previews,
   a second person approves, and the system then carries out, once, on the records that are still eligible at that moment.
   Only an approved policy (with its written basis) can be run. No policy is shipped: the hospital decides every period.
2. This system holds administrative communication records. It is not the clinical record. Clinical information lives in the
   hospital's medical-record system, which this module never touches. Audit logs are never disposed of here.

Letting go means *anonymising* (the words and identity are removed, the counts stay) or deleting a file. Records under an
active hold are skipped, and so are people with open obligations (an open complaint, a future appointment, an open follow-up).
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import utcnow
from app.db.models import (Appointment, AppointmentSlot, CallRecord, Contact, Conversation, DataRequest, FollowUpTask, Message,
                           MessageMedia, RetentionHold, SandboxEmail, Ticket)
from app.services import media
from app.services.common import audit

REMOVED = "[removed under the retention policy]"
BATCH = 500
OPEN_TICKET = ("open", "in_progress")

CATEGORIES: dict[str, dict] = {
    "conversation_text": {"label": "Conversation text", "action": "anonymise", "class": "administrative",
                          "what": "The words of closed conversations and their voice-note transcripts are removed. The dates, channel, outcome and counts stay for reports."},
    "media_files": {"label": "Attachments and voice notes", "action": "delete", "class": "administrative",
                    "what": "Pictures, documents and voice recordings of closed conversations are deleted. The message stays, marked as removed."},
    "call_records": {"label": "Call records", "action": "anonymise", "class": "administrative",
                     "what": "The caller's number is masked. The date, length and outcome stay for reports."},
    "inactive_contacts": {"label": "Inactive patient contacts", "action": "anonymise", "class": "administrative",
                          "what": "Name, number, email, notes and tags are removed from contacts with no activity. Their counts stay in reports."},
    "test_mail": {"label": "Newsletter test mailbox", "action": "delete", "class": "administrative",
                  "what": "Test emails kept inside the application are deleted. Nobody ever received them."},
}
NEVER = ["Audit logs are never removed here.", "Medical records are not held by this system and are never touched by it."]


# ---------------------------------------------------------------- holds
def held(db: Session) -> tuple[set[str], set[str]]:
    rows = db.execute(select(RetentionHold.scope, RetentionHold.subject_id).where(RetentionHold.active.is_(True))).all()
    return {i for s, i in rows if s == "contact"}, {i for s, i in rows if s == "conversation"}


def obligations(db: Session, contact_id: str) -> list[str]:
    """Reasons this person's record must stay as it is for now."""
    out = []
    if db.scalar(select(Ticket.id).where(Ticket.contact_id == contact_id, Ticket.status.in_(OPEN_TICKET)).limit(1)):
        out.append("There is an open complaint or enquiry.")
    if db.scalar(select(FollowUpTask.id).where(FollowUpTask.contact_id == contact_id, FollowUpTask.status == "open").limit(1)):
        out.append("There is an open follow-up.")
    if db.scalar(select(Appointment.id).join(AppointmentSlot).where(Appointment.contact_id == contact_id, Appointment.status == "booked",
                                                                   AppointmentSlot.start_at >= datetime.now()).limit(1)):
        out.append("There is an appointment still to come.")
    if db.scalar(select(Conversation.id).where(Conversation.contact_id == contact_id, Conversation.status.notin_(("resolved", "closed"))).limit(1)):
        out.append("There is a conversation that is still open.")
    return out


# ---------------------------------------------------------------- finding what a policy would affect
def _cutoff(days: int) -> datetime:
    return utcnow() - timedelta(days=days)


def eligible(db: Session, category: str, days: int, limit: int = BATCH) -> list[str]:
    """Ids of the records the policy would affect right now. Never includes anything under a hold or with an open obligation."""
    cut = _cutoff(days)
    hold_contacts, hold_convs = held(db)
    if category in ("conversation_text", "media_files"):
        closed = db.scalars(select(Conversation).where(Conversation.status.in_(("resolved", "closed")), Conversation.updated_at < cut)).all()
        ok = [c for c in closed if c.id not in hold_convs and c.contact_id not in hold_contacts]
        ids = []
        for c in ok:
            if category == "conversation_text":
                has = db.scalar(select(Message.id).where(Message.conversation_id == c.id, Message.body != REMOVED, Message.direction.in_(("in", "out"))).limit(1))
            else:
                has = db.scalar(select(MessageMedia.id).join(Message, Message.id == MessageMedia.message_id)
                                .where(Message.conversation_id == c.id, MessageMedia.content_type != "application/x-removed").limit(1))
            if has:
                ids.append(c.id)
            if len(ids) >= limit:
                break
        return ids
    if category == "call_records":
        rows = db.scalars(select(CallRecord).where(CallRecord.ended_at.is_not(None), CallRecord.ended_at < cut, ~CallRecord.phone.like("***%")).limit(limit * 3)).all()
        return [r.id for r in rows if (r.contact_id not in hold_contacts)][:limit]
    if category == "inactive_contacts":
        ids = []
        for c in db.scalars(select(Contact).where(Contact.created_at < cut, Contact.display_name != "Anonymised patient").limit(limit * 4)).all():
            if c.id in hold_contacts or obligations(db, c.id):
                continue
            recent = db.scalar(select(Conversation.id).where(Conversation.contact_id == c.id, Conversation.updated_at >= cut).limit(1)) \
                or db.scalar(select(Appointment.id).where(Appointment.contact_id == c.id, Appointment.created_at >= cut).limit(1)) \
                or db.scalar(select(FollowUpTask.id).where(FollowUpTask.contact_id == c.id, FollowUpTask.created_at >= cut).limit(1))
            if not recent:
                ids.append(c.id)
            if len(ids) >= limit:
                break
        return ids
    if category == "test_mail":
        return list(db.scalars(select(SandboxEmail.id).where(SandboxEmail.created_at < cut).limit(limit)).all())
    raise ValueError("unknown category")


def preview(db: Session, category: str, days: int) -> dict:
    ids = eligible(db, category, days)
    meta = CATEGORIES[category]
    return {"category": category, "label": meta["label"], "action": meta["action"], "retention_days": days, "count": len(ids), "capped": len(ids) >= BATCH,
            "ids": ids[:20], "ids_all": ids, "what": meta["what"], "never": NEVER, "built_at": utcnow().isoformat()}


# ---------------------------------------------------------------- letting go
def remove_media(db: Session, row: MessageMedia) -> bool:
    path = media.media_dir() / row.id
    try:
        path.unlink()
    except FileNotFoundError:
        pass
    row.filename, row.content_type, row.size, row.sha256, row.transcript, row.transcript_status, row.waveform = "removed", "application/x-removed", 0, "", "", "none", []
    return True


def anonymise_conversation_text(db: Session, conv_id: str) -> int:
    n = 0
    for m in db.scalars(select(Message).where(Message.conversation_id == conv_id)).all():
        if m.direction in ("in", "out") and m.body != REMOVED:
            m.body = REMOVED
            n += 1
        for row in db.scalars(select(MessageMedia).where(MessageMedia.message_id == m.id)).all():
            row.transcript, row.transcript_status = "", "none"
    return n


def anonymise_contact(db: Session, c: Contact) -> dict:
    """Remove the identity and what the person wrote. Counts, dates and outcomes stay, so reports remain true."""
    done = {"messages": 0, "files": 0, "appointments": 0, "tasks": 0, "tickets": 0, "calls": 0}
    c.display_name, c.phone, c.email, c.patient_ref, c.notes, c.tags = "Anonymised patient", None, None, None, "", ["anonymised"]
    c.merged_phone, c.merge_snapshot, c.preferred_channel, c.identity_verified_until = None, {}, "", None
    for conv in db.scalars(select(Conversation).where(Conversation.contact_id == c.id)).all():
        done["messages"] += anonymise_conversation_text(db, conv.id)
        for m in db.scalars(select(Message).where(Message.conversation_id == conv.id)).all():
            for row in db.scalars(select(MessageMedia).where(MessageMedia.message_id == m.id, MessageMedia.content_type != "application/x-removed")).all():
                done["files"] += remove_media(db, row)
        conv.tags = []
    for a in db.scalars(select(Appointment).where(Appointment.contact_id == c.id)).all():
        a.patient_name = "Anonymised patient"
        done["appointments"] += 1
    for t in db.scalars(select(FollowUpTask).where(FollowUpTask.contact_id == c.id)).all():
        t.title, t.detail, t.outcome = "Follow-up (anonymised)", "", ""
        done["tasks"] += 1
    for t in db.scalars(select(Ticket).where(Ticket.contact_id == c.id)).all():
        t.description, t.resolution, t.history = REMOVED, "", []
        done["tickets"] += 1
    for r in db.scalars(select(CallRecord).where(CallRecord.contact_id == c.id)).all():
        r.phone = "***" + (r.phone or "")[-2:]
        done["calls"] += 1
    return done


def carry_out(db: Session, category: str, ids: list[str]) -> dict:
    """Do it, once, for the ids that are *still* eligible. Returns counts only."""
    n = {"records": 0, "messages": 0, "files": 0}
    for i in ids:
        if category == "conversation_text":
            n["messages"] += anonymise_conversation_text(db, i)
            n["records"] += 1
        elif category == "media_files":
            for row in db.scalars(select(MessageMedia).join(Message, Message.id == MessageMedia.message_id)
                                  .where(Message.conversation_id == i, MessageMedia.content_type != "application/x-removed")).all():
                n["files"] += remove_media(db, row)
            n["records"] += 1
        elif category == "call_records":
            r = db.get(CallRecord, i)
            r.phone = "***" + (r.phone or "")[-2:]
            n["records"] += 1
        elif category == "inactive_contacts":
            anonymise_contact(db, db.get(Contact, i))
            n["records"] += 1
        elif category == "test_mail":
            db.delete(db.get(SandboxEmail, i))
            n["records"] += 1
    return n


# ---------------------------------------------------------------- one person's data
def export_for(db: Session, c: Contact) -> dict:
    """What this system holds about one person, for a verified access request. Administrative data only."""
    convs = db.scalars(select(Conversation).where(Conversation.contact_id == c.id).order_by(Conversation.created_at)).all()
    out = {"generated_at": utcnow().isoformat(), "scope": "Administrative communication records. Medical records are held elsewhere and are not part of this export.",
           "contact": {"name": c.display_name, "phone": c.phone, "email": c.email, "preferred_language": c.preferred_language, "preferred_channel": c.preferred_channel,
                       "consent_phone_messages": c.consent_status, "consent_email": c.email_consent, "notes": c.notes, "tags": c.tags, "patient_reference": c.patient_ref,
                       "created_at": c.created_at.isoformat()},
           "conversations": [], "appointments": [], "follow_ups": [], "tickets": [], "calls": []}
    for conv in convs:
        msgs = db.scalars(select(Message).where(Message.conversation_id == conv.id, Message.direction.in_(("in", "out"))).order_by(Message.created_at)).all()
        out["conversations"].append({"channel": conv.channel, "status": conv.status, "started": conv.created_at.isoformat(),
                                     "messages": [{"at": m.created_at.isoformat(), "from": "patient" if m.direction == "in" else ("assistant" if m.sender_type == "ai" else "staff"), "text": m.body} for m in msgs]})
    for a in db.scalars(select(Appointment).where(Appointment.contact_id == c.id)).all():
        out["appointments"].append({"reference": a.ref, "when": a.slot.start_at.isoformat(), "status": a.status})
    for t in db.scalars(select(FollowUpTask).where(FollowUpTask.contact_id == c.id)).all():
        out["follow_ups"].append({"title": t.title, "status": t.status, "due": t.due_at.isoformat() if t.due_at else None})
    for t in db.scalars(select(Ticket).where(Ticket.contact_id == c.id)).all():
        out["tickets"].append({"reference": t.ref, "kind": t.kind, "status": t.status, "description": t.description})
    for r in db.scalars(select(CallRecord).where(CallRecord.contact_id == c.id)).all():
        out["calls"].append({"started": r.started_at.isoformat(), "direction": r.direction, "outcome": r.disposition})
    return json.loads(json.dumps(out, default=str))


CORRECTABLE = {"display_name": 160, "email": 200, "preferred_language": 5, "phone": 40}


def apply_correction(db: Session, c: Contact, fields: dict) -> list[str]:
    changed = []
    for k, v in fields.items():
        if k not in CORRECTABLE or not isinstance(v, str) or len(v) > CORRECTABLE[k]:
            raise ValueError(f"{k} cannot be corrected here")
        if k == "phone":
            from app.services.patients import digits
            v = "+" + digits(v) if digits(v) else ""
            if not 8 <= len(v) <= 16:
                raise ValueError("The phone number is not valid")
            other = db.scalar(select(Contact.id).where(Contact.phone == v, Contact.id != c.id))
            if other:
                raise ValueError("Another contact already has this number")
        setattr(c, k, (v.strip() or None) if k in ("email", "phone") else v.strip())
        changed.append(k)
    return changed


def request_due_soon(db: Session, days: int = 5) -> list[DataRequest]:
    return list(db.scalars(select(DataRequest).where(DataRequest.status.in_(("received", "verified", "approved")), DataRequest.due_at <= utcnow() + timedelta(days=days))).all())


def run_governance(db: Session) -> dict:
    """Once a day, tell the people who manage data governance about patient requests that are due soon or late.

    This only sends notices. It never removes, anonymises or approves anything."""
    from app.services.common import get_setting, local_now, notify, set_setting, staff_with
    today = local_now().date().isoformat()
    if get_setting(db, "governance_notice_day") == today:
        return {"notified": 0}
    due = request_due_soon(db)
    if due:
        for uid in staff_with(db, "governance.manage"):
            for r in due:
                late = r.due_at < utcnow()
                notify(db, uid, "governance", "A patient data request is overdue" if late else "A patient data request is due soon", r.ref, link="/data-governance",
                       entity_type="data_request", entity_id=r.id)
    set_setting(db, "governance_notice_day", today)
    db.commit()
    return {"notified": len(due)}
