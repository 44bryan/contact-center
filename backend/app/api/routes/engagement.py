"""VIP patients, patient memory, the message calendar and feedback requests."""
from __future__ import annotations

from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import Page, get_or_404, require
from app.db.models import Campaign, Contact, FeedbackRequest, MessageOccasion, User, VipProfile
from app.db.session import get_db
from app.services import memory, occasions, vip
from app.services.common import audit

router = APIRouter(tags=["engagement"])


# ---- VIP ----
class VipIn(BaseModel):
    coordinator_user_id: str | None = None
    note: str = Field(default="", max_length=300)


@router.get("/vip")
def vip_list(_: User = Depends(require("contacts.view")), db: Session = Depends(get_db)):
    rows = db.execute(select(VipProfile, Contact).join(Contact, Contact.id == VipProfile.contact_id).order_by(Contact.display_name)).all()
    return {"items": [{"contact_id": p.contact_id, "name": c.display_name or c.phone, "phone": c.phone, "coordinator_user_id": p.coordinator_user_id, "note": p.note} for p, c in rows]}


@router.put("/contacts/{contact_id}/vip")
def vip_set(contact_id: str, body: VipIn, user: User = Depends(require("contacts.manage")), db: Session = Depends(get_db)):
    c = get_or_404(db, Contact, contact_id)
    if body.coordinator_user_id:
        get_or_404(db, User, body.coordinator_user_id)
    p = vip.profile(db, c.id) or VipProfile(contact_id=c.id, created_by=user.id)
    p.coordinator_user_id, p.note = body.coordinator_user_id, body.note.strip()
    db.add(p)
    audit(db, user, "vip.set", "contact", c.id, {"coordinator": body.coordinator_user_id})
    db.commit()
    return {"vip": True}


@router.delete("/contacts/{contact_id}/vip")
def vip_unset(contact_id: str, user: User = Depends(require("contacts.manage")), db: Session = Depends(get_db)):
    p = vip.profile(db, contact_id)
    if p:
        db.delete(p)
        audit(db, user, "vip.unset", "contact", contact_id)
        db.commit()
    return {"vip": False}


# ---- memory ----
@router.get("/contacts/{contact_id}/memory")
def memory_get(contact_id: str, _: User = Depends(require("contacts.view")), db: Session = Depends(get_db)):
    get_or_404(db, Contact, contact_id)
    return {"facts": memory.recall(db, contact_id)}


@router.delete("/contacts/{contact_id}/memory")
def memory_erase(contact_id: str, user: User = Depends(require("contacts.manage")), db: Session = Depends(get_db)):
    get_or_404(db, Contact, contact_id)
    memory.erase(db, contact_id)
    audit(db, user, "memory.erase", "contact", contact_id)
    db.commit()
    return {"facts": {}}


# ---- message calendar ----
def occ_out(o: MessageOccasion) -> dict:
    return {"id": o.id, "date": o.occasion_date.isoformat(), "kind": o.kind, "title_en": o.title_en, "title_fr": o.title_fr, "text_en": o.text_en, "text_fr": o.text_fr, "status": o.status, "campaign_id": o.campaign_id}


@router.get("/calendar")
def calendar_list(year: int = Query(default_factory=lambda: date.today().year, ge=2024, le=2100), _: User = Depends(require("campaigns.view")), db: Session = Depends(get_db)):
    rows = db.scalars(select(MessageOccasion).where(MessageOccasion.occasion_date >= date(year, 1, 1), MessageOccasion.occasion_date <= date(year, 12, 31)).order_by(MessageOccasion.occasion_date)).all()
    return {"year": year, "items": [occ_out(o) for o in rows]}


@router.post("/calendar/seed")
def calendar_seed(year: int = Query(ge=2024, le=2100), user: User = Depends(require("campaigns.manage")), db: Session = Depends(get_db)):
    added = occasions.seed(db, year)
    audit(db, user, "calendar.seed", "message_occasion", str(year), {"added": added})
    db.commit()
    return {"added": added}


class OccIn(BaseModel):
    occasion_date: date
    kind: str = Field(default="custom", pattern="^(holiday|tip|awareness|custom)$")
    title_en: str = Field(min_length=2, max_length=160)
    title_fr: str = Field(default="", max_length=160)
    text_en: str = Field(min_length=5, max_length=900)
    text_fr: str = Field(default="", max_length=900)


@router.post("/calendar", status_code=201)
def calendar_add(body: OccIn, user: User = Depends(require("campaigns.manage")), db: Session = Depends(get_db)):
    o = MessageOccasion(**body.model_dump())
    db.add(o)
    audit(db, user, "calendar.add", "message_occasion", "", {"title": body.title_en})
    db.commit()
    return occ_out(o)


