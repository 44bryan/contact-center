"""Human agent workspace: hand a conversation to someone, set its priority, and help them pick it up.

Nothing here sends a message to a patient. A suggested reply is only text that a member of staff may copy,
edit and send with the normal reply endpoint.
"""
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_or_404, require
from app.api.routes.conversations import _lock_thread, conv_out
from app.core.security import has_permission
from app.db.models import Conversation, ConversationSummary, Department, Escalation, Message, User
from app.db.session import get_db
from app.services import ai_control, ai_tasks
from app.services.conversation import default_provider_row, provider_from_row
from app.services.common import audit, get_setting, hub, notify, staff_with
from app.services.hospital import load_retriever
from app.services.routing import open_load

router = APIRouter()


def _can(user: User, permission: str) -> bool:
    return has_permission(user.role.permissions or [], permission)


@router.get("/assignees")
def assignees(_: User = Depends(require("conversations.reply")), db: Session = Depends(get_db)):
    """Staff who can answer patients. No email or role."""
    users = db.scalars(select(User).where(User.is_active.is_(True)).order_by(User.full_name)).all()
    return {"items": [{"id": u.id, "full_name": u.full_name, "availability": u.availability, "department_id": u.department_id}
                      for u in users if _can(u, "conversations.reply")]}


class RouteIn(BaseModel):
    """Only the fields that are sent are changed. `user_id: null` puts the conversation back in the queue."""
    user_id: str | None = None
    department_id: str | None = None
    priority: Literal["low", "normal", "high", "urgent"] | None = None


@router.post("/conversations/{conv_id}/route")
def route_conversation(conv_id: str, body: RouteIn, user: User = Depends(require("conversations.reply")),
                       db: Session = Depends(get_db)):
    c = _lock_thread(db, conv_id)
    if c.status in ("resolved", "closed"):
        raise HTTPException(409, "Conversation is already resolved")
    if c.assigned_user_id not in (None, user.id) and not _can(user, "sla.supervise"):
        raise HTTPException(409, "Another agent handles this conversation")
    sent, changed, notes = body.model_fields_set, {}, []

    if "department_id" in sent and body.department_id != c.department_id:
        dep = db.get(Department, body.department_id) if body.department_id else None
        if body.department_id and not (dep and dep.is_active):
            raise HTTPException(422, "Choose an active department")
        c.department_id = body.department_id
        changed["department_id"] = body.department_id
        notes.append(f"moved the conversation to {dep.name_en}" if dep else "removed the department")

    if "priority" in sent and body.priority and body.priority != c.priority:
        c.priority = changed["priority"] = body.priority
        notes.append(f"set the priority to {body.priority}")

    if "user_id" in sent and body.user_id != c.assigned_user_id:
        target = db.get(User, body.user_id) if body.user_id else None
        if body.user_id and not (target and target.is_active and _can(target, "conversations.reply")):
            raise HTTPException(422, "Choose an active member of staff who can reply to patients")
        escalations = db.scalars(select(Escalation).where(Escalation.conversation_id == c.id,
                                                          Escalation.status != "closed")).all()
        c.control, c.assigned_user_id = "human", body.user_id
        c.status = "assigned" if target else "awaiting_human"
        for e in escalations:
            e.status, e.claimed_by = ("claimed", target.id) if target else ("open", None)
        changed["user_id"] = body.user_id
        notes.append(f"assigned the conversation to {target.full_name}" if target else "returned the conversation to the queue")
        if target and target.id != user.id:
            notify(db, target.id, "assignment", "A conversation was assigned to you", c.contact.display_name or "",
                   f"/inbox?id={c.id}", "conversation", c.id)

    if changed:
        db.add(Message(conversation_id=c.id, direction="note", sender_type="system",
                       body=f"{user.full_name} {' and '.join(notes)}"))
        audit(db, user, "conversation.route", "conversation", c.id, changed)
        db.commit()
        hub.publish({"type": "conversation.updated", "id": c.id})
        if "user_id" in changed:
            hub.publish({"type": "notification.created"})
    return conv_out(c)


@router.get("/conversations/{conv_id}/assist")
def assist(conv_id: str, _: User = Depends(require("conversations.reply")), db: Session = Depends(get_db)):
    """A handover summary taken from the record, and passages from published documents. No AI model writes either."""
    c = get_or_404(db, Conversation, conv_id)
    counts = dict(db.execute(select(Message.sender_type, func.count()).where(Message.conversation_id == c.id,
                                                                             Message.direction != "note")
                             .group_by(Message.sender_type)).all())
    recent = db.scalars(select(Message.body).where(Message.conversation_id == c.id, Message.sender_type == "contact")
                        .order_by(Message.created_at.desc()).limit(3)).all()
    reasons = db.scalars(select(Escalation.reason).where(Escalation.conversation_id == c.id)
                         .order_by(Escalation.created_at.desc())).all()
    language = c.language or c.contact.preferred_language or "en"

    suggestions, seen = [], set()
    if recent:
        threshold = float(get_setting(db, "confidence_threshold") or 0.5)
        for hit in load_retriever(db).search(recent[0], language=language, allowed_access=("public",), k=5):
            if hit.score >= threshold and hit.chunk.language == language and hit.chunk.document_id not in seen:
                seen.add(hit.chunk.document_id)
                suggestions.append({"text": hit.chunk.text, "source": hit.chunk.title, "document_id": hit.chunk.document_id,
                                    "score": hit.score})
    return {"summary": {"language": language, "intent": c.last_intent, "patient_messages": counts.get("contact", 0),
                        "ai_replies": counts.get("ai", 0), "staff_replies": counts.get("agent", 0),
                        "reasons": list(dict.fromkeys(reasons)), "recent": [m[:300] for m in reversed(recent)]},
            "suggestions": suggestions[:3]}


