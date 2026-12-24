"""The workflow engine: checks a design, starts runs from events, and carries each run through its steps.

A design is a directed graph with no loops: one trigger, then conditions, decisions, actions, delays, approvals, handovers
and notifications. A run executes a published snapshot, so editing a draft never changes what is live. The same event
never starts the same workflow twice (`dedupe_key`), steps made by a workflow do not start other workflows, and a run is cut
off after 60 steps whatever happens.
"""
from __future__ import annotations

import contextvars
import logging
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import utcnow
from app.db.models import (Appointment, AppointmentSlot, CallRecord, Conversation, FollowUpTask, Message, User,
                           WorkflowDefinition, WorkflowRun, WorkflowVersion)
from app.services.common import audit, local_now, notify, staff_with

log = logging.getLogger("micei.workflows")
MAX_STEPS = 60
NODE_TYPES = ("trigger", "condition", "decision", "action", "delay", "approval", "handover", "notification")
EVENTS = {
    "handover.requested": "The AI asks for a person",
    "message.after_hours": "A patient writes when the hospital is closed",
    "message.unanswered": "A patient's message has no answer after some minutes",
    "call.missed": "A call ended without anyone speaking",
    "complaint.opened": "A complaint is opened",
    "appointment.no_show": "A patient did not come to an appointment",
    "appointment.reminder": "An appointment is coming up",
    "sla.breach": "A reply or resolution target is missed",
    "task.overdue": "A follow-up is overdue",
    "campaign.response": "A patient answers a campaign or broadcast",
}
FIELDS = {"priority": "Priority", "channel": "Channel", "language": "Language", "department_id": "Department",
          "status": "Conversation status", "reason": "Reason", "hour": "Hour of day (0-23)",
          "weekday": "Day of week (0 = Monday)", "kind": "Kind"}
OPS = {"is": "is", "is_not": "is not", "gt": "is more than", "lt": "is less than", "in": "is one of"}
ACTIONS = {"notify": "Tell staff", "create_task": "Create a follow-up", "set_priority": "Set the priority",
           "add_tag": "Add a tag", "set_department": "Send to a department", "message_patient": "Message the patient"}
_inside: contextvars.ContextVar[bool] = contextvars.ContextVar("inside_workflow", default=False)


# ---------------------------------------------------------------- checking a design
def _out(edges: list[dict], node_id: str) -> list[dict]:
    return [e for e in edges if e.get("from") == node_id]


def _has_cycle(ids: list[str], edges: list[dict]) -> bool:
    state: dict[str, int] = {}

    def visit(n: str) -> bool:
        state[n] = 1
        for e in edges:
            if e["from"] == n:
                if state.get(e["to"]) == 1 or (state.get(e["to"]) is None and visit(e["to"])):
                    return True
        state[n] = 2
        return False
    return any(state.get(i) is None and visit(i) for i in ids)


def _int(v) -> int:
    try:
        return int(v or 0)
    except (TypeError, ValueError):
        return 0