@router.put("/calendar/{occ_id}")
def calendar_edit(occ_id: str, body: OccIn, user: User = Depends(require("campaigns.manage")), db: Session = Depends(get_db)):
    o = get_or_404(db, MessageOccasion, occ_id)
    if o.status == "campaign":
        raise HTTPException(409, "A campaign was already made from this entry. Edit the campaign instead")
    for k, v in body.model_dump().items():
        setattr(o, k, v)
    audit(db, user, "calendar.edit", "message_occasion", o.id)
    db.commit()
    return occ_out(o)


class OccStatus(BaseModel):
    status: str = Field(pattern="^(planned|skipped)$")


@router.post("/calendar/{occ_id}/status")
def calendar_status(occ_id: str, body: OccStatus, user: User = Depends(require("campaigns.manage")), db: Session = Depends(get_db)):
    o = get_or_404(db, MessageOccasion, occ_id)
    if o.status == "campaign":
        raise HTTPException(409, "A campaign was already made from this entry")
    o.status = body.status
    db.commit()
    return occ_out(o)


class MakeCampaign(BaseModel):
    channel: str = Field(default="whatsapp", pattern="^(whatsapp|email)$")


@router.post("/calendar/{occ_id}/campaign", status_code=201)
def calendar_campaign(occ_id: str, body: MakeCampaign, user: User = Depends(require("campaigns.manage")), db: Session = Depends(get_db)):
    """A draft campaign with this wording. It is not sent and not scheduled: it goes through submission and approval like any other."""
    o = get_or_404(db, MessageOccasion, occ_id)
    if o.status == "campaign":
        raise HTTPException(409, "A campaign was already made from this entry")
    c = Campaign(name=f"{o.title_en} {o.occasion_date.year}", description=f"From the message calendar, planned for {o.occasion_date.isoformat()}", campaign_type="one_time",
                 channel=body.channel, audience_filter={}, content={"text": o.text_en, "text_fr": o.text_fr or o.text_en, "from_calendar": o.id}, created_by=user.id, last_edited_by=user.id)
    db.add(c)
    db.flush()
    o.status, o.campaign_id = "campaign", c.id
    audit(db, user, "calendar.campaign", "campaign", c.id, {"occasion": o.id})
    db.commit()
    return {"campaign_id": c.id}


# ---- feedback requests ----
class FeedbackCampaignIn(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    channel: str = Field(default="whatsapp", pattern="^(whatsapp|email)$")
    text_en: str = Field(default="Hello, thank you for visiting the Magrabi ICO Cameroon Eye Institute. How was your visit? Please reply with a number from 1 (poor) to 5 (excellent).", max_length=900)
    text_fr: str = Field(default="Bonjour, merci de votre visite à l'Institut ophtalmologique Magrabi ICO Cameroun. Comment s'est passée votre visite ? Répondez par un chiffre de 1 (mauvais) à 5 (excellent).", max_length=900)


@router.post("/feedback/campaigns", status_code=201)
def feedback_campaign(body: FeedbackCampaignIn, user: User = Depends(require("campaigns.manage")), db: Session = Depends(get_db)):
    """A draft campaign asking for a 1 to 5 rating. After it is approved and sent, a patient's reply counts in the Feedback module."""
    c = Campaign(name=body.name.strip(), description="Feedback request", campaign_type="one_time", channel=body.channel, audience_filter={},
                 content={"kind": "feedback", "text": body.text_en, "text_fr": body.text_fr}, created_by=user.id, last_edited_by=user.id)
    db.add(c)
    audit(db, user, "feedback.campaign", "campaign", "", {"name": body.name})
    db.commit()
    return {"campaign_id": c.id}


@router.get("/feedback/campaigns")
def feedback_campaigns(page: Page = Depends(), _: User = Depends(require("campaigns.view")), db: Session = Depends(get_db)):
    camps = [c for c in db.scalars(select(Campaign).order_by(Campaign.created_at.desc()).limit(200)).all() if (c.content or {}).get("kind") == "feedback"]
    out = []
    for c in camps:
        asked = db.scalar(select(func.count()).select_from(FeedbackRequest).where(FeedbackRequest.campaign_id == c.id)) or 0
        got, avg = db.execute(select(func.count(), func.avg(FeedbackRequest.rating)).where(FeedbackRequest.campaign_id == c.id, FeedbackRequest.status == "answered")).one()
        out.append({"id": c.id, "name": c.name, "status": c.status, "asked": asked, "answered": got or 0, "average": round(float(avg), 2) if avg else None,
                    "created_at": c.created_at.isoformat()})
    return {"items": out}
