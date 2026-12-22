"""Saved conversation summaries.

A summary is a working note for staff, built from the record (rules) and, only when the hospital has allowed it, a short model text on top.
It is never verified clinical information and the screen says so. Every change is a new version; nothing is overwritten.
"""
from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai import guardrails
from app.db.models import (Appointment, Conversation, ConversationSummary, Escalation, FollowUpTask, Message, Ticket, User)
from app.services.common import get_setting

SECTION_KEYS = ("reason_for_contact", "main_enquiries", "information_provided", "pending_requests", "actions_completed", "escalation_reason", "recommended_follow_up")
MAX_ITEM = 200


def _clip(text: str, n: int = MAX_ITEM) -> str:
    text = " ".join(guardrails.redact(text or "").split())
    return text if len(text) <= n else text[: n - 1] + "…"


def build_sections(db: Session, conv: Conversation) -> tuple[dict, int]:
    """The structured parts, taken from what is stored. Phone numbers and email addresses are masked."""
    msgs = db.scalars(select(Message).where(Message.conversation_id == conv.id, Message.direction != "note").order_by(Message.created_at)).all()
    patient = [m for m in msgs if m.direction == "in"]
    replies = [m for m in msgs if m.direction == "out"]
    reasons = list(dict.fromkeys(db.scalars(select(Escalation.reason).where(Escalation.conversation_id == conv.id).order_by(Escalation.created_at)).all()))
    tasks = db.scalars(select(FollowUpTask).where(FollowUpTask.conversation_id == conv.id)).all()
    tickets = db.scalars(select(Ticket).where(Ticket.conversation_id == conv.id)).all()
    appts = db.scalars(select(Appointment).where(Appointment.contact_id == conv.contact_id, Appointment.created_at >= conv.created_at)).all()

    intent = (conv.last_intent or "").replace("_", " ")
    first = _clip(patient[0].body, 160) if patient else ""
    reason = (f"{intent.capitalize()}. " if intent else "") + (f"First message: “{first}”" if first else "No patient message yet.")
    enquiries = list(dict.fromkeys(_clip(m.body, 140) for m in patient if (m.body or "").strip()))[:5]
    provided = [f"{'AI assistant' if m.sender_type == 'ai' else 'Staff'}: {_clip(m.body, 140)}" for m in replies if (m.body or "").strip()][:4]
    pending, done, follow = [], [], []
    for t in tasks:
        (pending if t.status == "open" else done if t.status == "done" else []).append(f"Follow-up task “{_clip(t.title, 80)}” ({t.status})")
    for tk in tickets:
        (pending if tk.status in ("open", "in_progress") else done).append(f"{tk.kind.capitalize()} {tk.ref} ({tk.status.replace('_', ' ')})")
    for a in appts:
        (done if a.status == "booked" else pending if a.status == "no_show" else []).append(f"Appointment {a.ref} {a.status.replace('_', ' ')}, {a.slot.start_at:%d %b %Y %H:%M}")
    if msgs and msgs[-1].direction == "in" and conv.status not in ("resolved", "closed"):
        pending.append("The patient's last message has not been answered")
        follow.append("Reply to the patient's last message")
    if any(t.status == "open" for t in tasks):
        follow.append("Complete the open follow-up task")
    if any(tk.status in ("open", "in_progress") for tk in tickets):
        follow.append("Follow the open ticket to its conclusion")
    if reasons and conv.status in ("awaiting_human", "escalated"):
        follow.append("A person should take over and answer")
    if conv.status == "resolved":
        done.append(f"Conversation resolved by {'staff' if conv.resolved_by == 'human' else 'the AI assistant'}")
    sections = {"reason_for_contact": reason, "main_enquiries": enquiries, "information_provided": provided, "pending_requests": pending,
                "actions_completed": done, "escalation_reason": ", ".join(r.replace("_", " ") for r in reasons) or "None",
                "recommended_follow_up": follow or ["No administrative follow-up is needed"]}
    return sections, len(msgs)


