"""Workflow designs, versions, tests and runs. Designs are edited as drafts; only a published version ever runs."""
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import Page, current_user, get_db, get_or_404, require
from app.core.security import utcnow
from app.db.models import Conversation, User, WorkflowDefinition, WorkflowRun, WorkflowVersion
from app.services import approvals
from app.services import workflows as engine
from app.services.common import audit

router = APIRouter()


def out(w: WorkflowDefinition) -> dict:
    return {"id": w.id, "name": w.name, "description": w.description, "trigger_type": w.trigger_type,
            "trigger_config": w.trigger_config, "nodes": w.nodes, "edges": w.edges, "status": w.status,
            "version": w.version, "published_version": w.published_version, "total_runs": w.total_runs,
            "last_run_at": w.last_run_at.isoformat() if w.last_run_at else None, "created_by": w.created_by,
            "created_at": w.created_at.isoformat(), "updated_at": w.updated_at.isoformat(),
            "check": engine.validate(w.trigger_type, w.trigger_config or {}, w.nodes or [], w.edges or []),
            "has_unpublished_changes": w.published_version is not None and w.version != w.published_version}


def run_out(r: WorkflowRun) -> dict:
    return {"id": r.id, "workflow_id": r.workflow_id, "status": r.status, "version": r.version, "is_test": r.is_test,
            "trigger_data": {k: v for k, v in (r.trigger_data or {}).items() if k in ("event", "kind", "channel", "priority", "conversation_id", "appointment_ref")},
            "execution_log": r.execution_log, "error": r.error, "started_at": r.started_at.isoformat(),
            "completed_at": r.completed_at.isoformat() if r.completed_at else None,
            "resume_at": r.resume_at.isoformat() if r.resume_at else None,
            "approval": ({"permission": r.state["approval"]["permission"]} if (r.state or {}).get("approval") else None)}


class WorkflowIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=1000)
    trigger_type: str = Field(pattern="^(event|schedule|manual)$")
    trigger_config: dict = Field(default_factory=dict)
    nodes: list = Field(default_factory=list, max_length=40)
    edges: list = Field(default_factory=list, max_length=120)


@router.get("/workflows/meta")
def meta(_: User = Depends(require("settings.manage"))):
    return {"events": engine.EVENTS, "fields": engine.FIELDS, "ops": engine.OPS, "actions": engine.ACTIONS,
            "node_types": [t for t in engine.NODE_TYPES if t != "trigger"]}


