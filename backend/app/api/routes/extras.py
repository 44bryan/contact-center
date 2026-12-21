"""Automation, reports, backups, simulated voice calls, patient feedback and the public website-chat API."""
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.ai.messages import msg
from app.api.deps import Page, client_ip, get_or_404, require
from app.channels.voice import dtmf_to_text, to_speech
from app.core.automation import SlidingWindowLimiter
from app.core.config import get_settings
from app.core.reports import PERIODS, REPORT_COLUMNS, BackupError, aggregate, to_csv, to_pdf, to_xlsx
from app.core.security import utcnow
from app.db.models import AutomationRun, BackupRecord, CallRecord, Contact, Conversation, ConversationTag, Message, Notification, SavedReply, SurveyResponse, User, WorkflowDefinition, WorkflowRun, uid
from app.db.session import get_db
from app.services import automation as auto
from app.services import conversation as svc
from app.services.common import audit, get_setting, set_setting

router = APIRouter()


# ---------------------------------------------------------------- notifications
@router.get("/notifications")
def list_notifications(unread_only: bool = False, page: Page = Depends(),
                       user: User = Depends(require("conversations.view")), db: Session = Depends(get_db)):
    stmt = select(Notification).where(Notification.user_id == user.id)
    if unread_only:
        stmt = stmt.where(Notification.is_read.is_(False))
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    unread = db.scalar(select(func.count()).select_from(
        select(Notification).where(Notification.user_id == user.id, Notification.is_read.is_(False)).subquery()))
    rows = db.scalars(stmt.order_by(Notification.created_at.desc()).limit(page.limit).offset(page.offset)).all()
    return {"total": total, "unread": unread, "items": [
        {"id": n.id, "kind": n.kind, "title": n.title, "body": n.body, "link": n.link,
         "entity_type": n.entity_type, "entity_id": n.entity_id,
         "is_read": n.is_read, "created_at": n.created_at.isoformat()} for n in rows]}


@router.post("/notifications/{notification_id}/read")
def mark_notification_read(notification_id: str, user: User = Depends(require("conversations.view")),
                           db: Session = Depends(get_db)):
    n = db.get(Notification, notification_id)
    if not n or n.user_id != user.id:
        raise HTTPException(404, "Notification not found")
    n.is_read = True
    db.commit()
    return {"ok": True}


@router.post("/notifications/read-all")
def mark_all_read(user: User = Depends(require("conversations.view")), db: Session = Depends(get_db)):
    for n in db.scalars(select(Notification).where(Notification.user_id == user.id, Notification.is_read.is_(False))).all():
        n.is_read = True
    db.commit()
    return {"ok": True}


