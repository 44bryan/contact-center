"""WhatsApp message templates: drafts, preview, validation, submission to Meta, sync, and sending from the Inbox.

Mounted at /api/v1/whatsapp-templates and /api/v1/conversations/{id}/... Every rule is enforced here on the server.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_or_404, require
from app.core.config import get_settings
from app.core.security import utcnow
from app.db.models import Conversation, User, WhatsAppTemplate, WhatsAppTemplateVersion
from app.db.session import get_db
from app.services import whatsapp_templates as wt
from app.services.common import audit, hub

router = APIRouter()

VIEW = require("whatsapp_templates.view", "whatsapp_templates.manage", "whatsapp_templates.submit", "settings.manage")
MANAGE = require("whatsapp_templates.manage", "whatsapp_templates.submit")
SUBMIT = require("whatsapp_templates.submit")
REPLY = require("conversations.reply")


class VariableIn(BaseModel):
    index: int = Field(ge=1, le=100)
    name: str = Field(default="", max_length=60)
    example: str = Field(default="", max_length=200)


class ButtonIn(BaseModel):
    type: str = Field(max_length=20)
    text: str = Field(default="", max_length=60)
    url: str | None = Field(default=None, max_length=2000)
    phone_number: str | None = Field(default=None, max_length=20)


class TemplateIn(BaseModel):
    name: str = Field(max_length=600)
    language: str = Field(max_length=10)
    category: str = Field(max_length=20)
    header: str = Field(default="", max_length=600)
    body: str = Field(default="", max_length=3000)
    footer: str = Field(default="", max_length=600)
    buttons: list[ButtonIn] = Field(default_factory=list, max_length=20)
    variables: list[VariableIn] = Field(default_factory=list, max_length=30)
    note: str = Field(default="", max_length=300)

    def content(self) -> dict:
        return self.model_dump(exclude={"note"})


def _get(db: Session, template_id: str) -> WhatsAppTemplate:
    return get_or_404(db, WhatsAppTemplate, template_id)


def _checked(body: TemplateIn) -> dict:
    result = wt.validate(body.content())
    if not result["ok"]:
        raise HTTPException(422, detail={"code": "invalid", "message": "The template has problems. Fix them and save again.", "errors": result["errors"]})
    return result


# ---------------------------------------------------------------- Templates page
@router.get("/whatsapp-templates")
def list_templates(status: str | None = Query(None, max_length=20), category: str | None = Query(None, max_length=20),
                   language: str | None = Query(None, max_length=10), q: str | None = Query(None, max_length=100),
                   _: User = Depends(VIEW), db: Session = Depends(get_db)):
    rows = db.scalars(select(WhatsAppTemplate).order_by(WhatsAppTemplate.name, WhatsAppTemplate.language)).all()
    if status:
        rows = [t for t in rows if t.origin_status == status.upper()]
    if category:
        rows = [t for t in rows if t.category == category.upper()]
    if language:
        rows = [t for t in rows if t.language == language]
    if q and q.strip():  # the text lives in a JSON column, so the search is done here; the list is small
        needle = q.strip().lower()
        rows = [t for t in rows if needle in t.name or needle in t.body_text.lower()]
    return {"items": [wt.out(t) for t in rows], "connection": wt.connection(), "availability": wt.availability(db)}


@router.get("/whatsapp-templates/status")
def connection_status(_: User = Depends(VIEW), db: Session = Depends(get_db)):
    return {**wt.connection(), "availability": wt.availability(db), "limits": {
        "body": wt.BODY_MAX, "header": wt.HEADER_MAX, "footer": wt.FOOTER_MAX, "button_text": wt.BUTTON_TEXT_MAX, "buttons": wt.MAX_BUTTONS,
        "languages": list(wt.LANGUAGES), "categories": list(wt.CATEGORIES)}}


@router.post("/whatsapp-templates/validate")
def validate_only(body: TemplateIn, _: User = Depends(MANAGE)):
    return wt.validate(body.content())


@router.post("/whatsapp-templates", status_code=201)
def create_template(body: TemplateIn, user: User = Depends(MANAGE), db: Session = Depends(get_db)):
    _checked(body)
    c = wt.clean_content(body.content())
    if wt.duplicate_exists(db, c["name"], c["language"]):
        raise HTTPException(409, detail={"code": "duplicate", "message": "A template with this name and language already exists."})
    t = wt.create_draft(db, user, c, note=body.note or "Created")
    audit(db, user, "whatsapp_template.create", "whatsapp_template", t.id, {"name": t.name, "language": t.language})
    db.commit()
    return wt.out(t)


@router.post("/whatsapp-templates/seed")
def seed(user: User = Depends(MANAGE), db: Session = Depends(get_db)):
    """Create the hospital's starter drafts (never approved). Idempotent. Not run automatically."""
    result = wt.seed_templates(db, user)
    db.commit()
    return result


