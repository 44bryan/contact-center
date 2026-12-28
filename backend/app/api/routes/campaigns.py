"""Campaign, newsletter, broadcast and outreach management."""
from __future__ import annotations

import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import Page, current_user, get_or_404, require
from app.core.security import utcnow
from app.db.models import (
    Campaign, Delivery, Contact, Newsletter,
    OutreachEvent, OutreachParticipant, User,
    WhatsAppBroadcast, WhatsAppTemplate,
)
from app.db.session import get_db
from app.services import approvals
from app.services.common import audit, new_ref
from app.services.outbound import (MODELS, RUNNING, audience, channel_of, counts, filter_problem, live_allowed)

router = APIRouter(tags=["campaigns"])
log = logging.getLogger(__name__)


# ===================================================================== helpers
def _require_status(obj, allowed: set[str], label: str = "object"):
    if obj.status not in allowed:
        raise HTTPException(409, f"This {label} is '{obj.status}' and cannot be modified in this way")


def _checked_filter(cls, v: dict | None) -> dict | None:
    problem = filter_problem(v) if v else None
    if problem:
        raise ValueError(problem)
    return v


# ===================================================================== Campaign serialisers

def campaign_out(c: Campaign) -> dict:
    return {
        "id": c.id, "ref": c.ref, "name": c.name, "description": c.description,
        "campaign_type": c.campaign_type, "channel": c.channel, "status": c.status,
        "audience_filter": c.audience_filter, "content": c.content,
        "schedule_at": c.schedule_at.isoformat() if c.schedule_at else None,
        "started_at": c.started_at.isoformat() if c.started_at else None,
        "completed_at": c.completed_at.isoformat() if c.completed_at else None,
        "created_by": c.created_by, "approved_by": c.approved_by,
        "created_at": c.created_at.isoformat(), "updated_at": c.updated_at.isoformat(),
    }


def recipient_out(r: CampaignRecipient) -> dict:
    return {
        "id": r.id, "contact_id": r.contact_id,
        "contact_name": r.contact.display_name if r.contact else "",
        "contact_phone": r.contact.phone if r.contact else "",
        "status": r.status, "error": r.error,
        "sent_at": r.sent_at.isoformat() if r.sent_at else None,
        "delivered_at": r.delivered_at.isoformat() if r.delivered_at else None,
        "created_at": r.created_at.isoformat(),
    }


def newsletter_out(n: Newsletter) -> dict:
    return {
        "id": n.id, "ref": n.ref, "name": n.name, "subject": n.subject,
        "subject_fr": n.subject_fr, "preheader": n.preheader,
        "html_content": n.html_content, "text_content": n.text_content,
        "template_key": n.template_key, "status": n.status, "has_design": bool(n.blocks),
        "audience_filter": n.audience_filter,
        "schedule_at": n.schedule_at.isoformat() if n.schedule_at else None,
        "sent_at": n.sent_at.isoformat() if n.sent_at else None,
        "sent_count": n.sent_count, "open_count": n.open_count, "click_count": n.click_count,
        "created_by": n.created_by, "approved_by": n.approved_by,
        "created_at": n.created_at.isoformat(), "updated_at": n.updated_at.isoformat(),
    }


def template_out(t: WhatsAppTemplate) -> dict:
    return {
        "id": t.id, "name": t.name, "language": t.language, "category": t.category,
        "status": t.status, "body_text": t.body_text, "header": t.header, "footer": t.footer,
        "variables": t.variables, "meta_template_id": t.meta_template_id,
        "synced_at": t.synced_at.isoformat() if t.synced_at else None,
        "created_at": t.created_at.isoformat(),
    }


def broadcast_out(b: WhatsAppBroadcast) -> dict:
    return {
        "id": b.id, "ref": b.ref, "name": b.name,
        "template_id": b.template_id,
        "template_name": b.template.name if b.template else None,
        "variables": b.variables, "audience_filter": b.audience_filter,
        "status": b.status,
        "schedule_at": b.schedule_at.isoformat() if b.schedule_at else None,
        "sent_at": b.sent_at.isoformat() if b.sent_at else None,
        "recipient_count": b.recipient_count, "delivered_count": b.delivered_count,
        "read_count": b.read_count, "failed_count": b.failed_count,
        "created_by": b.created_by, "approved_by": b.approved_by,
        "created_at": b.created_at.isoformat(), "updated_at": b.updated_at.isoformat(),
    }