def validate(trigger_type: str, trigger_config: dict, nodes: list, edges: list) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    if trigger_type not in ("event", "schedule", "manual"):
        errors.append("Choose how it starts: an event, a schedule or by hand. Webhook starts need an integration that is not connected.")
    if trigger_type == "event" and trigger_config.get("event") not in EVENTS:
        errors.append("Choose which event starts this workflow.")
    if trigger_type == "schedule" and not 5 <= _int(trigger_config.get("every_minutes")) <= 60 * 24 * 7:
        errors.append("Choose how often it runs: from every 5 minutes to once a week.")
    if not nodes or len(nodes) > 40 or not all(isinstance(n, dict) for n in nodes):
        errors.append("A workflow needs between 1 and 40 steps.")
        return {"errors": errors, "warnings": warnings}
    ids = [n.get("id") for n in nodes]
    if len(set(ids)) != len(ids) or not all(isinstance(i, str) and i for i in ids):
        errors.append("Every step needs its own name.")
        return {"errors": errors, "warnings": warnings}
    by = {n["id"]: n for n in nodes}
    triggers = [n for n in nodes if n.get("type") == "trigger"]
    if len(triggers) != 1:
        errors.append("There must be exactly one starting step.")
    for e in edges:
        if not isinstance(e, dict) or e.get("from") not in by or e.get("to") not in by or e.get("from") == e.get("to"):
            errors.append("A connection points to a step that does not exist.")
            return {"errors": errors, "warnings": warnings}
    for n in nodes:
        t, c, label = n.get("type"), n.get("config") or {}, n.get("label") or n["id"]
        out = _out(edges, n["id"])
        if t not in NODE_TYPES:
            errors.append(f"{label}: unknown kind of step.")
        elif t == "condition":
            if c.get("field") not in FIELDS or c.get("op") not in OPS or c.get("value") in (None, ""):
                errors.append(f"{label}: choose what to check, how, and the value.")
            if out and {e.get("label") for e in out} != {"yes", "no"}:
                errors.append(f"{label}: needs one 'yes' connection and one 'no' connection.")
        elif t == "decision":
            if c.get("field") not in FIELDS:
                errors.append(f"{label}: choose what to look at.")
            if not any(e.get("label") == "default" for e in out):
                warnings.append(f"{label}: no 'default' connection, so other values end the workflow.")
        elif t == "action":
            a = c.get("action")
            need = {"create_task": "title", "message_patient": "text", "notify": "title", "add_tag": "tag"}.get(a)
            if a not in ACTIONS:
                errors.append(f"{label}: choose what to do.")
            elif need and not str(c.get(need, "")).strip():
                errors.append(f"{label}: fill in what is missing ({need}).")
            elif a == "set_priority" and c.get("priority") not in ("low", "normal", "high", "urgent"):
                errors.append(f"{label}: choose a priority.")
            elif a == "set_department" and not c.get("department_id"):
                errors.append(f"{label}: choose the department.")
        elif t == "notification" and not str(c.get("title", "")).strip():
            errors.append(f"{label}: write the notice.")
        elif t == "delay" and not 1 <= _int(c.get("minutes")) <= 60 * 24 * 30:
            errors.append(f"{label}: wait between 1 minute and 30 days.")
        elif t == "approval" and not c.get("permission"):
            errors.append(f"{label}: choose who can approve.")
        if t not in ("condition", "decision") and len(out) > 1:
            errors.append(f"{label}: has several next steps. Use a condition or decision to choose between them.")
    if triggers:
        reached, stack = set(), [triggers[0]["id"]]
        while stack:
            cur = stack.pop()
            if cur not in reached:
                reached.add(cur)
                stack += [e["to"] for e in _out(edges, cur)]
        warnings += [f"{n.get('label') or n['id']} is not connected to the start." for n in nodes if n["id"] not in reached]
        if _has_cycle(ids, edges):
            errors.append("Steps cannot loop back on themselves.")
        if len(nodes) == 1:
            errors.append("Add at least one step after the start.")
    return {"errors": errors, "warnings": warnings}


# ---------------------------------------------------------------- starting runs
def _version(db: Session, w: WorkflowDefinition, number: int | None = None) -> WorkflowVersion | None:
    return db.scalar(select(WorkflowVersion).where(WorkflowVersion.workflow_id == w.id,
                                                   WorkflowVersion.number == (number or w.published_version)))


def emit(db: Session, event: str, context: dict, dedupe: str) -> int:
    """An event happened. Start every published workflow waiting for it. Never raises into the caller."""
    if _inside.get() or event not in EVENTS:
        return 0
    started = 0
    try:
        for w in db.scalars(select(WorkflowDefinition).where(WorkflowDefinition.status == "published",
                                                             WorkflowDefinition.trigger_type == "event")).all():
            v = _version(db, w)
            if v and (v.trigger_config or {}).get("event") == event:
                only = (v.trigger_config or {}).get("only_priority")
                if not only or context.get("priority") in only:
                    started += 1 if start(db, w, v, context, f"{event}:{dedupe}", commit=False) else 0
    except Exception:  # noqa: BLE001 - a workflow problem must never break the patient's conversation
        log.exception("could not start workflows for %s", event)
        db.rollback()
    return started