@router.get("/workflows")
def list_workflows(status: str | None = None, _: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
    stmt = select(WorkflowDefinition).order_by(WorkflowDefinition.created_at.desc())
    if status:
        stmt = stmt.where(WorkflowDefinition.status == status)
    return {"items": [out(w) for w in db.scalars(stmt).all()]}


@router.post("/workflows")
def create(body: WorkflowIn, user: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
    w = WorkflowDefinition(**body.model_dump(), created_by=user.id, last_edited_by=user.id)
    db.add(w)
    db.flush()
    audit(db, user, "workflow.create", "workflow", w.id, {"name": w.name})
    db.commit()
    return out(w)


@router.get("/workflows/{wid}")
def get(wid: str, _: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
    return out(get_or_404(db, WorkflowDefinition, wid))


@router.put("/workflows/{wid}")
def update(wid: str, body: WorkflowIn, user: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
    w = approvals.locked(db, WorkflowDefinition, wid)
    if w.status == "archived":
        raise HTTPException(409, "An archived workflow cannot be changed")
    for k, v in body.model_dump().items():
        setattr(w, k, v)
    w.version += 1  # the live version keeps running until this one is published
    w.last_edited_by = user.id
    audit(db, user, "workflow.update", "workflow", w.id, {"version": w.version})
    db.commit()
    return out(w)


@router.post("/workflows/{wid}/publish")
def publish(wid: str, user: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
    w = approvals.locked(db, WorkflowDefinition, wid)
    if w.status == "archived":
        raise HTTPException(409, "An archived workflow cannot be published")
    if w.published_version == w.version and w.status == "published":
        raise HTTPException(409, "Nothing has changed since it was published")
    check = engine.validate(w.trigger_type, w.trigger_config or {}, w.nodes or [], w.edges or [])
    if check["errors"]:
        raise HTTPException(422, "Fix these first: " + " ".join(check["errors"][:3]))
    approvals.authorise_workflow_publish(db, w, user)  # a workflow that messages patients is a bulk sender: someone else must authorise it
    if db.scalar(select(WorkflowVersion.id).where(WorkflowVersion.workflow_id == w.id, WorkflowVersion.number == w.version)) is None:
        db.add(WorkflowVersion(workflow_id=w.id, number=w.version, trigger_type=w.trigger_type, trigger_config=w.trigger_config,
                               nodes=w.nodes, edges=w.edges, published_by=user.id))
    w.published_version, w.status = w.version, "published"
    audit(db, user, "workflow.publish", "workflow", w.id, {"version": w.version})
    if approvals.messages_patients(w.nodes):
        approvals.record(db, "workflow", w, "publish", user, f"version {w.version}", "draft", "published")
    db.commit()
    return out(w)


@router.post("/workflows/{wid}/pause")
def pause(wid: str, user: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
    w = approvals.locked(db, WorkflowDefinition, wid)
    if w.status != "published":
        raise HTTPException(409, "Only a published workflow can be paused")
    w.status = "paused"
    audit(db, user, "workflow.pause", "workflow", w.id)
    db.commit()
    return out(w)


@router.post("/workflows/{wid}/archive")
def archive(wid: str, user: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
    w = approvals.locked(db, WorkflowDefinition, wid)
    w.status = "archived"
    audit(db, user, "workflow.archive", "workflow", w.id)
    db.commit()
    return out(w)


@router.get("/workflows/{wid}/versions")
def versions(wid: str, _: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
    get_or_404(db, WorkflowDefinition, wid)
    rows = db.scalars(select(WorkflowVersion).where(WorkflowVersion.workflow_id == wid).order_by(WorkflowVersion.number.desc())).all()
    return {"items": [{"number": v.number, "note": v.note, "created_at": v.created_at.isoformat(), "published_by": v.published_by,
                       "steps": len(v.nodes or [])} for v in rows]}


@router.post("/workflows/{wid}/restore/{number}")
def restore(wid: str, number: int, user: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
    """Copy an old published version back into the draft. It runs only after it is published again."""
    w = approvals.locked(db, WorkflowDefinition, wid)
    v = db.scalar(select(WorkflowVersion).where(WorkflowVersion.workflow_id == wid, WorkflowVersion.number == number))
    if v is None:
        raise HTTPException(404, "No such version")
    w.trigger_type, w.trigger_config, w.nodes, w.edges = v.trigger_type, v.trigger_config, v.nodes, v.edges
    w.version += 1
    w.last_edited_by = user.id
    audit(db, user, "workflow.restore", "workflow", w.id, {"from": number, "draft": w.version})
    db.commit()
    return out(w)


class TestIn(BaseModel):
    context: dict = Field(default_factory=dict)


@router.post("/workflows/{wid}/test")
def test(wid: str, body: TestIn, user: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
    """Walk the current draft with a sample event. Nothing is changed, sent or created: each step says what it would do."""
    w = get_or_404(db, WorkflowDefinition, wid)
    check = engine.validate(w.trigger_type, w.trigger_config or {}, w.nodes or [], w.edges or [])
    if check["errors"]:
        raise HTTPException(422, "Fix these first: " + " ".join(check["errors"][:3]))
    snap = WorkflowVersion(workflow_id=w.id, number=w.version, trigger_type=w.trigger_type, trigger_config=w.trigger_config, nodes=w.nodes, edges=w.edges)
    ctx = {k: v for k, v in body.context.items() if isinstance(k, str) and isinstance(v, (str, int, float))}
    run = engine.start(db, w, snap, ctx, None, test=True)
    db.refresh(w)
    audit(db, user, "workflow.test", "workflow", w.id, {"run": run.id if run else None})
    db.commit()
    return run_out(run)


class RunIn(BaseModel):
    conversation_id: str | None = None


@router.post("/workflows/{wid}/run")
def run_now(wid: str, body: RunIn, user: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
    """Start a published workflow by hand. The steps are real: staff are told, follow-ups are made."""
    w = get_or_404(db, WorkflowDefinition, wid)
    v = engine._version(db, w)
    if w.status != "published" or v is None:
        raise HTTPException(409, "Only a published workflow can be started")
    ctx = {"kind": "manual", "started_by": user.full_name}
    if body.conversation_id:
        ctx.update(engine.ctx_of(get_or_404(db, Conversation, body.conversation_id)))
    run = engine.start(db, w, v, ctx, f"manual:{uuid.uuid4().hex}")
    audit(db, user, "workflow.run", "workflow_run", run.id if run else None, {"workflow_id": w.id, "version": v.number})
    db.commit()
    return run_out(run)


@router.get("/workflows/{wid}/runs")
def runs(wid: str, page: Page = Depends(), _: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
    get_or_404(db, WorkflowDefinition, wid)
    stmt = select(WorkflowRun).where(WorkflowRun.workflow_id == wid).order_by(WorkflowRun.started_at.desc())
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    return {"total": total, "items": [run_out(r) for r in db.scalars(stmt.offset(page.offset).limit(page.limit)).all()]}


@router.get("/workflow-runs/waiting")
def waiting(user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Runs that need this person's approval."""
    perms = set(user.role.permissions or [])
    rows = db.scalars(select(WorkflowRun).where(WorkflowRun.status == "awaiting_approval").order_by(WorkflowRun.started_at)).all()
    items = [r for r in rows if "*" in perms or (r.state or {}).get("approval", {}).get("permission") in perms]
    names = {w.id: w.name for w in db.scalars(select(WorkflowDefinition).where(WorkflowDefinition.id.in_([r.workflow_id for r in items] or [""]))).all()}
    return {"items": [{**run_out(r), "workflow": names.get(r.workflow_id, "")} for r in items]}


def _run(db: Session, rid: str) -> WorkflowRun:
    return get_or_404(db, WorkflowRun, rid)


@router.post("/workflow-runs/{rid}/approve")
def approve(rid: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return _decide(db, rid, user, True)


@router.post("/workflow-runs/{rid}/reject")
def reject(rid: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return _decide(db, rid, user, False)


def _decide(db: Session, rid: str, user: User, yes: bool) -> dict:
    r = _run(db, rid)
    try:
        engine.decide(db, r, user, yes)
    except PermissionError as e:
        raise HTTPException(403, str(e)) from None
    except ValueError as e:
        raise HTTPException(409, str(e)) from None
    db.commit()
    return run_out(r)


@router.post("/workflow-runs/{rid}/retry")
def retry(rid: str, user: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
    r = _run(db, rid)
    try:
        engine.retry(db, r, user)
    except ValueError as e:
        raise HTTPException(409, str(e)) from None
    db.commit()
    return run_out(r)


@router.post("/workflow-runs/{rid}/cancel")
def cancel(rid: str, user: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
    r = _run(db, rid)
    if r.status not in ("waiting", "awaiting_approval", "failed"):
        raise HTTPException(409, "This run has already finished")
    r.status, r.completed_at, r.resume_at = "cancelled", utcnow(), None
    audit(db, user, "workflow.cancel", "workflow_run", r.id)
    db.commit()
    return run_out(r)
