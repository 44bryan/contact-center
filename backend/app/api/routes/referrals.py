"""Referral and partner management."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import Page, get_or_404, require
from app.core.security import utcnow
from app.db.models import Contact, Department, Referral, User
from app.db.session import get_db
from app.services.common import audit, new_ref

router = APIRouter(tags=["referrals"])

REFERRAL_STATUSES = ("received", "contacted", "booked", "completed", "lost")
VALID_TRANSITIONS = {
    "received": {"contacted", "lost"},
    "contacted": {"booked", "lost"},
    "booked": {"completed", "lost"},
}


def referral_out(r: Referral) -> dict:
    return {
        "id": r.id, "ref": r.ref, "contact_id": r.contact_id,
        "referrer_name": r.referrer_name, "referrer_type": r.referrer_type,
        "referrer_organization": r.referrer_organization,
        "referrer_phone": r.referrer_phone, "referrer_email": r.referrer_email,
        "reason": r.reason,
        "department_id": r.department_id,
        "department_name": r.department.name_en if r.department else None,
        "status": r.status, "notes": r.notes, "is_synthetic": r.is_synthetic,
        "created_at": r.created_at.isoformat(), "updated_at": r.updated_at.isoformat(),
    }


# ---------------------------------------------------------------- stats (must be before /{id} to avoid route conflict)
@router.get("/referrals/stats")
def referral_stats(_: User = Depends(require("appointments.view")), db: Session = Depends(get_db)):
    """Aggregated referral statistics."""
    total = db.scalar(select(func.count()).select_from(Referral)) or 0
    by_status = dict(db.execute(select(Referral.status, func.count()).group_by(Referral.status)).all())
    by_type = dict(db.execute(select(Referral.referrer_type, func.count()).group_by(Referral.referrer_type)).all())
    completed = by_status.get("completed", 0)
    lost = by_status.get("lost", 0)
    decided = completed + lost
    conversion_rate = round(completed / decided * 100, 1) if decided else None
    return {
        "total": total,
        "by_status": {s: by_status.get(s, 0) for s in REFERRAL_STATUSES},
        "by_type": by_type,
        "conversion_rate": conversion_rate,
    }


# ---------------------------------------------------------------- list
@router.get("/referrals")
def list_referrals(status: str | None = None, page: Page = Depends(),
                   _: User = Depends(require("appointments.view")), db: Session = Depends(get_db)):
    stmt = select(Referral)
    if status:
        stmt = stmt.where(Referral.status == status)
    rows = db.scalars(stmt.order_by(Referral.created_at.desc()).limit(page.limit).offset(page.offset)).all()
    return {"items": [referral_out(r) for r in rows]}


# ---------------------------------------------------------------- detail
@router.get("/referrals/{referral_id}")
def get_referral(referral_id: str, _: User = Depends(require("appointments.view")), db: Session = Depends(get_db)):
    r = get_or_404(db, Referral, referral_id)
    return referral_out(r)


# ---------------------------------------------------------------- create
class ReferralIn(BaseModel):
    contact_id: str
    referrer_name: str = Field(min_length=2, max_length=160)
    referrer_type: str = Field(default="physician", pattern="^(physician|partner|self|other)$")
    referrer_organization: str = Field(default="", max_length=200)
    referrer_phone: str = Field(default="", max_length=40)
    referrer_email: str = Field(default="", max_length=200)
    reason: str = Field(default="", max_length=4000)
    department_id: str | None = None


@router.post("/referrals")
def create_referral(body: ReferralIn, user: User = Depends(require("appointments.manage")), db: Session = Depends(get_db)):
    get_or_404(db, Contact, body.contact_id)
    if body.department_id:
        get_or_404(db, Department, body.department_id)
    r = Referral(ref=new_ref("REF"), created_by=user.id, **body.model_dump())
    db.add(r)
    db.flush()
    audit(db, user, "referral.create", "referral", r.id, {"ref": r.ref, "referrer": r.referrer_name})
    db.commit()
    db.refresh(r)
    return referral_out(r)


# ---------------------------------------------------------------- update
class ReferralUpdate(BaseModel):
    referrer_name: str | None = Field(default=None, min_length=2, max_length=160)
    referrer_type: str | None = Field(default=None, pattern="^(physician|partner|self|other)$")
    referrer_organization: str | None = Field(default=None, max_length=200)
    referrer_phone: str | None = Field(default=None, max_length=40)
    referrer_email: str | None = Field(default=None, max_length=200)
    reason: str | None = Field(default=None, max_length=4000)
    department_id: str | None = None
    notes: str | None = Field(default=None, max_length=4000)


@router.put("/referrals/{referral_id}")
def update_referral(referral_id: str, body: ReferralUpdate,
                    user: User = Depends(require("appointments.manage")), db: Session = Depends(get_db)):
    r = get_or_404(db, Referral, referral_id)
    changes = {}
    for field, value in body.model_dump(exclude_unset=True).items():
        if field == "department_id" and value is not None:
            get_or_404(db, Department, value)
        setattr(r, field, value)
        changes[field] = value
    if not changes:
        raise HTTPException(422, "No fields to update")
    audit(db, user, "referral.update", "referral", r.id, changes)
    db.commit()
    db.refresh(r)
    return referral_out(r)


# ---------------------------------------------------------------- status transition
class StatusIn(BaseModel):
    status: str = Field(pattern="^(received|contacted|booked|completed|lost)$")


@router.put("/referrals/{referral_id}/status")
def update_referral_status(referral_id: str, body: StatusIn,
                           user: User = Depends(require("appointments.manage")), db: Session = Depends(get_db)):
    r = get_or_404(db, Referral, referral_id)
    allowed = VALID_TRANSITIONS.get(r.status)
    if allowed is None:
        raise HTTPException(409, f"Referral in '{r.status}' status cannot be transitioned")
    if body.status not in allowed:
        raise HTTPException(409, f"Cannot transition from '{r.status}' to '{body.status}'. Allowed: {', '.join(sorted(allowed))}")
    old_status = r.status
    r.status = body.status
    audit(db, user, "referral.status", "referral", r.id, {"from": old_status, "to": body.status})
    db.commit()
    db.refresh(r)
    return referral_out(r)