def start(db: Session, w: WorkflowDefinition, v: WorkflowVersion, ctx: dict, key: str | None, *,
          test: bool = False, now=None, commit: bool = True) -> WorkflowRun | None:
    """Create a run and take it as far as it goes. A second start with the same key does nothing."""
    first = next((n["id"] for n in v.nodes if n.get("type") == "trigger"), None)
    run = WorkflowRun(workflow_id=w.id, version=v.number, dedupe_key=None if test else key, trigger_data=ctx, is_test=test,
                      state={"cursor": first, "ctx": ctx}, status="running")
    try:
        with db.begin_nested():
            db.add(run)
            db.flush()
    except IntegrityError:
        return None
    if not test:
        w.total_runs += 1
        w.last_run_at = utcnow()
    execute(db, run, v, dry=test, now=now)
    if commit:
        db.commit()
    return run


# ---------------------------------------------------------------- carrying a run through its steps
def _log(run: WorkflowRun, node: dict | None, result: str, **extra) -> None:
    node = node or {}
    entry = {"at": utcnow().isoformat(), "step": node.get("label") or node.get("id") or "", "type": node.get("type", ""),
             "result": result, **extra}
    run.execution_log = [*(run.execution_log or []), entry][-200:]


def _following(edges: list[dict], node: dict, label: str | None) -> str | None:
    out = _out(edges, node["id"])
    if label is not None:
        hit = next((e for e in out if e.get("label") == label), None) or next((e for e in out if e.get("label") == "default"), None)
        return hit["to"] if hit else None
    return out[0]["to"] if out else None


def execute(db: Session, run: WorkflowRun, v: WorkflowVersion, *, dry: bool = False, now=None) -> None:
    from app.services import approvals
    if not dry and approvals.messages_patients(v.nodes) and not approvals.workflow_authorized(db, v):
        run.status, run.error = "failed", "Independent approval missing or version changed"
        return
    by = {n["id"]: n for n in v.nodes}
    state = dict(run.state or {})
    ctx = state.get("ctx", {})
    cursor = state.get("cursor")
    token = _inside.set(True)
    try:
        for _ in range(MAX_STEPS):
            node = by.get(cursor)
            if node is None:
                run.status, run.completed_at = "completed", utcnow()
                break
            try:
                kind, value = _step(db, run, node, ctx, dry)
            except Exception as exc:  # noqa: BLE001 - say which step failed and let a person retry
                cfg = node.get("config") or {}
                tries = state.setdefault("tries", {})
                n = tries.get(node["id"], 0)
                if cfg.get("action") != "message_patient" and n < min(_int(cfg.get("retries")), 5):
                    tries[node["id"]] = n + 1
                    _log(run, node, f"failed, trying again ({n + 1} of {_int(cfg.get('retries'))})", error=str(exc)[:200])
                    continue
                _log(run, node, "failed", error=str(exc)[:300])
                if cfg.get("on_error") == "continue":
                    kind, value = "next", None
                else:
                    run.status, run.error = "failed", f"{node.get('label') or node['id']}: {str(exc)[:300]}"
                    state["cursor"] = node["id"]
                    break
            nxt = _following(v.edges, node, value if kind == "next" else None)
            if kind == "delay":
                run.status, run.resume_at, state["cursor"] = "waiting", (now or utcnow()) + timedelta(minutes=value), nxt
                break
            if kind == "approval":
                run.status = "awaiting_approval"
                state["approval"] = {"node": node["id"], "permission": (node.get("config") or {}).get("permission")}
                state["cursor"] = nxt
                break
            cursor = state["cursor"] = nxt
            if cursor is None:
                run.status, run.completed_at = "completed", utcnow()
                break
        else:
            run.status, run.error = "failed", "Stopped after too many steps."
    finally:
        _inside.reset(token)
    run.state = {**state, "ctx": ctx}