def event_out(e: OutreachEvent) -> dict:
    return {
        "id": e.id, "ref": e.ref, "name": e.name, "description": e.description,
        "event_type": e.event_type, "location": e.location, "region": e.region,
        "status": e.status,
        "start_date": e.start_date.isoformat() if e.start_date else None,
        "end_date": e.end_date.isoformat() if e.end_date else None,
        "organizer": e.organizer, "max_participants": e.max_participants,
        "created_by": e.created_by,
        "created_at": e.created_at.isoformat(), "updated_at": e.updated_at.isoformat(),
    }


def participant_out(p: OutreachParticipant) -> dict:
    return {
        "id": p.id, "event_id": p.event_id, "contact_id": p.contact_id,
        "contact_name": p.contact.display_name if p.contact else "",
        "contact_phone": p.contact.phone if p.contact else "",
        "status": p.status, "registered_via": p.registered_via,
        "referred": p.referred, "notes": p.notes,
        "registered_at": p.registered_at.isoformat(),
    }


# ===================================================================== CAMPAIGNS

class CampaignIn(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    description: str = Field(default="", max_length=4000)
    campaign_type: str = Field(default="one_time", pattern="^(one_time|recurring|drip)$")
    channel: str = Field(default="whatsapp", pattern="^(whatsapp|sms|email)$")
    audience_filter: dict = Field(default_factory=dict)
    _filter = field_validator("audience_filter")(classmethod(_checked_filter))
    content: dict = Field(default_factory=dict)


class CampaignUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=4000)
    campaign_type: str | None = Field(default=None, pattern="^(one_time|recurring|drip)$")
    channel: str | None = Field(default=None, pattern="^(whatsapp|sms|email)$")
    audience_filter: dict | None = None
    _filter = field_validator("audience_filter")(classmethod(_checked_filter))
    content: dict | None = None


class ScheduleIn(BaseModel):
    schedule_at: datetime

    @field_validator("schedule_at")
    @classmethod
    def as_utc(cls, v: datetime) -> datetime:
        """Times are stored as UTC without a zone. A time that carries a zone could not be compared before."""
        return v.astimezone(timezone.utc).replace(tzinfo=None) if v.tzinfo else v


@router.get("/campaigns")
def list_campaigns(status: str | None = None, page: Page = Depends(),
                   _: User = Depends(require("campaigns.view", "campaigns.manage", "settings.manage")),
                   db: Session = Depends(get_db)):
    stmt = select(Campaign)
    if status:
        stmt = stmt.where(Campaign.status == status)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.order_by(Campaign.created_at.desc()).limit(page.limit).offset(page.offset)).all()
    return {"items": [campaign_out(c) for c in rows], "total": total}


@router.get("/campaigns/{campaign_id}")
def get_campaign(campaign_id: str,
                 _: User = Depends(require("campaigns.view", "campaigns.manage", "settings.manage")),
                 db: Session = Depends(get_db)):
    c = get_or_404(db, Campaign, campaign_id)
    stats = counts(db, "campaign", c.id)
    return {**campaign_out(c), "recipient_stats": stats, "total_recipients": sum(stats.values())}


@router.post("/campaigns", status_code=201)
def create_campaign(body: CampaignIn, user: User = Depends(require("settings.manage")),
                    db: Session = Depends(get_db)):
    c = Campaign(ref=new_ref("CMP"), created_by=user.id, **body.model_dump())
    db.add(c)
    db.flush()
    audit(db, user, "campaign.create", "campaign", c.id, {"ref": c.ref, "name": c.name})
    db.commit()
    db.refresh(c)
    return campaign_out(c)


@router.put("/campaigns/{campaign_id}")
def update_campaign(campaign_id: str, body: CampaignUpdate,
                    user: User = Depends(require("settings.manage")),
                    db: Session = Depends(get_db)):
    c = approvals.locked(db, Campaign, campaign_id)
    approvals.before_edit(db, "campaign", c, user, body.model_dump(exclude_none=True))
    for field, val in body.model_dump(exclude_none=True).items():
        setattr(c, field, val)
    audit(db, user, "campaign.update", "campaign", c.id, body.model_dump(exclude_none=True))
    db.commit()
    db.refresh(c)
    return campaign_out(c)


