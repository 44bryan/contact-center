"""Follow-up tasks: reminders, recurrence, overdue monitoring and escalation to a supervisor."""
from __future__ import annotations

from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Appointment, AppointmentSlot, FollowUpTask
from app.core.security import utcnow
from app.services.common import get_setting, notify, staff_with

STEP = {"daily": timedelta(days=1), "weekly": timedelta(weeks=1), "monthly": timedelta(days=30)}
OPEN = ("open",)


def add_history(task: FollowUpTask, who: str, what: str) -> None:
    task.history = [*(task.history or []), {"at": utcnow().isoformat(), "by": who, "what": what}][-50:]


def next_occurrence(task: FollowUpTask) -> FollowUpTask | None:
    """A recurring task starts its next round when this one is completed, and never past its end date."""
    if task.recurrence not in STEP or not task.due_at:
        return None
    due = task.due_at + STEP[task.recurrence]
    while due < utcnow():  # a task completed very late does not start a backlog of old rounds
        due += STEP[task.recurrence]
    if task.recur_until and due > task.recur_until:
        return None
    gap = (task.due_at - task.remind_at) if task.remind_at else None
    return FollowUpTask(title=task.title, detail=task.detail, kind=task.kind, priority=task.priority, due_at=due,
                        remind_at=due - gap if gap else None, recurrence=task.recurrence, recur_until=task.recur_until,
                        parent_id=task.parent_id or task.id, assigned_user_id=task.assigned_user_id, created_by=task.created_by,
                        department_id=task.department_id, contact_id=task.contact_id, conversation_id=task.conversation_id,
                        ticket_id=task.ticket_id, is_synthetic=task.is_synthetic, history=[])


def run_tasks(db: Session) -> dict:
    """Reminders, missed-appointment follow-ups and overdue escalation. Safe to run every minute."""
    now, out = utcnow(), {"reminders": 0, "escalated": 0, "created": 0}
    for t in db.scalars(select(FollowUpTask).where(FollowUpTask.status == "open", FollowUpTask.remind_at.is_not(None),
                                                   FollowUpTask.remind_at <= now, FollowUpTask.reminded_at.is_(None))):
        t.reminded_at = now
        for uid in [t.assigned_user_id] if t.assigned_user_id else staff_with(db, "tasks.manage", t.department_id):
            notify(db, uid, "task", "Follow-up reminder", t.title, link=f"/tasks?id={t.id}", entity_type="task", entity_id=t.id)
        out["reminders"] += 1
    hours = (get_setting(db, "task_escalation_hours") or 24)
    for t in db.scalars(select(FollowUpTask).where(FollowUpTask.status == "open", FollowUpTask.due_at.is_not(None),
                                                   FollowUpTask.due_at <= now - timedelta(hours=hours), FollowUpTask.escalated_at.is_(None))):
        t.escalated_at = now
        add_history(t, "system", f"Overdue by more than {hours} hours: passed to a supervisor")
        for uid in staff_with(db, "sla.supervise", t.department_id):
            notify(db, uid, "task", "A follow-up is overdue", t.title, link=f"/tasks?id={t.id}", entity_type="task", entity_id=t.id)
        out["escalated"] += 1
        from app.services import workflows
        workflows.emit(db, "task.overdue", {"contact_id": t.contact_id or "", "conversation_id": t.conversation_id or "", "kind": t.kind, "priority": t.priority}, t.id)
    # One follow-up per missed appointment, created once however often this runs.
    missed = db.execute(select(Appointment).where(Appointment.status == "no_show", ~Appointment.id.in_(
        select(FollowUpTask.appointment_id).where(FollowUpTask.appointment_id.is_not(None)))).limit(50)).scalars().all()
    for a in missed:
        slot: AppointmentSlot = a.slot
        db.add(FollowUpTask(title="Call the patient about a missed appointment", kind="missed_appointment", priority="normal",
                            due_at=now + timedelta(hours=4), remind_at=now + timedelta(hours=2), contact_id=a.contact_id, appointment_id=a.id,
                            department_id=getattr(slot, "department_id", None), is_synthetic=a.contact.is_synthetic if a.contact else False,
                            detail=f"Appointment {a.ref} was not attended.", history=[{"at": now.isoformat(), "by": "system", "what": "Created for a missed appointment"}]))
        out["created"] += 1
    db.commit()
    return out