def _compare(actual, op: str, expected) -> bool:
    if op in ("gt", "lt"):
        try:
            return float(actual) > float(expected) if op == "gt" else float(actual) < float(expected)
        except (TypeError, ValueError):
            return False
    if op == "in":
        return str(actual).lower() in {x.strip().lower() for x in str(expected).split(",")}
    same = str(actual).lower() == str(expected).lower()
    return same if op == "is" else not same


def _field(ctx: dict, name: str):
    if name == "hour":
        return local_now().hour
    if name == "weekday":
        return local_now().weekday()
    return ctx.get(name, "")


def _fill(text: str, ctx: dict) -> str:
    for k, v in ctx.items():
        text = text.replace("{{" + k + "}}", str(v))
    return text


def _step(db: Session, run: WorkflowRun, node: dict, ctx: dict, dry: bool) -> tuple[str, object]:
    t, c = node["type"], node.get("config") or {}
    if t == "trigger":
        _log(run, node, "started")
        return "next", None
    if t == "condition":
        ok = _compare(_field(ctx, c["field"]), c["op"], c["value"])
        _log(run, node, "yes" if ok else "no")
        return "next", "yes" if ok else "no"
    if t == "decision":
        val = str(_field(ctx, c["field"]))
        _log(run, node, f"value {val}")
        return "next", val
    if t == "delay":
        _log(run, node, f"waiting {c['minutes']} minutes" + (" (skipped in a test)" if dry else ""))
        return ("next", None) if dry else ("delay", _int(c["minutes"]))
    if t == "approval":
        if dry:
            _log(run, node, "approval would be requested (assumed given in a test)")
            return "next", None
        who = staff_with(db, c["permission"])
        for uid in who:
            notify(db, uid, "approval", c.get("title") or "A workflow needs your approval", c.get("body", ""),
                   link=f"/workflows?run={run.id}", entity_type="workflow_run", entity_id=run.id)
        _log(run, node, f"waiting for approval from {len(who)} people")
        return "approval", None
    return _act(db, run, node, ctx, dry)


def _conversation(db: Session, ctx: dict) -> Conversation:
    conv = db.get(Conversation, ctx["conversation_id"]) if ctx.get("conversation_id") else None
    if conv is None:
        raise ValueError("this step needs a conversation, and the event did not come with one")
    return conv