def _model_text(db: Session, conv: Conversation) -> tuple[str, str, str]:
    """A short text from the configured model, only when one is connected and the hospital allowed outside use. Otherwise empty."""
    from app.services import ai_control
    from app.services.conversation import default_provider_row, provider_from_row

    if not get_setting(db, "ai_enabled"):
        return "", "", ""
    provider = provider_from_row(default_provider_row(db))
    if provider.kind == "mock":
        return "", "", ""
    try:
        out = ai_control.draft(db, conv, "summary", [], provider, True)
    except ai_control.DraftRefused:
        return "", "", ""
    src = (out.get("source") or "").split(" ", 1)
    return out["text"], src[0], src[1] if len(src) > 1 else ""


def current(db: Session, conv_id: str) -> ConversationSummary | None:
    return db.scalar(select(ConversationSummary).where(ConversationSummary.conversation_id == conv_id).order_by(ConversationSummary.version.desc()).limit(1))


def _save(db: Session, conv: Conversation, trigger: str, generated_by: str, sections: dict, narrative: str, count: int,
          user: User | None, provider: str = "", model: str = "") -> ConversationSummary:
    last = db.scalar(select(func.max(ConversationSummary.version)).where(ConversationSummary.conversation_id == conv.id)) or 0
    row = ConversationSummary(conversation_id=conv.id, version=last + 1, trigger=trigger, generated_by=generated_by, provider=provider, model=model,
                              sections=sections, narrative=narrative, message_count=count, created_by=user.id if user else None)
    db.add(row)
    db.flush()
    return row


def generate(db: Session, conv: Conversation, trigger: str, user: User | None = None) -> ConversationSummary:
    sections, count = build_sections(db, conv)
    text, provider, model = _model_text(db, conv)
    return _save(db, conv, trigger, "ai" if text else "rules", sections, text, count, user, provider or "rules", model)


def auto(db: Session, conv: Conversation, trigger: str) -> ConversationSummary | None:
    """Handover and closing summaries. Never for playground conversations; never twice for the same messages; a person's edit is never replaced."""
    if conv.is_test:
        return None
    db.flush()  # what was just added (a message, an escalation) must be counted
    sections, count = build_sections(db, conv)
    prev = current(db, conv.id)
    if prev and prev.message_count == count and prev.sections.get("pending_requests") == sections["pending_requests"] and prev.trigger == trigger:
        return None
    if prev and prev.generated_by == "staff" and prev.message_count == count:
        return None
    text, provider, model = _model_text(db, conv)
    return _save(db, conv, trigger, "ai" if text else "rules", sections, text, count, None, provider or "rules", model)


def edit(db: Session, conv: Conversation, user: User, sections: dict, narrative: str) -> ConversationSummary:
    clean = {}
    for key in SECTION_KEYS:
        v = sections.get(key, "")
        if key in ("reason_for_contact", "escalation_reason"):
            clean[key] = str(v)[:600]
        else:
            if not isinstance(v, list):
                raise HTTPException(422, f"{key} must be a list")
            clean[key] = [str(x)[:300] for x in v][:12]
    prev = current(db, conv.id)
    return _save(db, conv, "edited", "staff", clean, str(narrative)[:1500], prev.message_count if prev else 0, user, "staff", "")


def out(row: ConversationSummary, names: dict[str, str]) -> dict:
    return {"id": row.id, "version": row.version, "trigger": row.trigger, "generated_by": row.generated_by, "provider": row.provider, "model": row.model,
            "sections": row.sections, "narrative": row.narrative, "message_count": row.message_count, "created_at": row.created_at.isoformat(),
            "updated_at": row.updated_at.isoformat(), "created_by": names.get(row.created_by or "", None),
            "notice": "A working note for staff. It is not verified clinical information. Check it against the conversation."}