@router.post("/campaigns/{campaign_id}/cancel")
def cancel_campaign(campaign_id: str, user: User = Depends(require("settings.manage")),
                    db: Session = Depends(get_db)):
    c = approvals.locked(db, Campaign, campaign_id)
    _require_status(c, {"draft", "pending_approval", "reviewed", "approved", "scheduled", "running"}, "campaign")
    c.status = "cancelled"
    audit(db, user, "campaign.cancel", "campaign", c.id, {"ref": c.ref})
    db.commit()
    return campaign_out(c)


@router.get("/campaigns/{campaign_id}/recipients")
def list_campaign_recipients(campaign_id: str, page: Page = Depends(),
                             _: User = Depends(require("contacts.view", "settings.manage")),
                             db: Session = Depends(get_db)):
    get_or_404(db, Campaign, campaign_id)
    stmt = select(Delivery).where(Delivery.kind == "campaign", Delivery.target_id == campaign_id)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.order_by(Delivery.created_at.desc()).limit(page.limit).offset(page.offset)).all()
    return {"items": [{"id": r.id, "contact_id": r.contact_id, "contact_name": r.contact.display_name,
                       "status": r.status, "attempts": r.attempts, "error": r.error} for r in rows], "total": total}


# ===================================================================== NEWSLETTERS

class NewsletterIn(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    subject: str = Field(default="", max_length=300)
    subject_fr: str = Field(default="", max_length=300)
    preheader: str = Field(default="", max_length=200)
    html_content: str = Field(default="", max_length=200_000)
    text_content: str = Field(default="", max_length=100_000)
    template_key: str = Field(default="", max_length=60)
    audience_filter: dict = Field(default_factory=dict)
    _filter = field_validator("audience_filter")(classmethod(_checked_filter))


class NewsletterUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=200)
    subject: str | None = Field(default=None, max_length=300)
    subject_fr: str | None = Field(default=None, max_length=300)
    preheader: str | None = Field(default=None, max_length=200)
    html_content: str | None = Field(default=None, max_length=200_000)
    text_content: str | None = Field(default=None, max_length=100_000)
    template_key: str | None = Field(default=None, max_length=60)
    audience_filter: dict | None = None
    _filter = field_validator("audience_filter")(classmethod(_checked_filter))


@router.get("/newsletters")
def list_newsletters(page: Page = Depends(),
                     _: User = Depends(require("campaigns.view", "campaigns.manage", "settings.manage")),
                     db: Session = Depends(get_db)):
    stmt = select(Newsletter)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.order_by(Newsletter.created_at.desc())
                      .limit(page.limit).offset(page.offset)).all()
    return {"items": [newsletter_out(n) for n in rows], "total": total}


@router.get("/newsletters/{newsletter_id}")
def get_newsletter(newsletter_id: str,
                   _: User = Depends(require("campaigns.view", "campaigns.manage", "settings.manage")),
                   db: Session = Depends(get_db)):
    return newsletter_out(get_or_404(db, Newsletter, newsletter_id))


@router.post("/newsletters", status_code=201)
def create_newsletter(body: NewsletterIn, user: User = Depends(require("settings.manage")),
                      db: Session = Depends(get_db)):
    n = Newsletter(ref=new_ref("NWS"), created_by=user.id, **body.model_dump())
    db.add(n)
    db.flush()
    audit(db, user, "newsletter.create", "newsletter", n.id, {"ref": n.ref, "name": n.name})
    db.commit()
    db.refresh(n)
    return newsletter_out(n)


@router.put("/newsletters/{newsletter_id}")
def update_newsletter(newsletter_id: str, body: NewsletterUpdate,
                      user: User = Depends(require("settings.manage")),
                      db: Session = Depends(get_db)):
    n = approvals.locked(db, Newsletter, newsletter_id)
    approvals.before_edit(db, "newsletter", n, user, body.model_dump(exclude_none=True))
    for field, val in body.model_dump(exclude_none=True).items():
        setattr(n, field, val)
    audit(db, user, "newsletter.update", "newsletter", n.id, body.model_dump(exclude_none=True))
    db.commit()
    db.refresh(n)
    return newsletter_out(n)