def _act(db: Session, run: WorkflowRun, node: dict, ctx: dict, dry: bool) -> tuple[str, object]:
    t, c = node["type"], node.get("config") or {}
    action = "notify" if t == "notification" else "handover" if t == "handover" else c.get("action")

    def would(what: str) -> tuple[str, object]:
        _log(run, node, f"would {what}", dry_run=True)
        return "next", None

    if action == "notify":
        who = c.get("to", "supervisors")
        if who == "assignee":
            people = {_conversation(db, ctx).assigned_user_id} - {None}
        else:
            people = set(staff_with(db, "sla.supervise" if who == "supervisors" else who.removeprefix("perm:")))
        if dry:
            return would(f"tell {len(people)} people: {_fill(c.get('title', ''), ctx)}")
        for uid in people:
            notify(db, uid, "workflow", _fill(c["title"], ctx), _fill(c.get("body", ""), ctx), link=ctx.get("link", ""))
        _log(run, node, f"told {len(people)} people")
    elif action == "create_task":
        if dry:
            return would(f"create the follow-up '{_fill(c['title'], ctx)}'")
        conv = db.get(Conversation, ctx["conversation_id"]) if ctx.get("conversation_id") else None
        owner = c.get("assign") or "assignee"
        assignee = conv.assigned_user_id if (conv and owner == "assignee") else (None if owner in ("assignee", "unassigned") else owner)
        task = FollowUpTask(title=_fill(c["title"], ctx)[:160], kind=c.get("kind", "follow_up"), priority=c.get("priority", "normal"),
                            due_at=utcnow() + timedelta(minutes=_int(c.get("due_minutes")) or 240),
                            contact_id=ctx.get("contact_id") or (conv.contact_id if conv else None),
                            conversation_id=conv.id if conv else None, assigned_user_id=assignee,
                            detail="Created by a workflow")
        db.add(task)
        db.flush()
        _log(run, node, f"created follow-up {task.id[-6:]}")
    elif action == "set_priority":
        if dry:
            return would(f"set the priority to {c['priority']}")
        _conversation(db, ctx).priority = c["priority"]
        _log(run, node, f"priority set to {c['priority']}")
    elif action == "add_tag":
        if dry:
            return would(f"add the tag {c['tag']}")
        conv = _conversation(db, ctx)
        conv.tags = sorted(set(conv.tags or []) | {str(c["tag"]).strip().lower()[:40]})
        _log(run, node, f"added tag {c['tag']}")
    elif action == "set_department":
        if dry:
            return would("send the conversation to another department")
        _conversation(db, ctx).department_id = c["department_id"]
        _log(run, node, "department changed")
    elif action == "message_patient":
        if dry:
            return would(f"message the patient: {_fill(c['text'], ctx)[:60]}")
        from app.services.conversation import send_notification
        conv = _conversation(db, ctx)
        text = _fill(c.get("text_fr") if (conv.language == "fr" and c.get("text_fr")) else c["text"], ctx)
        from app.core.config import get_settings
        if get_settings().whatsapp_live_enabled and not conv.contact.is_synthetic:
            raise ValueError("Live workflow sends disabled pending provider reconciliation")
        result = send_notification(db, conv.contact, text, "workflow")  # simulated unless a real channel is connected
        _log(run, node, f"message to the patient: {result}", delivery=str(result)[:40])
    elif action == "handover":
        if dry:
            return would("hand the conversation to a person")
        from app.services.conversation import _open_escalation
        conv = _conversation(db, ctx)
        conv.control, conv.status = "human", "awaiting_human"
        _open_escalation(db, conv, "workflow", c.get("priority", "normal"))
        _log(run, node, "handed to a person")
    else:
        raise ValueError("unknown action")
    return "next", None


# ---------------------------------------------------------------- approvals, retries and the periodic job
def decide(db: Session, run: WorkflowRun, user: User, approve: bool) -> None:
    from app.services import approvals
    run = approvals.locked(db, WorkflowRun, run.id)
    ap = (run.state or {}).get("approval")
    if run.status != "awaiting_approval" or not ap:
        raise ValueError("This run is not waiting for approval")
    perms = user.role.permissions or []
    if "*" not in perms and ap["permission"] not in perms:
        raise PermissionError("You cannot approve this step")
    workflow = db.get(WorkflowDefinition, run.workflow_id)
    version = _version(db, workflow, run.version)
    if approvals.messages_patients(version.nodes) and approvals.contributed(db, "workflow", workflow, user.id):
        raise PermissionError("An independent person must decide this step")
    node = {"id": ap["node"], "type": "approval"}
    if not approve:
        run.status, run.completed_at, run.error = "rejected", utcnow(), f"Rejected by {user.full_name}"
        _log(run, node, "rejected", by=user.full_name)
    else:
        _log(run, node, "approved", by=user.full_name)
        run.status, run.state = "running", {**run.state, "approval": None}
        w = db.get(WorkflowDefinition, run.workflow_id)
        execute(db, run, _version(db, w, run.version))
    audit(db, user, "workflow.approve" if approve else "workflow.reject", "workflow_run", run.id)


def retry(db: Session, run: WorkflowRun, user: User) -> None:
    if run.status != "failed":
        raise ValueError("Only a failed run can be retried")
    w = db.get(WorkflowDefinition, run.workflow_id)
    run.status, run.error = "running", ""
    run.state = {**run.state, "tries": {}}
    execute(db, run, _version(db, w, run.version))
    audit(db, user, "workflow.retry", "workflow_run", run.id)