@router.post("/whatsapp-templates/sync")
def sync_from_meta(user: User = Depends(SUBMIT), db: Session = Depends(get_db)):
    result = wt.sync(db, user)
    db.commit()
    hub.publish({"type": "whatsapp_templates.synced"})
    return result


@router.get("/whatsapp-templates/{template_id}")
def get_template(template_id: str, _: User = Depends(VIEW), db: Session = Depends(get_db)):
    t = _get(db, template_id)
    siblings = [wt.preview(s) for s in db.scalars(select(WhatsAppTemplate).where(WhatsAppTemplate.name == t.name, WhatsAppTemplate.id != t.id))]
    return {**wt.out(t), "history": wt.history(db, t), "validation": wt.validate(wt.content_of(t)), "preview": wt.preview(t), "siblings": siblings,
            "in_use": wt.in_use(db, t)}


@router.put("/whatsapp-templates/{template_id}")
def edit_template(template_id: str, body: TemplateIn, user: User = Depends(MANAGE), db: Session = Depends(get_db)):
    from app.services import approvals
    t = approvals.locked(db, WhatsAppTemplate, template_id)
    if t.origin_status not in wt.EDITABLE:
        raise HTTPException(409, detail={"code": "not_editable", "message": "Only a local draft or a rejected template can be edited. Create a new version instead."})
    _checked(body)
    c = wt.clean_content(body.content())
    if wt.duplicate_exists(db, c["name"], c["language"], t.id):
        raise HTTPException(409, detail={"code": "duplicate", "message": "A template with this name and language already exists."})
    wt.edit_draft(db, user, t, c, body.note)
    audit(db, user, "whatsapp_template.edit", "whatsapp_template", t.id, {"name": t.name, "version": t.version})
    db.commit()
    return wt.out(t)


@router.post("/whatsapp-templates/{template_id}/preview")
def preview_template(template_id: str, values: dict[str, str] | None = None, _: User = Depends(VIEW), db: Session = Depends(get_db)):
    t = _get(db, template_id)
    vals = {int(k): v for k, v in (values or {}).items() if str(k).isdigit()}
    return {"preview": wt.preview(t, vals or None),
            "siblings": [{"language": s.language, **wt.preview(s)} for s in db.scalars(select(WhatsAppTemplate).where(WhatsAppTemplate.name == t.name, WhatsAppTemplate.id != t.id))]}


@router.post("/whatsapp-templates/{template_id}/validate")
def validate_saved(template_id: str, _: User = Depends(VIEW), db: Session = Depends(get_db)):
    return wt.validate(wt.content_of(_get(db, template_id)))


@router.post("/whatsapp-templates/{template_id}/wording-approval")
def approve_wording(template_id: str, user: User = Depends(SUBMIT), db: Session = Depends(get_db)):
    """The hospital's approval of the wording. It is lost whenever the text is edited."""
    from app.services import approvals
    t = approvals.locked(db, WhatsAppTemplate, template_id)
    if t.origin_status != "LOCAL_DRAFT":
        raise HTTPException(409, detail={"code": "not_a_draft", "message": "Only a local draft needs wording approval."})
    check = wt.validate(wt.content_of(t))
    if not check["ok"]:
        raise HTTPException(422, detail={"code": "invalid", "message": "Fix the template first.", "errors": check["errors"]})
    if t.wording_approved:
        raise HTTPException(409, "This wording already has an approval")
    if not wt.independent_wording(db, t, user.id):
        raise HTTPException(403, "An independent person must approve this wording.")
    t.wording_approved, t.wording_approved_by, t.wording_approved_at = True, user.id, utcnow()
    approvals.record(db, "wording", t, "approve", user)
    audit(db, user, "whatsapp_template.wording_approved", "whatsapp_template", t.id, {"name": t.name, "version": t.version})
    db.commit()
    return wt.out(t)


@router.post("/whatsapp-templates/{template_id}/submit")
def submit_template(template_id: str, user: User = Depends(SUBMIT), db: Session = Depends(get_db)):
    from app.services import approvals
    t = approvals.locked(db, WhatsAppTemplate, template_id)
    result = wt.submit(db, user, t)
    db.commit()
    return result


@router.post("/whatsapp-templates/{template_id}/new-version", status_code=201)
def new_version(template_id: str, user: User = Depends(MANAGE), db: Session = Depends(get_db)):
    t = wt.new_version_of(db, user, _get(db, template_id))
    audit(db, user, "whatsapp_template.new_version", "whatsapp_template", t.id, {"name": t.name, "from": template_id})
    db.commit()
    return wt.out(t)


