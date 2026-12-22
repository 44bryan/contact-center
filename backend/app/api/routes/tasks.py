"""Follow-up tasks for patients: lists, calendar, completion, reassignment and the supervisor's overview."""
from datetime import datetime, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session

from app.api.deps import Page, get_or_404, require
from app.db.models import Appointment, Contact, Conversation, FollowUpTask, Ticket, User
from app.db.session import get_db
from app.services import tasks as svc
from app.core.security import utcnow
from app.services.common import audit, local_now, notify

router = APIRouter(tags=["tasks"])
Kind = Literal["callback", "follow_up", "appointment", "missed_appointment", "optical_order", "complaint", "other"]
Priority = Literal["low", "normal", "high", "urgent"]


def is_supervisor(user: User) -> bool:
    p = user.role.permissions or []
    return "*" in p or "sla.supervise" in p


def task_out(t: FollowUpTask, names: dict | None = None) -> dict:
    now = utcnow()
    return {"id": t.id, "title": t.title, "detail": t.detail, "kind": t.kind, "status": t.status, "priority": t.priority,
            "due_at": t.due_at.isoformat() if t.due_at else None, "remind_at": t.remind_at.isoformat() if t.remind_at else None,
            "overdue": bool(t.status == "open" and t.due_at and t.due_at < now), "escalated": bool(t.escalated_at),
            "recurrence": t.recurrence, "recur_until": t.recur_until.isoformat() if t.recur_until else None,
            "assigned_user_id": t.assigned_user_id, "contact_id": t.contact_id, "conversation_id": t.conversation_id,
            "appointment_id": t.appointment_id, "ticket_id": t.ticket_id, "outcome": t.outcome,
            "completed_at": t.completed_at.isoformat() if t.completed_at else None, "history": t.history or [],
            "created_at": t.created_at.isoformat(), "contact_name": (names or {}).get(t.contact_id, "")}


def names_for(db: Session, rows) -> dict:
    ids = {t.contact_id for t in rows if t.contact_id}
    return {c.id: c.display_name or c.phone or "" for c in db.scalars(select(Contact).where(Contact.id.in_(ids)))} if ids else {}


class TaskIn(BaseModel):
    title: str = Field(min_length=2, max_length=160)
    detail: str = Field(default="", max_length=2000)
    kind: Kind = "follow_up"
    priority: Priority = "normal"
    due_at: datetime | None = None
    remind_minutes_before: int | None = Field(default=None, ge=0, le=60 * 24 * 14)
    recurrence: Literal["none", "daily", "weekly", "monthly"] = "none"
    recur_until: datetime | None = None
    assigned_user_id: str | None = None
    contact_id: str | None = None
    conversation_id: str | None = None
    appointment_id: str | None = None
    ticket_id: str | None = None


def check_links(db: Session, body: TaskIn) -> str | None:
    """Returns the contact the task belongs to, taken from the conversation, appointment or ticket when not given."""
    contact_id = body.contact_id
    for model, key in ((Conversation, body.conversation_id), (Appointment, body.appointment_id), (Ticket, body.ticket_id)):
        if key:
            row = get_or_404(db, model, key)
            contact_id = contact_id or getattr(row, "contact_id", None)
    if contact_id:
        get_or_404(db, Contact, contact_id)
    if body.assigned_user_id:
        target = get_or_404(db, User, body.assigned_user_id)
        if not target.is_active:
            raise HTTPException(422, "That person's account is not active")
    return contact_id


@router.post("/tasks", status_code=201)
def create_task(body: TaskIn, user: User = Depends(require("tasks.manage")), db: Session = Depends(get_db)):
    if body.recurrence != "none" and not body.due_at:
        raise HTTPException(422, "A recurring task needs a due date")
    if body.assigned_user_id and body.assigned_user_id != user.id and not is_supervisor(user):
        raise HTTPException(403, "Only a supervisor can assign a task to someone else")
    contact_id = check_links(db, body)
    due = body.due_at
    t = FollowUpTask(title=body.title.strip(), detail=body.detail, kind=body.kind, priority=body.priority, due_at=due,
                     remind_at=due - timedelta(minutes=body.remind_minutes_before) if due and body.remind_minutes_before is not None else None,
                     recurrence=body.recurrence, recur_until=body.recur_until, assigned_user_id=body.assigned_user_id or user.id, created_by=user.id,
                     contact_id=contact_id, conversation_id=body.conversation_id, appointment_id=body.appointment_id, ticket_id=body.ticket_id,
                     history=[])
    svc.add_history(t, user.full_name, "Created")
    db.add(t)
    db.flush()
    if t.assigned_user_id != user.id:
        notify(db, t.assigned_user_id, "task", "A follow-up was assigned to you", t.title, link=f"/tasks?id={t.id}", entity_type="task", entity_id=t.id)
    audit(db, user, "task.create", "task", t.id, {"kind": t.kind})
    db.commit()
    return task_out(t, names_for(db, [t]))