def after_inbound(db: Session, conv: Conversation) -> None:
    """A patient's message was handled: tell the workflows about the after-hours and campaign-answer cases."""
    from app.db.models import Delivery
    from app.services.routing import is_open
    if conv.is_test:
        return
    if not is_open(db):
        emit(db, "message.after_hours", ctx_of(conv), f"{conv.id}:{local_now().date().isoformat()}")
    recent = db.scalar(select(Delivery.id).where(Delivery.contact_id == conv.contact_id, Delivery.status.in_(("sent", "simulated")),
                                                 Delivery.created_at >= utcnow() - timedelta(hours=48)).limit(1))
    if recent:
        emit(db, "campaign.response", ctx_of(conv), f"{conv.id}:{local_now().date().isoformat()}")


def ctx_of(conv: Conversation, **extra) -> dict:
    return {"conversation_id": conv.id, "contact_id": conv.contact_id, "channel": conv.channel, "priority": conv.priority,
            "language": getattr(conv, "language", "") or "", "department_id": conv.department_id or "", "status": conv.status, **extra}


def run_workflows(db: Session, now=None) -> dict:
    """Wake waiting runs, and look for what happens without anyone doing something: silence, missed calls, reminders."""
    now = now or utcnow()
    out = {"resumed": 0, "started": 0}
    for run in db.scalars(select(WorkflowRun).where(WorkflowRun.status == "waiting", WorkflowRun.resume_at <= now)).all():
        w = db.get(WorkflowDefinition, run.workflow_id)
        from app.services import approvals
        run = approvals.locked(db, WorkflowRun, run.id)
        if run.status != "waiting" or not run.resume_at or run.resume_at > now:
            continue
        run.status, run.resume_at = "running", None
        execute(db, run, _version(db, w, run.version), now=now)
        out["resumed"] += 1
    db.commit()
    for w in db.scalars(select(WorkflowDefinition).where(WorkflowDefinition.status == "published")).all():
        v = _version(db, w)
        if not v:
            continue
        cfg = v.trigger_config or {}
        ev = cfg.get("event") if v.trigger_type == "event" else None
        if v.trigger_type == "schedule":
            slot = int(now.timestamp() // (max(_int(cfg.get("every_minutes")), 5) * 60))
            out["started"] += 1 if start(db, w, v, {"kind": "schedule"}, f"schedule:{slot}", now=now) else 0
        elif ev == "message.unanswered":
            cutoff = now - timedelta(minutes=_int(cfg.get("minutes")) or 15)
            for conv in db.scalars(select(Conversation).where(
                    Conversation.last_inbound_at <= cutoff, Conversation.last_inbound_at >= now - timedelta(days=2),
                    Conversation.status.in_(("open", "awaiting_human", "escalated")), Conversation.is_test.is_(False))).all():
                answered = db.scalar(select(Message.id).where(Message.conversation_id == conv.id, Message.direction == "out",
                                                              Message.created_at > conv.last_inbound_at).limit(1))
                if not answered:
                    out["started"] += 1 if start(db, w, v, ctx_of(conv), f"{ev}:{conv.id}:{int(conv.last_inbound_at.timestamp())}") else 0
        elif ev == "call.missed":
            for call in db.scalars(select(CallRecord).where(CallRecord.direction == "inbound", CallRecord.ended_at.is_not(None),
                                                            CallRecord.turns == 0, CallRecord.status != "transferred",
                                                            CallRecord.ended_at >= now - timedelta(days=1))).all():
                ctx = {"call_id": call.id, "contact_id": call.contact_id or "", "conversation_id": call.conversation_id or "", "channel": "voice"}
                out["started"] += 1 if start(db, w, v, ctx, f"{ev}:{call.id}") else 0
        elif ev == "appointment.reminder":
            ahead = local_now() + timedelta(hours=_int(cfg.get("hours_before")) or 24)
            for a in db.scalars(select(Appointment).join(AppointmentSlot).where(
                    Appointment.status == "booked", AppointmentSlot.start_at <= ahead, AppointmentSlot.start_at > local_now())).all():
                out["started"] += 1 if start(db, w, v, {"appointment_ref": a.ref, "contact_id": a.contact_id or "", "kind": "appointment"}, f"{ev}:{a.id}") else 0
    db.commit()
    return out