@router.delete("/whatsapp-templates/{template_id}")
def delete_draft(template_id: str, user: User = Depends(MANAGE), db: Session = Depends(get_db)):
    from app.services import approvals
    t = approvals.locked(db, WhatsAppTemplate, template_id)
    if t.origin_status != "LOCAL_DRAFT":
        raise HTTPException(409, detail={"code": "not_a_draft", "message": "Only a local draft can be deleted."})
    if db.scalar(select(approvals.ApprovalEvent.id).where(
            approvals.ApprovalEvent.entity_type == "wording", approvals.ApprovalEvent.entity_id == t.id).limit(1)):
        raise HTTPException(409, "Keep this template for its approval history")
    if wt.in_use(db, t):
        raise HTTPException(409, detail={"code": "in_use", "message": "A broadcast uses this template."})
    for v in db.scalars(select(WhatsAppTemplateVersion).where(WhatsAppTemplateVersion.template_id == t.id)):
        db.delete(v)
    db.flush()  # the versions must go first: PostgreSQL enforces the foreign key, SQLite does not
    audit(db, user, "whatsapp_template.delete", "whatsapp_template", t.id, {"name": t.name, "language": t.language})
    db.delete(t)
    db.commit()
    return {"ok": True}


# ---------------------------------------------------------------- Inbox
def _conv(db: Session, conv_id: str) -> Conversation:
    return get_or_404(db, Conversation, conv_id)


@router.get("/conversations/{conv_id}/whatsapp-window")
def window(conv_id: str, _: User = Depends(require("conversations.view")), db: Session = Depends(get_db)):
    c = _conv(db, conv_id)
    return {**wt.window_info(c), "contact_language": wt.contact_lang(c), "consent_status": c.contact.consent_status}


@router.get("/conversations/{conv_id}/template-options")
def template_options(conv_id: str, q: str | None = Query(None, max_length=100), category: str | None = Query(None, max_length=20),
                     language: str | None = Query(None, max_length=10), user: User = Depends(REPLY), db: Session = Depends(get_db)):
    """Approved templates only, the patient's language first."""
    c = _conv(db, conv_id)
    lang = wt.contact_lang(c)
    rows = [t for t in db.scalars(select(WhatsAppTemplate).where(WhatsAppTemplate.origin_status == "APPROVED")) if wt.usable(t)]
    if category:
        rows = [t for t in rows if t.category == category.upper()]
    if language:
        rows = [t for t in rows if t.language == language]
    if q and q.strip():
        needle = q.strip().lower()
        rows = [t for t in rows if needle in t.name or needle in t.body_text.lower()]
    rows.sort(key=lambda t: (t.language.split("_")[0].lower() != lang, t.name, t.language))
    return {"contact_language": lang, "items": [{**wt.out(t), "language_match": t.language.split("_")[0].lower() == lang,
                                                  "suggested": wt.autofill(db, c, t)} for t in rows]}


class SendIn(BaseModel):
    template_id: str = Field(max_length=40)
    values: dict[str, str] = Field(default_factory=dict)
    idempotency_key: str = Field(default="", max_length=80)


@router.post("/conversations/{conv_id}/template-check")
def template_check(conv_id: str, body: SendIn, user: User = Depends(REPLY), db: Session = Depends(get_db)):
    c = _conv(db, conv_id)
    t = db.get(WhatsAppTemplate, body.template_id)
    problems = wt.send_problems(db, c, user, t, body.values)
    vals = {int(k): wt.clean_param(v) for k, v in body.values.items() if str(k).isdigit()}
    w = wt.window_info(c)
    return {"ok": not problems, "problems": problems, "preview": wt.preview(t, vals) if t else None, "window": w,
            "simulated": w["simulated"] or not get_settings().whatsapp_live_enabled}


@router.post("/conversations/{conv_id}/template-send")
def template_send(conv_id: str, body: SendIn, user: User = Depends(REPLY), db: Session = Depends(get_db)):
    c = _conv(db, conv_id)
    t = db.get(WhatsAppTemplate, body.template_id)
    m, created = wt.send_template(db, c, user, t, body.values, body.idempotency_key)
    db.commit()
    if created:
        hub.publish({"type": "conversation.updated", "id": c.id})
    return {"id": m.id, "delivery_status": m.delivery_status, "simulated": m.delivery_status == "simulated", "duplicate": not created,
            "body": m.body, "meta": m.meta, "created_at": m.created_at.isoformat()}


@router.post("/conversations/{conv_id}/messages/{message_id}/template-retry")
def template_retry(conv_id: str, message_id: str, user: User = Depends(REPLY), db: Session = Depends(get_db)):
    c = _conv(db, conv_id)
    m = wt.retry_message(db, c, user, message_id)
    db.commit()
    hub.publish({"type": "conversation.updated", "id": c.id})
    return {"id": m.id, "delivery_status": m.delivery_status, "simulated": m.delivery_status == "simulated", "meta": m.meta}