@router.delete("/newsletters/{newsletter_id}", status_code=204)
def delete_newsletter(newsletter_id: str, user: User = Depends(require("settings.manage")),
                      db: Session = Depends(get_db)):
    n = get_or_404(db, Newsletter, newsletter_id)
    _require_status(n, {"draft"}, "newsletter")
    audit(db, user, "newsletter.delete", "newsletter", n.id, {"ref": n.ref})
    db.delete(n)
    db.commit()
    return None


# ===================================================================== WHATSAPP TEMPLATES & BROADCASTS

@router.get("/whatsapp/templates")
def list_whatsapp_templates(_: User = Depends(require("campaigns.view", "campaigns.manage", "settings.manage")),
                            db: Session = Depends(get_db)):
    rows = db.scalars(select(WhatsAppTemplate).order_by(WhatsAppTemplate.name)).all()
    return {"items": [template_out(t) for t in rows]}


@router.post("/whatsapp/templates/sync")
def sync_whatsapp_templates(user: User = Depends(require("settings.manage")),
                            db: Session = Depends(get_db)):
    """Trigger a template sync from Meta Business API. Not built yet: it needs the WhatsApp Business account."""
    log.info("WhatsApp template sync requested by %s â€” Meta credentials required", user.email)
    audit(db, user, "whatsapp.template_sync", "whatsapp_template", "", {"note": "sync requires Meta credentials"})
    db.commit()
    return {"ok": False, "message": "Copying templates from Meta is not available yet. It needs a WhatsApp Business account "
            "and the settings WHATSAPP_ACCESS_TOKEN and WHATSAPP_PHONE_NUMBER_ID."}


@router.get("/whatsapp/broadcasts")
def list_broadcasts(page: Page = Depends(),
                    _: User = Depends(require("campaigns.view", "campaigns.manage", "settings.manage")),
                    db: Session = Depends(get_db)):
    stmt = select(WhatsAppBroadcast)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.order_by(WhatsAppBroadcast.created_at.desc())
                      .limit(page.limit).offset(page.offset)).all()
    return {"items": [broadcast_out(b) for b in rows], "total": total}


@router.get("/whatsapp/broadcasts/{broadcast_id}")
def get_broadcast(broadcast_id: str,
                  _: User = Depends(require("campaigns.view", "campaigns.manage", "settings.manage")),
                  db: Session = Depends(get_db)):
    return broadcast_out(get_or_404(db, WhatsAppBroadcast, broadcast_id))


class BroadcastIn(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    template_id: str | None = None
    variables: dict = Field(default_factory=dict)
    audience_filter: dict = Field(default_factory=dict)
    _filter = field_validator("audience_filter")(classmethod(_checked_filter))


class BroadcastUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=200)
    template_id: str | None = None
    variables: dict | None = None
    audience_filter: dict | None = None
    _filter = field_validator("audience_filter")(classmethod(_checked_filter))


@router.post("/whatsapp/broadcasts", status_code=201)
def create_broadcast(body: BroadcastIn, user: User = Depends(require("settings.manage")),
                     db: Session = Depends(get_db)):
    if body.template_id:
        get_or_404(db, WhatsAppTemplate, body.template_id)
    b = WhatsAppBroadcast(ref=new_ref("WBC"), created_by=user.id, **body.model_dump())
    db.add(b)
    db.flush()
    audit(db, user, "broadcast.create", "whatsapp_broadcast", b.id, {"ref": b.ref, "name": b.name})
    db.commit()
    db.refresh(b)
    return broadcast_out(b)


@router.put("/whatsapp/broadcasts/{broadcast_id}")
def update_broadcast(broadcast_id: str, body: BroadcastUpdate,
                     user: User = Depends(require("settings.manage")),
                     db: Session = Depends(get_db)):
    b = approvals.locked(db, WhatsAppBroadcast, broadcast_id)
    updates = body.model_dump(exclude_none=True)
    if "template_id" in updates and updates["template_id"]:
        get_or_404(db, WhatsAppTemplate, updates["template_id"])
    approvals.before_edit(db, "broadcast", b, user, updates)
    for field, val in updates.items():
        setattr(b, field, val)
    audit(db, user, "broadcast.update", "whatsapp_broadcast", b.id, updates)
    db.commit()
    db.refresh(b)
    return broadcast_out(b)


