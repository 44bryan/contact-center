"""Automation, reports, backups, simulated voice calls, patient feedback and the public website-chat API."""
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.ai.messages import msg
from app.api.deps import Page, client_ip, current_user, get_or_404, require
from app.channels.voice import dtmf_to_text, to_speech
from app.core.automation import SlidingWindowLimiter
from app.core.config import get_settings
from app.core.reports import PERIODS, REPORT_COLUMNS, BackupError, aggregate, to_csv, to_pdf, to_xlsx
from app.core.security import utcnow
from app.db.models import AuditLog, AutomationRun, BackupRecord, CallRecord, Contact, Conversation, ConversationTag, Message, Notification, SavedReply, SurveyResponse, User, WorkflowDefinition, WorkflowRun, uid
from app.db.session import SessionLocal, get_db
from app.services import automation as auto
from app.services import conversation as svc
from app.services.common import audit, get_setting, set_setting

router = APIRouter()


# ---------------------------------------------------------------- notifications
@router.get("/notifications")
def list_notifications(unread_only: bool = False, page: Page = Depends(),
                       user: User = Depends(current_user), db: Session = Depends(get_db)):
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
def mark_notification_read(notification_id: str, user: User = Depends(current_user),
                           db: Session = Depends(get_db)):
    n = db.get(Notification, notification_id)
    if not n or n.user_id != user.id:
        raise HTTPException(404, "Notification not found")
    n.is_read = True
    db.commit()
    return {"ok": True}


@router.post("/notifications/read-all")
def mark_all_read(user: User = Depends(current_user), db: Session = Depends(get_db)):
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


@router.post("/backups/new-key")
def backup_new_key(user: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
    """A fresh backup key to copy into the server settings as BACKUP_KEY. It is shown once and not stored here: whoever has it can read the backups."""
    from app.core.reports import new_backup_key
    audit(db, user, "backup.new_key", "backup", "", {})
    db.commit()
    return {"key": new_backup_key(), "already_set": bool(get_settings().backup_key)}


@router.get("/backups/{backup_id}/download")
def backup_download(backup_id: str, user: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
    """The encrypted backup file, to keep somewhere safe. Without the key it cannot be read."""
    import os
    rec = get_or_404(db, BackupRecord, backup_id)
    path = os.path.join(get_settings().backup_dir, os.path.basename(rec.filename))
    try:
        with open(path, "rb") as fh:
            data = fh.read()
    except OSError:
        raise HTTPException(404, "The file is no longer on the server. On the free Render plan backup files are lost when the service restarts") from None
    audit(db, user, "backup.download", "backup", rec.id, {"filename": rec.filename})
    db.commit()
    return Response(content=data, media_type="application/octet-stream", headers={"Content-Disposition": f'attachment; filename="{os.path.basename(rec.filename)}"'})


@router.post("/backups/{backup_id}/verify")
def backup_verify(backup_id: str, user: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
    rec = get_or_404(db, BackupRecord, backup_id)
    result = auto.verify_backup(db, rec)
    audit(db, user, "backup.verify", "backup", rec.id, {"ok": result["ok"]})
    db.commit()
    return {**result, "record": backup_out(rec)}


@router.post("/backups/{backup_id}/rehearse-restore")
def backup_rehearse(backup_id: str, user: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
    """Restores the backup into a temporary scratch database and compares counts. The live database is not changed."""
    rec = get_or_404(db, BackupRecord, backup_id)
    result = auto.rehearse_restore(db, rec)
    audit(db, user, "backup.rehearse_restore", "backup", rec.id, {"ok": result["ok"]})
    db.commit()
    return {**result, "record": backup_out(rec)}


class RestoreIn(BaseModel):
    confirm: str = Field(default="", max_length=20)


@router.post("/backups/{backup_id}/restore")
def backup_restore(backup_id: str, body: RestoreIn, user: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
    """Replaces ALL current data with this backup. The file is rehearsed first and a safety backup of the current data is written."""
    rec = get_or_404(db, BackupRecord, backup_id)
    if body.confirm != "RESTORE":
        raise HTTPException(422, "Type RESTORE to confirm. This replaces all current data with the backup.")
    uid, name = user.id, rec.filename
    try:
        result = auto.restore_backup(db, rec, uid)
    except (BackupError, OSError, ValueError) as exc:
        raise HTTPException(409, str(exc)[:300]) from None
    with SessionLocal() as fresh:  # the data was replaced: record the action in the restored data
        fresh.add(AuditLog(user_id=None, actor=user.email, action="backup.restore", entity="backup", entity_id=backup_id,
                           detail={"filename": name, "rows": result["rows"], "safety_backup": result["safety_backup"]}))
        fresh.commit()
    return result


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
            "live_voice": bool(get_settings().voice_provider and get_settings().voice_secret), "provider": get_settings().voice_provider or None,
            "note": ("Live calls are connected through " + get_settings().voice_provider + ". Calls marked simulated are tests.") if get_settings().voice_provider and get_settings().voice_secret else "No telephone provider is connected. All calls here are simulated."}


# ---------------------------------------------------------------- saved replies
def saved_reply_out(r: SavedReply) -> dict:
    return {"id": r.id, "title": r.title, "body_en": r.body_en, "body_fr": r.body_fr,
            "category": r.category, "scope": r.scope, "owner_id": r.owner_id,
            "department_id": r.department_id, "usage_count": r.usage_count,
            "created_at": r.created_at.isoformat(), "updated_at": r.updated_at.isoformat()}


class SavedReplyIn(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    body_en: str = Field(default="", max_length=4000)
    body_fr: str = Field(default="", max_length=4000)
    category: str = Field(default="General", max_length=60)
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
    return {"reply": res.get("reply"), "handled_by": res.get("handled_by"), "escalated": bool(res.get("escalated")), "silent": bool(res.get("silent"))}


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