class DraftIn(BaseModel):
    kind: Literal["summary", "reply"]


@router.post("/conversations/{conv_id}/assist/draft")
def assist_draft(conv_id: str, body: DraftIn, user: User = Depends(require("conversations.reply")), db: Session = Depends(get_db)):
    """A draft for the person asking. Nothing is sent; they edit and send it themselves, or not at all."""
    c = get_or_404(db, Conversation, conv_id)
    from app.core import pilot
    if pilot.ai_mode() == "1" or not get_setting(db, "ai_enabled"):
        raise HTTPException(409, "AI is switched off")
    if pilot.ai_mode() != "demo" and body.kind == "reply":
        latest = db.scalar(select(Message.body).where(Message.conversation_id == c.id, Message.direction == "in")
                           .order_by(Message.created_at.desc()).limit(1))
        text = pilot.approved_faq(latest or "")
        if not text:
            raise HTTPException(409, "No approved administrative answer. Refer to staff.")
        audit(db, user, "ai.draft", "conversation", c.id, {"kind": "reply", "generated_by": "approved_faq"})
        db.commit()
        return {"text": text, "generated_by": "documents", "source": "Approved administrative FAQ"}
    provider = ai_tasks.provider_for(db, "summarization" if body.kind == "summary" else "agent_assist")
    try:
        out = ai_control.draft(db, c, body.kind, assist(conv_id, user, db)["suggestions"], provider, provider.kind != "mock")
    except ai_control.DraftRefused as exc:
        raise HTTPException(409, str(exc)) from None
    audit(db, user, "ai.draft", "conversation", c.id, {"kind": body.kind, "generated_by": out["generated_by"]})
    db.commit()
    return out


@router.get("/supervision/workload")
def workload(_: User = Depends(require("sla.supervise")), db: Session = Depends(get_db)):
    """Open conversations per staff member, and what is still waiting for an owner. No patient details."""
    load = open_load(db)
    able = set(staff_with(db, "conversations.reply")) | set(load)
    people = [{"id": u.id, "full_name": u.full_name, "availability": u.availability, "open": load.get(u.id, 0)}
              for u in db.scalars(select(User).where(User.id.in_(able), User.is_active.is_(True)).order_by(User.full_name))]
    waiting = db.scalar(select(func.count()).select_from(Conversation).where(
        Conversation.assigned_user_id.is_(None), Conversation.status.in_(("awaiting_human", "escalated")),
        Conversation.is_test.is_(False)))
    return {"items": people, "unassigned_waiting": waiting, "routing": get_setting(db, "routing")}


# ---------------------------------------------------------------- saved summaries
class SummaryIn(BaseModel):
    sections: dict
    narrative: str = ""


def _names(db: Session, rows) -> dict[str, str]:
    ids = {r.created_by for r in rows if r.created_by}
    return {u.id: u.full_name for u in db.scalars(select(User).where(User.id.in_(ids)))} if ids else {}


@router.get("/conversations/{conv_id}/summary")
def get_summary(conv_id: str, include_history: bool = False, _: User = Depends(require("conversations.view")), db: Session = Depends(get_db)):
    """The current saved summary, or null. The history is every earlier version, newest first."""
    from app.services import summaries
    get_or_404(db, Conversation, conv_id)
    rows = db.scalars(select(ConversationSummary).where(ConversationSummary.conversation_id == conv_id).order_by(ConversationSummary.version.desc())).all()
    names = _names(db, rows)
    return {"current": summaries.out(rows[0], names) if rows else None,
            "history": [summaries.out(r, names) for r in rows[1:]] if include_history else [],
            "versions": len(rows)}


@router.post("/conversations/{conv_id}/summary/regenerate")
def regenerate_summary(conv_id: str, user: User = Depends(require("conversations.reply")), db: Session = Depends(get_db)):
    from app.services import summaries
    c = get_or_404(db, Conversation, conv_id)
    row = summaries.generate(db, c, "regenerated", user)
    audit(db, user, "summary.regenerate", "conversation", c.id, {"version": row.version, "generated_by": row.generated_by})
    db.commit()
    return summaries.out(row, {user.id: user.full_name})


@router.put("/conversations/{conv_id}/summary")
def edit_summary(conv_id: str, body: SummaryIn, user: User = Depends(require("conversations.reply")), db: Session = Depends(get_db)):
    """A person's corrected version. It becomes the current one; the earlier text stays in the history."""
    from app.services import summaries
    c = get_or_404(db, Conversation, conv_id)
    row = summaries.edit(db, c, user, body.sections, body.narrative)
    audit(db, user, "summary.edit", "conversation", c.id, {"version": row.version})
    db.commit()
    return summaries.out(row, {user.id: user.full_name})