@router.post("/whatsapp/broadcasts/{broadcast_id}/cancel")
def cancel_broadcast(broadcast_id: str, user: User = Depends(require("settings.manage")),
                     db: Session = Depends(get_db)):
    b = approvals.locked(db, WhatsAppBroadcast, broadcast_id)
    _require_status(b, {"draft", "pending_approval", "reviewed", "approved", "scheduled", "sending"}, "broadcast")
    b.status = "cancelled"
    audit(db, user, "broadcast.cancel", "whatsapp_broadcast", b.id, {"ref": b.ref})
    db.commit()
    return broadcast_out(b)


# ===================================================================== DELIVERY (all three kinds)

PATHS = {"campaign": "/campaigns", "newsletter": "/newsletters", "broadcast": "/whatsapp/broadcasts"}


def _delivery_routes(kind: str, base: str) -> None:
    model = MODELS[kind]

    def delivery(item_id: str, _: User = Depends(require("campaigns.view", "campaigns.manage", "settings.manage")),
                 db: Session = Depends(get_db)):
        """Who would be written to and why others would not, and what happened. Numbers only."""
        item = get_or_404(db, model, item_id)
        eligible, excluded = audience(db, channel_of(kind, item), item.audience_filter or {})
        return {"status": item.status, "eligible": len(eligible), "excluded": dict(excluded),
                "results": counts(db, kind, item.id), "live": live_allowed()}

    def retry(item_id: str, user: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
        item = approvals.locked(db, model, item_id)
        rows = db.scalars(select(Delivery).where(Delivery.kind == kind, Delivery.target_id == item.id,
                                                 Delivery.status == "failed")).all()
        if not rows:
            raise HTTPException(409, "There are no failed deliveries to try again")
        if item.status not in (RUNNING[kind], "completed", "sent", "partially_sent", "failed"):
            raise HTTPException(409, "Only something that has already started going out can be retried")
        for row in rows:
            row.status, row.attempts, row.next_attempt_at = "pending", 0, None
        item.status = RUNNING[kind]
        audit(db, user, f"{kind}.retry", kind, item.id, {"count": len(rows)})
        db.commit()
        return {"queued": len(rows)}

    router.add_api_route(f"{base}/{{item_id}}/delivery", delivery, methods=["GET"], name=f"{kind}_delivery")
    router.add_api_route(f"{base}/{{item_id}}/retry", retry, methods=["POST"], name=f"{kind}_retry")


for _kind, _base in PATHS.items():
    _delivery_routes(_kind, _base)


# ===================================================================== APPROVAL (all three kinds): maker-checker, enforced here and in the worker
class CommentIn(BaseModel):
    comment: str = Field(default="", max_length=2000)


def _approval_routes(kind: str, base: str) -> None:
    model = MODELS[kind]
    OUT = {"campaign": campaign_out, "newsletter": newsletter_out, "broadcast": broadcast_out}
    manage = require("campaigns.manage", "settings.manage")
    see = require("campaigns.view", "campaigns.manage", "settings.manage")

    def status_view(item_id: str, user: User = Depends(see), db: Session = Depends(get_db)):
        return approvals.view(db, user, kind, get_or_404(db, model, item_id))

    def submit(item_id: str, user: User = Depends(manage), db: Session = Depends(get_db)):
        item = approvals.locked(db, model, item_id)
        approvals.submit(db, kind, item, user)
        db.commit()
        return approvals.view(db, user, kind, item)

    def review(item_id: str, body: CommentIn, user: User = Depends(current_user), db: Session = Depends(get_db)):  # the role check is in the service
        item = approvals.locked(db, model, item_id)
        approvals.review(db, kind, item, user, body.comment)
        db.commit()
        return approvals.view(db, user, kind, item)

    def approve(item_id: str, body: CommentIn, user: User = Depends(current_user), db: Session = Depends(get_db)):  # the role check is in the service
        item = approvals.locked(db, model, item_id)
        approvals.approve(db, kind, item, user, body.comment)
        db.commit()
        return approvals.view(db, user, kind, item)

    def reject(item_id: str, body: CommentIn, user: User = Depends(current_user), db: Session = Depends(get_db)):  # the role check is in the service
        item = approvals.locked(db, model, item_id)
        approvals.reject(db, kind, item, user, body.comment)
        db.commit()
        return approvals.view(db, user, kind, item)

    def schedule(item_id: str, body: ScheduleIn, user: User = Depends(manage), db: Session = Depends(get_db)):
        item = approvals.locked(db, model, item_id)
        approvals.check_for_schedule(db, kind, item, user)
        if body.schedule_at < utcnow():
            raise HTTPException(422, "Schedule time must be in the future")
        item.schedule_at = body.schedule_at
        approvals.scheduled(db, kind, item, user)
        db.commit()
        return {**OUT[kind](item), "approval": approvals.view(db, user, kind, item)}

    for name, fn, method in (("approval", status_view, "GET"), ("submit", submit, "POST"), ("review", review, "POST"), ("approve", approve, "POST"),
                             ("reject", reject, "POST"), ("schedule", schedule, "POST")):
        router.add_api_route(f"{base}/{{item_id}}/{name}" if name != "approval" else f"{base}/{{item_id}}/approval", fn, methods=[method], name=f"{kind}_{name}")


for _kind, _base in PATHS.items():
    _approval_routes(_kind, _base)


@router.post("/newsletters/{newsletter_id}/send-now")
def send_now(newsletter_id: str, user: User = Depends(require("settings.manage")),
             db: Session = Depends(get_db)):
    """Submit, approve and schedule a newsletter immediately. Only works when SKIP_SEND_APPROVAL=true."""
    from app.core.config import get_settings
    if not get_settings().skip_send_approval:
        raise HTTPException(403, "Send-now requires SKIP_SEND_APPROVAL=true in the environment")
    n = approvals.locked(db, Newsletter, newsletter_id)
    if n.status not in ("draft", "pending_approval", "reviewed", "approved"):
        _require_status(n, {"draft"}, "newsletter")
    if n.status == "draft":
        approvals.submit(db, "newsletter", n, user)
    if n.status == "pending_approval":
        approvals.approve(db, "newsletter", n, user)
    n.schedule_at = utcnow()
    approvals.scheduled(db, "newsletter", n, user)
    db.commit()
    return {**newsletter_out(n), "message": "Scheduled for immediate delivery. The background worker will pick it up within a minute."}


@router.post("/newsletters/{newsletter_id}/cancel")
def cancel_newsletter(newsletter_id: str, user: User = Depends(require("settings.manage")),
                      db: Session = Depends(get_db)):
    n = approvals.locked(db, Newsletter, newsletter_id)
    _require_status(n, {"draft", "pending_approval", "reviewed", "approved", "scheduled", "sending"}, "newsletter")
    n.status = "cancelled"
    audit(db, user, "newsletter.cancel", "newsletter", n.id, {"ref": n.ref})
    db.commit()
    return newsletter_out(n)


# ===================================================================== OUTREACH EVENTS

class EventIn(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    description: str = Field(default="", max_length=4000)
    event_type: str = Field(default="screening", pattern="^(screening|vaccination|education|follow_up|other)$")
    location: str = Field(default="", max_length=200)
    region: str = Field(default="", max_length=100)
    start_date: datetime | None = None
    end_date: datetime | None = None
    organizer: str = Field(default="", max_length=160)
    max_participants: int = Field(default=0, ge=0, le=100_000)


class EventUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=4000)
    event_type: str | None = Field(default=None, pattern="^(screening|vaccination|education|follow_up|other)$")
    location: str | None = Field(default=None, max_length=200)
    region: str | None = Field(default=None, max_length=100)
    status: str | None = Field(default=None, pattern="^(planned|active|completed|cancelled)$")
    start_date: datetime | None = None
    end_date: datetime | None = None
    organizer: str | None = Field(default=None, max_length=160)
    max_participants: int | None = Field(default=None, ge=0, le=100_000)


class ParticipantIn(BaseModel):
    contact_id: str
    registered_via: str = Field(default="staff", pattern="^(staff|self|campaign)$")
    notes: str = Field(default="", max_length=300)


class ParticipantUpdate(BaseModel):
    status: str | None = Field(default=None, pattern="^(registered|confirmed|attended|no_show|cancelled)$")
    referred: bool | None = None
    notes: str | None = Field(default=None, max_length=300)


@router.get("/outreach/events")
def list_events(status: str | None = None, page: Page = Depends(),
                _: User = Depends(require("dashboard.view", "settings.manage")),
                db: Session = Depends(get_db)):
    stmt = select(OutreachEvent)
    if status:
        stmt = stmt.where(OutreachEvent.status == status)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.order_by(OutreachEvent.start_date.desc().nulls_last(), OutreachEvent.created_at.desc())
                      .limit(page.limit).offset(page.offset)).all()
    items = []
    for e in rows:
        d = event_out(e)
        d["participant_count"] = db.scalar(
            select(func.count()).where(OutreachParticipant.event_id == e.id)) or 0
        items.append(d)
    return {"items": items, "total": total}


