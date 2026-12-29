"""The optical shop: glasses ordered, ready for collection, collected. The AI can tell a patient the status; staff keep it up to date."""
from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.api.deps import Page, get_or_404, require
from app.core.security import utcnow
from app.db.models import Contact, OpticalOrder, User
from app.db.session import get_db
from app.services.common import audit, new_ref

router = APIRouter(prefix="/optical", tags=["optical"])
STATUSES = ("received", "in_lab", "ready", "collected", "cancelled")


def order_out(o: OpticalOrder, c: Contact | None = None) -> dict:
    c = c or o.__dict__.get("contact")
    return {"id": o.id, "ref": o.ref, "contact_id": o.contact_id, "patient_name": o.patient_name, "description": o.description, "status": o.status,
            "expected_on": o.expected_on.isoformat() if o.expected_on else None, "ready_at": o.ready_at.isoformat() if o.ready_at else None,
            "collected_at": o.collected_at.isoformat() if o.collected_at else None, "notified_at": o.notified_at.isoformat() if o.notified_at else None,
            "contact_name": c.display_name if c else "", "contact_phone": c.phone if c else "", "created_at": o.created_at.isoformat()}


@router.get("/orders")
def orders(status: str | None = None, q: str | None = None, page: Page = Depends(), _: User = Depends(require("appointments.view")), db: Session = Depends(get_db)):
    stmt = select(OpticalOrder, Contact).join(Contact, Contact.id == OpticalOrder.contact_id)
    if status:
        stmt = stmt.where(OpticalOrder.status == status)
    if q:
        like = f"%{q.lower()}%"
        stmt = stmt.where(or_(OpticalOrder.patient_name.ilike(like), OpticalOrder.ref.ilike(like), Contact.phone.like(like), Contact.display_name.ilike(like)))
    rows = db.execute(stmt.order_by(OpticalOrder.created_at.desc()).limit(page.limit).offset(page.offset)).all()
    return {"items": [order_out(o, c) for o, c in rows]}


class OrderIn(BaseModel):
    contact_id: str
    patient_name: str = Field(min_length=2, max_length=120)
    description: str = Field(default="", max_length=300)
    expected_on: date | None = None


@router.post("/orders", status_code=201)
def create_order(body: OrderIn, user: User = Depends(require("appointments.manage")), db: Session = Depends(get_db)):
    c = get_or_404(db, Contact, body.contact_id)
    o = OpticalOrder(ref=new_ref("OPT"), contact_id=c.id, patient_name=body.patient_name.strip(), description=body.description.strip(),
                     expected_on=body.expected_on, created_by=user.id, is_synthetic=bool(c.is_synthetic))
    db.add(o)
    audit(db, user, "optical.create", "optical_order", o.id, {"ref": o.ref})
    db.commit()
    return order_out(o, c)


class StatusIn(BaseModel):
    status: str


@router.post("/orders/{order_id}/status")
def set_status(order_id: str, body: StatusIn, user: User = Depends(require("appointments.manage")), db: Session = Depends(get_db)):
    if body.status not in STATUSES:
        raise HTTPException(422, "Unknown status")
    o = get_or_404(db, OpticalOrder, order_id)
    was = o.status
    o.status = body.status
    if body.status == "ready" and not o.ready_at:
        o.ready_at = utcnow()
    if body.status == "collected":
        o.collected_at = utcnow()
    if body.status == "ready" and was != "ready":
        from app.services import surgery
        surgery.raise_optical_notice(db, o, db.get(Contact, o.contact_id))  # staff see "tell the patient" in the updates list
    audit(db, user, "optical.status", "optical_order", o.id, {"ref": o.ref, "status": body.status})
    db.commit()
    return order_out(o, db.get(Contact, o.contact_id))


@router.post("/orders/{order_id}/notify")
def notify_patient(order_id: str, user: User = Depends(require("conversations.reply")), db: Session = Depends(get_db)):
    """Open the patient's WhatsApp chat so staff can send the approved "ready for collection" template. Nothing is sent from here."""
    from app.services import chat_state
    o = get_or_404(db, OpticalOrder, order_id)
    if o.status != "ready":
        raise HTTPException(409, "Mark the glasses as ready first")
    conv = chat_state.start_whatsapp_chat(db, db.get(Contact, o.contact_id), user)
    o.notified_at = utcnow()
    audit(db, user, "optical.notify", "optical_order", o.id, {"ref": o.ref})
    db.commit()
    return {"conversation_id": conv.id, "template": "optical_order_collection", "order_ref": o.ref}