@router.get("/tasks")
def list_tasks(view: Literal["mine", "all", "unassigned", "overdue", "today", "week", "done"] = "mine", kind: Kind | None = None,
               assigned: str | None = Query(None, max_length=40), contact_id: str | None = None, conversation_id: str | None = None,
               q: str | None = Query(None, max_length=100), page: Page = Depends(),
               user: User = Depends(require("tasks.view")), db: Session = Depends(get_db)):
    now = utcnow()
    local = local_now()
    day_end = now + (timedelta(days=1) - timedelta(hours=local.hour, minutes=local.minute, seconds=local.second))
    stmt = select(FollowUpTask)
    scope = {"mine": [FollowUpTask.status == "open", FollowUpTask.assigned_user_id == user.id],
             "all": [FollowUpTask.status == "open"], "unassigned": [FollowUpTask.status == "open", FollowUpTask.assigned_user_id.is_(None)],
             "overdue": [FollowUpTask.status == "open", FollowUpTask.due_at < now],
             "today": [FollowUpTask.status == "open", FollowUpTask.due_at <= day_end],
             "week": [FollowUpTask.status == "open", FollowUpTask.due_at <= now + timedelta(days=7)],
             "done": [FollowUpTask.status.in_(("done", "cancelled"))]}[view]
    stmt = stmt.where(*scope)
    if view in ("all", "unassigned", "overdue", "done") and not (is_supervisor(user) or "tasks.view" in (user.role.permissions or [])):
        stmt = stmt.where(FollowUpTask.assigned_user_id == user.id)
    if kind:
        stmt = stmt.where(FollowUpTask.kind == kind)
    if assigned:
        stmt = stmt.where(FollowUpTask.assigned_user_id == (user.id if assigned == "me" else assigned))
    if contact_id:
        stmt = stmt.where(FollowUpTask.contact_id == contact_id)
    if conversation_id:
        stmt = stmt.where(FollowUpTask.conversation_id == conversation_id)
    if q:
        stmt = stmt.where(func.lower(FollowUpTask.title).like(f"%{q.lower()}%"))
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.order_by(FollowUpTask.due_at.is_(None), FollowUpTask.due_at, FollowUpTask.created_at).limit(page.limit).offset(page.offset)).all()
    names = names_for(db, rows)
    return {"total": total, "items": [task_out(t, names) for t in rows]}


@router.get("/tasks/summary")
def summary(user: User = Depends(require("tasks.view")), db: Session = Depends(get_db)):
    """Counts straight from the records. Supervisors also see the load on each person."""
    now = utcnow()
    open_ = FollowUpTask.status == "open"
    n = lambda *w: db.scalar(select(func.count()).select_from(FollowUpTask).where(open_, *w)) or 0  # noqa: E731
    local = local_now()
    day_end = now + (timedelta(days=1) - timedelta(hours=local.hour, minutes=local.minute, seconds=local.second))
    out = {"mine_open": n(FollowUpTask.assigned_user_id == user.id), "mine_overdue": n(FollowUpTask.assigned_user_id == user.id, FollowUpTask.due_at < now),
           "mine_today": n(FollowUpTask.assigned_user_id == user.id, FollowUpTask.due_at <= day_end)}
    if is_supervisor(user):
        load = db.execute(select(FollowUpTask.assigned_user_id, func.count(), func.sum(case((FollowUpTask.due_at < now, 1), else_=0)))
                          .where(open_).group_by(FollowUpTask.assigned_user_id)).all()  # case(), not iif(): iif only exists in SQLite
        who = {u.id: u.full_name for u in db.scalars(select(User))}
        out |= {"open": n(), "overdue": n(FollowUpTask.due_at < now), "unassigned": n(FollowUpTask.assigned_user_id.is_(None)),
                "escalated": n(FollowUpTask.escalated_at.is_not(None)),
                "by_person": [{"user": who.get(uid, "Unassigned"), "open": c, "overdue": int(o or 0)} for uid, c, o in load]}
    return out


@router.get("/tasks/calendar")
def calendar(start: datetime, days: int = Query(14, ge=1, le=62), mine: bool = False, user: User = Depends(require("tasks.view")), db: Session = Depends(get_db)):
    stmt = select(FollowUpTask).where(FollowUpTask.status == "open", FollowUpTask.due_at >= start, FollowUpTask.due_at < start + timedelta(days=days))
    if mine:
        stmt = stmt.where(FollowUpTask.assigned_user_id == user.id)
    rows = db.scalars(stmt.order_by(FollowUpTask.due_at).limit(500)).all()
    names = names_for(db, rows)
    grouped: dict[str, list] = {}
    for t in rows:
        grouped.setdefault(t.due_at.date().isoformat(), []).append(task_out(t, names))
    return {"days": [{"date": d, "tasks": v} for d, v in sorted(grouped.items())]}