@router.get("/outreach/events/{event_id}")
def get_event(event_id: str,
              _: User = Depends(require("dashboard.view", "settings.manage")),
              db: Session = Depends(get_db)):
    e = get_or_404(db, OutreachEvent, event_id)
    sub = select(OutreachParticipant.status, func.count()).where(
        OutreachParticipant.event_id == e.id).group_by(OutreachParticipant.status)
    stats = dict(db.execute(sub).all())
    total_participants = sum(stats.values())
    referred_count = db.scalar(select(func.count()).where(
        OutreachParticipant.event_id == e.id, OutreachParticipant.referred.is_(True))) or 0
    return {**event_out(e), "participant_stats": stats,
            "total_participants": total_participants, "referred_count": referred_count}


@router.post("/outreach/events", status_code=201)
def create_event(body: EventIn, user: User = Depends(require("settings.manage")),
                 db: Session = Depends(get_db)):
    if body.start_date and body.end_date and body.end_date < body.start_date:
        raise HTTPException(422, "End date must be after start date")
    e = OutreachEvent(ref=new_ref("OUT"), created_by=user.id, **body.model_dump())
    db.add(e)
    db.flush()
    audit(db, user, "outreach.create", "outreach_event", e.id, {"ref": e.ref, "name": e.name})
    db.commit()
    db.refresh(e)
    return event_out(e)