# ---------------------------------------------------------------- automation
@router.get("/automation")
def automation(_: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
    runs = db.scalars(select(AutomationRun).where(AutomationRun.kind.not_like("sla_%")).order_by(AutomationRun.created_at.desc()).limit(100)).all()
    s = get_settings()
    return {"settings": get_setting(db, "automation"), "scheduler_in_process": s.run_scheduler,
            "whatsapp_live": s.whatsapp_live_enabled,
            "runs": [{"id": r.id, "kind": r.kind, "target_ref": r.target_ref, "status": r.status,
                      "created_at": r.created_at.isoformat()} for r in runs]}


class AutomationIn(BaseModel):
    reminders_enabled: bool
    reminder_offsets_hours: list[int] = Field(max_length=5)
    survey_enabled: bool
    ticket_notifications_enabled: bool
    whatsapp_reminder_template: str = Field(default="", max_length=100, pattern=r"^[a-z0-9_]*$")


@router.put("/automation/settings")
def automation_settings(body: AutomationIn, user: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
    if any(h < 1 or h > 168 for h in body.reminder_offsets_hours):
        raise HTTPException(422, "Reminder offsets must be between 1 and 168 hours")
    value = {**body.model_dump(), "reminder_offsets_hours": sorted(set(body.reminder_offsets_hours), reverse=True)}
    set_setting(db, "automation", value, user.id)
    audit(db, user, "automation.settings", "setting", "automation", value)
    db.commit()
    return value


@router.post("/automation/run")
def automation_run(user: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
    result = auto.run_automation(db)
    audit(db, user, "automation.run", "automation", "", result)
    db.commit()
    return result


# ---------------------------------------------------------------- reports
MIME = {"csv": "text/csv", "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "pdf": "application/pdf"}


@router.get("/reports/operational")
def operational_report(period: str = Query("daily"), days: int = Query(30, ge=1, le=1830), channel: str | None = None,
                       format: str = Query("json", pattern="^(json|csv|xlsx|pdf)$"),
                       user: User = Depends(require("dashboard.view")), db: Session = Depends(get_db)):
    if period not in PERIODS:
        raise HTTPException(422, f"period must be one of {', '.join(PERIODS)}")
    rows = aggregate(auto.collect_report_events(db, utcnow() - timedelta(days=days), channel), period)
    s = get_settings()
    title = f"{s.hospital_name} contact centre — {period} report (last {days} days)"
    if format == "json":
        return {"title": title, "period": period, "days": days, "app_mode": s.app_mode,
                "columns": [{"key": k, "label": label} for k, label in REPORT_COLUMNS], "rows": rows,
                "note": "Playground test traffic is excluded. Costs are estimates."}
    subtitle = f"Generated {utcnow():%Y-%m-%d %H:%M} UTC · mode: {s.app_mode}" + (" · INCLUDES SYNTHETIC DEMONSTRATION DATA" if s.app_mode == "demo" else "")
    data = to_csv(rows) if format == "csv" else to_xlsx(rows, title) if format == "xlsx" else to_pdf(rows, title, subtitle)
    audit(db, user, "report.export", "report", "", {"period": period, "days": days, "format": format})
    db.commit()
    return Response(content=data, media_type=MIME[format],
                    headers={"Content-Disposition": f'attachment; filename="micei-{period}-report.{format}"'})


@router.get("/feedback")
def feedback(page: Page = Depends(), _: User = Depends(require("dashboard.view", "tickets.view")), db: Session = Depends(get_db)):
    total, avg = db.execute(select(func.count(), func.avg(SurveyResponse.rating))).one()
    dist = dict(db.execute(select(SurveyResponse.rating, func.count()).group_by(SurveyResponse.rating)).all())
    rows = db.scalars(select(SurveyResponse).order_by(SurveyResponse.created_at.desc()).limit(page.limit).offset(page.offset)).all()
    return {"responses": total, "average": round(float(avg), 2) if avg is not None else None,
            "distribution": {str(i): dist.get(i, 0) for i in range(1, 6)},
            "items": [{"id": r.id, "rating": r.rating, "conversation_id": r.conversation_id, "is_synthetic": r.is_synthetic,
                       "created_at": r.created_at.isoformat()} for r in rows]}


# ---------------------------------------------------------------- backups
def backup_out(b: BackupRecord) -> dict:
    return {"id": b.id, "filename": b.filename, "size_bytes": b.size_bytes, "sha256": b.sha256, "status": b.status,
            "detail": b.detail, "created_at": b.created_at.isoformat()}


@router.get("/backups")
def backups(_: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
    s = get_settings()
    rows = db.scalars(select(BackupRecord).order_by(BackupRecord.created_at.desc()).limit(50)).all()
    return {"key_configured": bool(s.backup_key), "directory": s.backup_dir, "items": [backup_out(b) for b in rows]}


@router.post("/backups/run")
def backup_run(user: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
    try:
        rec = auto.create_backup(db, user.id)
    except (BackupError, OSError) as exc:
        raise HTTPException(409, str(exc)) from None
    audit(db, user, "backup.create", "backup", rec.id, {"filename": rec.filename, "size": rec.size_bytes})
    db.commit()
    return backup_out(rec)


@router.post("/backups/{backup_id}/verify")
def backup_verify(backup_id: str, user: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
    rec = get_or_404(db, BackupRecord, backup_id)
    result = auto.verify_backup(db, rec)
    audit(db, user, "backup.verify", "backup", rec.id, {"ok": result["ok"]})
    db.commit()
    return {**result, "record": backup_out(rec)}


# ---------------------------------------------------------------- simulated voice calls
def call_out(c: CallRecord) -> dict:
    end = c.ended_at or utcnow()
    return {"id": c.id, "phone": c.phone, "direction": c.direction, "status": c.status, "disposition": c.disposition,
            "turns": c.turns, "is_simulated": c.is_simulated, "conversation_id": c.conversation_id,
            "started_at": c.started_at.isoformat(), "ended_at": c.ended_at.isoformat() if c.ended_at else None,
            "duration_seconds": int((end - c.started_at).total_seconds())}


class CallStartIn(BaseModel):
    phone: str = Field(pattern=r"^\+?\d{8,15}$")


@router.post("/calls/simulate/start")
def call_start(body: CallStartIn, _: User = Depends(require("conversations.reply", "ai.playground")), db: Session = Depends(get_db)):
    """Start a SIMULATED inbound call: typed text stands in for speech. No telephone network is involved."""
    if get_settings().is_production:
        raise HTTPException(403, "The call simulator is disabled in production mode")
    # a new call always starts a fresh voice conversation
    contact = db.scalar(select(Contact).where(Contact.phone == body.phone))
    if contact:
        for conv in db.scalars(select(Conversation).where(Conversation.contact_id == contact.id, Conversation.channel == "voice",
                                                          Conversation.status != "closed")).all():
            conv.status = "closed"
    call = CallRecord(phone=body.phone, contact_id=contact.id if contact else None)
    db.add(call)
    db.commit()
    return call_out(call)


class CallSayIn(BaseModel):
    text: str = Field(default="", max_length=1000)
    dtmf: str = Field(default="", max_length=20)


@router.post("/calls/{call_id}/say")
def call_say(call_id: str, body: CallSayIn, _: User = Depends(require("conversations.reply", "ai.playground")), db: Session = Depends(get_db)):
    call = get_or_404(db, CallRecord, call_id)
    if call.status != "in_progress":
        raise HTTPException(409, f"This call is {call.status.replace('_', ' ')}")
    heard = body.text.strip() or dtmf_to_text(body.dtmf)
    if not heard:
        raise HTTPException(422, "Provide spoken text or keypad digits")
    res = svc.handle_inbound(db, channel="voice", sender=call.phone, text=heard, synthetic=True)
    call = db.get(CallRecord, call_id)
    call.turns += 1
    call.conversation_id = res.get("conversation_id")
    conv = db.get(Conversation, call.conversation_id) if call.conversation_id else None
    if conv and not call.contact_id:
        call.contact_id = conv.contact_id
    transferred = bool(conv and conv.control == "human")
    if transferred:
        call.status, call.disposition = "transferred", res.get("escalation_reason") or "transferred_to_human"
    db.commit()
    return {"call": call_out(call), "heard": heard, "spoken": to_speech(res["reply"]) if res.get("reply") else None,
            "transferred": transferred, "intent": res.get("intent"), "language": res.get("language"),
            "note": "SIMULATED: text stands in for speech recognition and synthesis."}


@router.post("/calls/{call_id}/hangup")
def call_hangup(call_id: str, _: User = Depends(require("conversations.reply", "ai.playground")), db: Session = Depends(get_db)):
    call = get_or_404(db, CallRecord, call_id)
    if call.ended_at is None:
        call.ended_at = utcnow()
        if call.status == "in_progress":
            call.status, call.disposition = "completed", call.disposition or "handled_by_ai"
        conv = db.get(Conversation, call.conversation_id) if call.conversation_id else None
        if conv and conv.control == "ai":
            conv.status = "closed"
        db.commit()
    return call_out(call)


@router.get("/calls")
def calls(page: Page = Depends(), _: User = Depends(require("conversations.view")), db: Session = Depends(get_db)):
    rows = db.scalars(select(CallRecord).order_by(CallRecord.started_at.desc()).limit(page.limit).offset(page.offset)).all()
    return {"items": [call_out(c) for c in rows],
            "live_voice": False, "note": "Live Issabel/Asterisk integration is not implemented; all calls here are simulated."}


# ---------------------------------------------------------------- saved replies
def saved_reply_out(r: SavedReply) -> dict:
    return {"id": r.id, "title": r.title, "body_en": r.body_en, "body_fr": r.body_fr,
            "category": r.category, "scope": r.scope, "owner_id": r.owner_id,
            "department_id": r.department_id, "usage_count": r.usage_count,
            "created_at": r.created_at.isoformat(), "updated_at": r.updated_at.isoformat()}


class SavedReplyIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    body_en: str = Field(default="", max_length=4000)
    body_fr: str = Field(default="", max_length=4000)
    category: str = Field(default="General", max_length=80)
    scope: str = Field(default="personal", pattern="^(personal|department|organization)$")
    department_id: str | None = None


def _saved_reply_visible(user: User) -> list:
    """Build SQLAlchemy filter clauses for saved-reply visibility."""
    clauses = [
        SavedReply.owner_id == user.id,                           # personal
        SavedReply.scope == "organization",                       # org-wide
    ]
    if user.department_id:
        clauses.append(
            (SavedReply.scope == "department") & (SavedReply.department_id == user.department_id)
        )
    return clauses


@router.get("/saved-replies")
def list_saved_replies(scope: str | None = None, q: str | None = Query(None, max_length=100),
                       page: Page = Depends(), user: User = Depends(require("conversations.reply")),
                       db: Session = Depends(get_db)):
    stmt = select(SavedReply).where(or_(*_saved_reply_visible(user)))
    if scope:
        stmt = stmt.where(SavedReply.scope == scope)
    if q:
        like = f"%{q.lower()}%"
        stmt = stmt.where(or_(func.lower(SavedReply.title).like(like),
                               func.lower(SavedReply.body_en).like(like),
                               func.lower(SavedReply.body_fr).like(like)))
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.order_by(SavedReply.usage_count.desc(), SavedReply.updated_at.desc())
                      .limit(page.limit).offset(page.offset)).all()
    return {"total": total, "items": [saved_reply_out(r) for r in rows]}


@router.get("/saved-replies/{reply_id}")
def get_saved_reply(reply_id: str, user: User = Depends(require("conversations.reply")),
                    db: Session = Depends(get_db)):
    r = get_or_404(db, SavedReply, reply_id)
    # Visibility check
    visible_ids = {r.id for r in db.scalars(
        select(SavedReply).where(SavedReply.id == reply_id, or_(*_saved_reply_visible(user)))
    ).all()}
    if r.id not in visible_ids:
        raise HTTPException(404, "SavedReply not found")
    return saved_reply_out(r)


@router.post("/saved-replies")
def create_saved_reply(body: SavedReplyIn, user: User = Depends(require("conversations.reply")),
                       db: Session = Depends(get_db)):
    if body.scope == "department" and not body.department_id:
        raise HTTPException(422, "department_id is required for department-scoped replies")
    r = SavedReply(title=body.title, body_en=body.body_en, body_fr=body.body_fr,
                   category=body.category, scope=body.scope, owner_id=user.id,
                   department_id=body.department_id)
    db.add(r)
    db.commit()
    db.refresh(r)
    return saved_reply_out(r)


@router.put("/saved-replies/{reply_id}")
def update_saved_reply(reply_id: str, body: SavedReplyIn,
                       user: User = Depends(require("conversations.reply")),
                       db: Session = Depends(get_db)):
    r = get_or_404(db, SavedReply, reply_id)
    if r.owner_id != user.id:
        raise HTTPException(403, "You can only edit your own saved replies")
    if body.scope == "department" and not body.department_id:
        raise HTTPException(422, "department_id is required for department-scoped replies")
    r.title, r.body_en, r.body_fr = body.title, body.body_en, body.body_fr
    r.category, r.scope, r.department_id = body.category, body.scope, body.department_id
    db.commit()
    db.refresh(r)
    return saved_reply_out(r)


@router.delete("/saved-replies/{reply_id}")
def delete_saved_reply(reply_id: str, user: User = Depends(require("conversations.reply")),
                       db: Session = Depends(get_db)):
    r = get_or_404(db, SavedReply, reply_id)
    if r.owner_id != user.id:
        raise HTTPException(403, "You can only delete your own saved replies")
    db.delete(r)
    db.commit()
    return {"ok": True}


@router.post("/saved-replies/{reply_id}/use")
def use_saved_reply(reply_id: str, user: User = Depends(require("conversations.reply")),
                    db: Session = Depends(get_db)):
    r = get_or_404(db, SavedReply, reply_id)
    visible_ids = {r.id for r in db.scalars(
        select(SavedReply).where(SavedReply.id == reply_id, or_(*_saved_reply_visible(user)))
    ).all()}
    if r.id not in visible_ids:
        raise HTTPException(404, "SavedReply not found")
    r.usage_count += 1
    db.commit()
    return {"ok": True, "usage_count": r.usage_count}


# ---------------------------------------------------------------- Workflow Builder
def workflow_out(w: WorkflowDefinition) -> dict:
    return {"id": w.id, "name": w.name, "description": w.description,
            "trigger_type": w.trigger_type, "trigger_config": w.trigger_config,
            "nodes": w.nodes, "edges": w.edges,
            "status": w.status, "version": w.version,
            "total_runs": w.total_runs, "last_run_at": w.last_run_at.isoformat() if w.last_run_at else None,
            "created_by": w.created_by,
            "created_at": w.created_at.isoformat(), "updated_at": w.updated_at.isoformat()}


def workflow_run_out(r: WorkflowRun) -> dict:
    return {"id": r.id, "workflow_id": r.workflow_id, "status": r.status,
            "trigger_data": r.trigger_data, "execution_log": r.execution_log,
            "error": r.error,
            "started_at": r.started_at.isoformat(),
            "completed_at": r.completed_at.isoformat() if r.completed_at else None}


class WorkflowIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=1000)
    trigger_type: str = Field(pattern="^(event|schedule|webhook|manual)$")
    trigger_config: dict = Field(default_factory=dict)
    nodes: list = Field(default_factory=list)
    edges: list = Field(default_factory=list)


@router.get("/workflows")
def list_workflows(status: str | None = None,
                   user: User = Depends(require("settings.manage")),
                   db: Session = Depends(get_db)):
    stmt = select(WorkflowDefinition).order_by(WorkflowDefinition.created_at.desc())
    if status:
        stmt = stmt.where(WorkflowDefinition.status == status)
    rows = db.scalars(stmt).all()
    return {"items": [workflow_out(w) for w in rows]}


@router.post("/workflows")
def create_workflow(body: WorkflowIn, user: User = Depends(require("settings.manage")),
                    db: Session = Depends(get_db)):
    w = WorkflowDefinition(**body.model_dump(), created_by=user.id)
    db.add(w)
    db.flush()
    audit(db, user, "workflow.create", "workflow", w.id, {"name": w.name})
    db.commit()
    return workflow_out(w)


@router.get("/workflows/{workflow_id}")
def get_workflow(workflow_id: str, user: User = Depends(require("settings.manage")),
                 db: Session = Depends(get_db)):
    return workflow_out(get_or_404(db, WorkflowDefinition, workflow_id))


@router.put("/workflows/{workflow_id}")
def update_workflow(workflow_id: str, body: WorkflowIn,
                    user: User = Depends(require("settings.manage")),
                    db: Session = Depends(get_db)):
    w = get_or_404(db, WorkflowDefinition, workflow_id)
    for k, v in body.model_dump().items():
        setattr(w, k, v)
    w.version += 1
    audit(db, user, "workflow.update", "workflow", w.id, {"version": w.version})
    db.commit()
    db.refresh(w)
    return workflow_out(w)


@router.post("/workflows/{workflow_id}/publish")
def publish_workflow(workflow_id: str, user: User = Depends(require("settings.manage")),
                     db: Session = Depends(get_db)):
    w = get_or_404(db, WorkflowDefinition, workflow_id)
    if w.status not in ("draft", "paused"):
        raise HTTPException(400, f"Cannot publish a workflow in '{w.status}' state")
    w.status = "published"
    audit(db, user, "workflow.publish", "workflow", w.id, {})
    db.commit()
    return workflow_out(w)


@router.post("/workflows/{workflow_id}/pause")
def pause_workflow(workflow_id: str, user: User = Depends(require("settings.manage")),
                   db: Session = Depends(get_db)):
    w = get_or_404(db, WorkflowDefinition, workflow_id)
    if w.status != "published":
        raise HTTPException(400, "Only published workflows can be paused")
    w.status = "paused"
    audit(db, user, "workflow.pause", "workflow", w.id, {})
    db.commit()
    return workflow_out(w)


@router.post("/workflows/{workflow_id}/archive")
def archive_workflow(workflow_id: str, user: User = Depends(require("settings.manage")),
                     db: Session = Depends(get_db)):
    w = get_or_404(db, WorkflowDefinition, workflow_id)
    w.status = "archived"
    audit(db, user, "workflow.archive", "workflow", w.id, {})
    db.commit()
    return workflow_out(w)


@router.get("/workflows/{workflow_id}/runs")
def list_workflow_runs(workflow_id: str, page: Page = Depends(),
                       user: User = Depends(require("settings.manage")),
                       db: Session = Depends(get_db)):
    get_or_404(db, WorkflowDefinition, workflow_id)
    stmt = (select(WorkflowRun)
            .where(WorkflowRun.workflow_id == workflow_id)
            .order_by(WorkflowRun.started_at.desc()))
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.offset(page.offset).limit(page.limit)).all()
    return {"total": total, "items": [workflow_run_out(r) for r in rows]}


@router.post("/workflows/{workflow_id}/run")
def trigger_workflow_run(workflow_id: str, user: User = Depends(require("settings.manage")),
                         db: Session = Depends(get_db)):
    w = get_or_404(db, WorkflowDefinition, workflow_id)
    if w.status != "published":
        raise HTTPException(400, "Only published workflows can be triggered")
    run = WorkflowRun(workflow_id=w.id, trigger_data={"triggered_by": user.id, "type": "manual"})
    db.add(run)
    w.total_runs += 1
    w.last_run_at = utcnow()
    # Simulate instant completion for now
    run.status = "completed"
    run.completed_at = utcnow()
    run.execution_log = [{"step": "start", "ts": utcnow().isoformat()},
                         {"step": "complete", "ts": utcnow().isoformat(), "note": "Simulated execution"}]
    db.flush()
    audit(db, user, "workflow.run", "workflow_run", run.id, {"workflow_id": w.id, "simulated": True})
    db.commit()
    return workflow_run_out(run)


# ---------------------------------------------------------------- public website chat (no staff login)
public_router = APIRouter()
_message_limiter = SlidingWindowLimiter(15, 60)       # per chat session
_session_limiter = SlidingWindowLimiter(10, 3600)     # new sessions per IP address


def _webchat_enabled(db: Session) -> None:
    if not get_setting(db, "webchat_enabled"):
        raise HTTPException(403, "Website chat is disabled")


def _session_id(token: str) -> str:
    try:
        sid = jwt.decode(token, get_settings().jwt_secret, algorithms=["HS256"]).get("wc")
    except jwt.PyJWTError:
        sid = None
    if not sid:
        raise HTTPException(401, "Chat session expired")
    return sid


class WebSessionIn(BaseModel):
    consent: bool
    language: str = Field(default="en", pattern="^(en|fr)$")


@public_router.post("/public/webchat/session")
def webchat_session(body: WebSessionIn, request: Request, db: Session = Depends(get_db)):
    _webchat_enabled(db)
    if not body.consent:
        raise HTTPException(422, "Consent to the privacy notice is required to start a chat")
    if not _session_limiter.allow(client_ip(request)):
        raise HTTPException(429, "Too many chat sessions from this address. Please try again later.")
    sid = uid()[:20]
    contact = svc.get_or_create_contact(db, f"web:{sid}", "Website visitor", synthetic=get_settings().app_mode == "demo")
    contact.consent_status, contact.preferred_language = "opted_in", body.language
    db.commit()
    token = jwt.encode({"wc": sid, "exp": datetime.now(timezone.utc) + timedelta(hours=12)}, get_settings().jwt_secret, algorithm="HS256")
    return {"token": token, "hospital": get_settings().hospital_name}


class WebMessageIn(BaseModel):
    token: str = Field(max_length=600)
    text: str = Field(min_length=1, max_length=1000)


@public_router.post("/public/webchat/message")
def webchat_message(body: WebMessageIn, db: Session = Depends(get_db)):
    _webchat_enabled(db)
    sid = _session_id(body.token)
    if not _message_limiter.allow(sid):
        return {"reply": msg("rate_limited", "en"), "handled_by": "system"}
    res = svc.handle_inbound(db, channel="webchat", sender=f"web:{sid}", text=body.text,
                             synthetic=get_settings().app_mode == "demo")
    return {"reply": res.get("reply"), "handled_by": res.get("handled_by"), "escalated": bool(res.get("escalated"))}


class WebPollIn(BaseModel):
    token: str = Field(max_length=600)


@public_router.post("/public/webchat/messages")
def poll_webchat(body: WebPollIn, db: Session = Depends(get_db)):
    return webchat_messages(body.token, db)


@public_router.get("/public/webchat/messages", deprecated=True)
def webchat_messages(token: str = Query(max_length=600), db: Session = Depends(get_db)):
    """Lets the widget pick up replies written by human agents. Internal notes are never returned."""
    _webchat_enabled(db)
    contact = db.scalar(select(Contact).where(Contact.phone == f"web:{_session_id(token)}"))
    if contact is None:
        return {"items": []}
    rows = db.scalars(select(Message).join(Conversation, Message.conversation_id == Conversation.id).where(
        Conversation.contact_id == contact.id, Conversation.channel == "webchat", Message.direction.in_(("in", "out")))
        .order_by(Message.created_at.desc()).limit(200)).all()[::-1]
    return {"items": [{"id": m.id, "direction": m.direction, "body": m.body,
                       "from": "you" if m.direction == "in" else ("assistant" if m.sender_type in ("ai", "system") else "agent"),
                       "at": m.created_at.isoformat()} for m in rows]}