def _mine_or_supervisor(user: User, t: FollowUpTask) -> None:
    if t.assigned_user_id != user.id and not is_supervisor(user):
        raise HTTPException(403, "This follow-up belongs to someone else")


@router.get("/tasks/{task_id}")
def get_task(task_id: str, user: User = Depends(require("tasks.view")), db: Session = Depends(get_db)):
    t = get_or_404(db, FollowUpTask, task_id)
    return task_out(t, names_for(db, [t]))


class TaskPatch(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=160)
    detail: str | None = Field(default=None, max_length=2000)
    priority: Priority | None = None
    due_at: datetime | None = None
    kind: Kind | None = None


@router.patch("/tasks/{task_id}")
def update_task(task_id: str, body: TaskPatch, user: User = Depends(require("tasks.manage")), db: Session = Depends(get_db)):
    t = get_or_404(db, FollowUpTask, task_id)
    _mine_or_supervisor(user, t)
    if t.status != "open":
        raise HTTPException(409, "This follow-up is already closed")
    changed = []
    for f in body.model_fields_set:
        v = getattr(body, f)
        if v != getattr(t, f):
            setattr(t, f, v)
            changed.append(f)
    if "due_at" in changed:
        t.reminded_at, t.escalated_at = None, None  # a new date starts the reminders and the overdue clock again
    if changed:
        svc.add_history(t, user.full_name, "Changed " + ", ".join(changed))
        audit(db, user, "task.update", "task", t.id, {"fields": changed})
    db.commit()
    return task_out(t, names_for(db, [t]))


class DoneIn(BaseModel):
    outcome: str = Field(default="", max_length=2000)


@router.post("/tasks/{task_id}/complete")
def complete(task_id: str, body: DoneIn, user: User = Depends(require("tasks.manage")), db: Session = Depends(get_db)):
    t = get_or_404(db, FollowUpTask, task_id)
    _mine_or_supervisor(user, t)
    if t.status != "open":
        raise HTTPException(409, "This follow-up is already closed")
    t.status, t.outcome, t.completed_at, t.completed_by = "done", body.outcome.strip(), utcnow(), user.id
    svc.add_history(t, user.full_name, "Completed" + (f": {body.outcome.strip()[:120]}" if body.outcome.strip() else ""))
    again = svc.next_occurrence(t)
    if again:
        svc.add_history(again, "system", "Created because the earlier one was completed")
        db.add(again)
    audit(db, user, "task.complete", "task", t.id)
    db.commit()
    return {**task_out(t, names_for(db, [t])), "next_id": again.id if again else None}


@router.post("/tasks/{task_id}/cancel")
def cancel(task_id: str, body: DoneIn, user: User = Depends(require("tasks.manage")), db: Session = Depends(get_db)):
    t = get_or_404(db, FollowUpTask, task_id)
    _mine_or_supervisor(user, t)
    if t.status != "open":
        raise HTTPException(409, "This follow-up is already closed")
    t.status, t.outcome, t.completed_at, t.completed_by = "cancelled", body.outcome.strip(), utcnow(), user.id
    t.recurrence = "none"
    svc.add_history(t, user.full_name, "Cancelled" + (f": {body.outcome.strip()[:120]}" if body.outcome.strip() else ""))
    audit(db, user, "task.cancel", "task", t.id)
    db.commit()
    return task_out(t, names_for(db, [t]))


class ReassignIn(BaseModel):
    user_id: str | None = None


@router.post("/tasks/{task_id}/reassign")
def reassign(task_id: str, body: ReassignIn, user: User = Depends(require("tasks.manage")), db: Session = Depends(get_db)):
    t = get_or_404(db, FollowUpTask, task_id)
    if t.status != "open":
        raise HTTPException(409, "This follow-up is already closed")
    if body.user_id != user.id and not (is_supervisor(user) or (t.assigned_user_id is None and body.user_id == user.id)):
        raise HTTPException(403, "Only a supervisor can give a follow-up to someone else")
    if t.assigned_user_id and t.assigned_user_id != user.id and not is_supervisor(user):
        raise HTTPException(403, "This follow-up belongs to someone else")
    if body.user_id:
        target = get_or_404(db, User, body.user_id)
        if not target.is_active or "tasks.manage" not in (target.role.permissions or []) and "*" not in (target.role.permissions or []):
            raise HTTPException(422, "That person cannot work on follow-ups")
        notify(db, target.id, "task", "A follow-up was assigned to you", t.title, link=f"/tasks?id={t.id}", entity_type="task", entity_id=t.id)
    previous = t.assigned_user_id
    t.assigned_user_id, t.escalated_at = body.user_id, None
    svc.add_history(t, user.full_name, "Reassigned")
    audit(db, user, "task.reassign", "task", t.id, {"from": previous, "to": body.user_id})
    db.commit()
    return task_out(t, names_for(db, [t]))