@router.put("/outreach/events/{event_id}")
def update_event(event_id: str, body: EventUpdate,
                 user: User = Depends(require("settings.manage")),
                 db: Session = Depends(get_db)):
    e = get_or_404(db, OutreachEvent, event_id)
    if e.status == "cancelled":
        raise HTTPException(409, "Cancelled events cannot be modified")
    updates = body.model_dump(exclude_none=True)
    for key in ("start_date", "end_date"):  # the columns hold a date without a time
        if key in updates:
            updates[key] = updates[key].date()
    sd = updates.get("start_date", e.start_date)
    ed = updates.get("end_date", e.end_date)
    if sd and ed and ed < sd:
        raise HTTPException(422, "End date must be after start date")
    for field, val in updates.items():
        setattr(e, field, val)
    audit(db, user, "outreach.update", "outreach_event", e.id, body.model_dump(exclude_none=True, mode="json"))
    db.commit()
    db.refresh(e)
    return event_out(e)


@router.post("/outreach/events/{event_id}/participants", status_code=201)
def register_participant(event_id: str, body: ParticipantIn,
                         user: User = Depends(require("settings.manage")),
                         db: Session = Depends(get_db)):
    e = get_or_404(db, OutreachEvent, event_id)
    if e.status == "cancelled":
        raise HTTPException(409, "Cannot register participants for a cancelled event")
    if e.status == "completed":
        raise HTTPException(409, "Cannot register participants for a completed event")
    get_or_404(db, Contact, body.contact_id)
    if e.max_participants > 0:
        current = db.scalar(select(func.count()).where(
            OutreachParticipant.event_id == e.id,
            OutreachParticipant.status.notin_(["cancelled"]))) or 0
        if current >= e.max_participants:
            raise HTTPException(409, "This event has reached its maximum number of participants")
    p = OutreachParticipant(event_id=e.id, **body.model_dump())
    db.add(p)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "This contact is already registered for this event") from None
    audit(db, user, "outreach.register", "outreach_participant", p.id,
          {"event_ref": e.ref, "contact_id": body.contact_id})
    db.commit()
    db.refresh(p)
    return participant_out(p)


@router.get("/outreach/events/{event_id}/participants")
def list_participants(event_id: str, page: Page = Depends(),
                      _: User = Depends(require("contacts.view", "settings.manage")),
                      db: Session = Depends(get_db)):
    get_or_404(db, OutreachEvent, event_id)
    stmt = select(OutreachParticipant).where(OutreachParticipant.event_id == event_id)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.order_by(OutreachParticipant.registered_at.desc())
                      .limit(page.limit).offset(page.offset)).all()
    return {"items": [participant_out(p) for p in rows], "total": total}


@router.put("/outreach/events/{event_id}/participants/{participant_id}")
def update_participant(event_id: str, participant_id: str, body: ParticipantUpdate,
                       user: User = Depends(require("settings.manage")),
                       db: Session = Depends(get_db)):
    get_or_404(db, OutreachEvent, event_id)
    p = get_or_404(db, OutreachParticipant, participant_id)
    if p.event_id != event_id:
        raise HTTPException(404, "Participant not found in this event")
    updates = body.model_dump(exclude_none=True)
    for field, val in updates.items():
        setattr(p, field, val)
    audit(db, user, "outreach.participant_update", "outreach_participant", p.id, updates)
    db.commit()
    db.refresh(p)
    return participant_out(p)


class ReconciliationIn(BaseModel):
    outcome: str = Field(pattern="^(accepted|not_accepted|cancelled)$")
    evidence_ref: str = Field(min_length=6, max_length=96, pattern=r"^[A-Za-z0-9_./-]+$")


@router.get("/delivery-reconciliation")
def reconciliation_queue(_: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
    """Reference-only queue. Processing rows are never assumed to have failed."""
    from app.db.models import EmailMessage, Message, AutomationRun, OutgoingSendClaim
    items = []
    for kind, model, column, states in (
        ("bulk", Delivery, Delivery.status, ("unknown", "sending")),
        ("email", EmailMessage, EmailMessage.status, ("unknown", "sending")),
        ("message", Message, Message.delivery_status, ("unknown",)),
        ("automation", AutomationRun, AutomationRun.status, ("unknown", "pending")),
    ):
        for row in db.scalars(select(model).where(column.in_(states)).order_by(model.id).limit(100)):
            state = getattr(row, column.key)
            items.append({"kind": kind, "id": row.id, "state": state, "review": state == "unknown"})
    for claim in db.scalars(select(OutgoingSendClaim).where(OutgoingSendClaim.message_id.is_(None)).limit(100)):
        items.append({"kind": "claim", "id": claim.key, "state": "unresolved", "review": False})
    return {"items": items}


@router.post("/delivery-reconciliation/{kind}/{ident}")
def reconcile(kind: str, ident: str, body: ReconciliationIn,
              user: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
    """Record external evidence. Never send, reopen a claim or turn an unknown into a scheduled send."""
    from app.db.models import EmailMessage, Message, AutomationRun
    model = {"bulk": Delivery, "email": EmailMessage, "message": Message, "automation": AutomationRun}.get(kind)
    if not model:
        raise HTTPException(404, "Unknown delivery type")
    row = approvals.locked(db, model, ident)
    field = "delivery_status" if kind == "message" else "status"
    if getattr(row, field) != "unknown":
        raise HTTPException(409, "Only an unresolved provider result may be reconciled")
    status = {"accepted": "sent", "not_accepted": "failed", "cancelled": "cancelled"}[body.outcome]
    setattr(row, field, status)
    if kind in ("bulk", "email"):
        row.error = "" if status == "sent" else "Manually reconciled"
        if status == "sent":
            row.sent_at = utcnow()
    audit(db, user, "delivery.reconcile", kind, ident, body.model_dump())
    db.commit()
    return {"status": status}
