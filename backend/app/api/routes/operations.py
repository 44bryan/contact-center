from datetime import date, datetime, time, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import Page, get_or_404, require
from app.core.security import utcnow
from app.db.models import Appointment, AppointmentSlot, Contact, Department, HospitalService, ServicePrice, Ticket, User, WaitingEntry
from app.db.session import get_db
from app.services.common import audit, get_setting, local_now, new_ref, notify, staff_with
from app.services.conversation import get_or_create_contact
from app.services.hospital import DbHospitalBackend, appointment_dict, slot_dict

router = APIRouter()
PRICE_CATEGORIES = ["Standard", "Fast Track/Express", "VIP", "Outreach"]  # defaults; any label is accepted


@router.get("/departments")
def departments(_: User = Depends(require("services.view", "appointments.view", "tickets.view")), db: Session = Depends(get_db)):
    rows = db.scalars(select(Department).order_by(Department.name_en)).all()
    return {"items": [{"id": d.id, "code": d.code, "name_en": d.name_en, "name_fr": d.name_fr, "is_active": d.is_active} for d in rows]}


# ---------------------------------------------------------------- services and pricing
def price_out(p: ServicePrice) -> dict:
    return {"id": p.id, "category": p.category, "amount_xaf": p.amount_xaf, "price_type": p.price_type, "status": p.status,
            "effective_from": p.effective_from.isoformat(), "is_illustrative": p.is_illustrative}


def service_out(s: HospitalService) -> dict:
    return {"id": s.id, "name_en": s.name_en, "name_fr": s.name_fr, "kind": s.kind, "is_available": s.is_available,
            "department": s.department.code, "department_name": s.department.name_en,
            "prices": [price_out(p) for p in sorted(s.prices, key=lambda p: (p.category, p.effective_from), reverse=True)]}


@router.get("/services")
def services(_: User = Depends(require("services.view")), db: Session = Depends(get_db)):
    rows = db.scalars(select(HospitalService).order_by(HospitalService.name_en)).all()
    return {"items": [service_out(s) for s in rows], "price_categories": PRICE_CATEGORIES, "currency": "XAF"}


class ServiceIn(BaseModel):
    department_id: str
    name_en: str = Field(min_length=2, max_length=160)
    name_fr: str = Field(min_length=2, max_length=160)
    kind: str = Field(default="consultation", pattern="^(consultation|diagnostic|surgery|optical|pharmacy|laboratory|other)$")


@router.post("/services")
def create_service(body: ServiceIn, user: User = Depends(require("services.manage")), db: Session = Depends(get_db)):
    get_or_404(db, Department, body.department_id)
    s = HospitalService(**body.model_dump())
    db.add(s)
    db.flush()
    audit(db, user, "service.create", "service", s.id, {"name": s.name_en})
    db.commit()
    db.refresh(s)
    return service_out(s)


class PriceIn(BaseModel):
    category: str = Field(default="Standard", min_length=2, max_length=40)
    price_type: str = Field(default="fixed", pattern="^(fixed|estimate|assessment)$")
    amount_xaf: int | None = Field(default=None, ge=0, le=100_000_000)
    effective_from: date


@router.post("/services/{service_id}/prices")
def propose_price(service_id: str, body: PriceIn, user: User = Depends(require("services.manage")), db: Session = Depends(get_db)):
    """New prices start as DRAFT. The AI only ever quotes APPROVED prices that are already effective."""
    get_or_404(db, HospitalService, service_id)
    if body.price_type != "assessment" and body.amount_xaf is None:
        raise HTTPException(422, "An amount is required unless the price is set after individual assessment")
    p = ServicePrice(service_id=service_id, category=body.category, price_type=body.price_type,
                     amount_xaf=None if body.price_type == "assessment" else body.amount_xaf, effective_from=body.effective_from)
    db.add(p)
    db.flush()
    audit(db, user, "price.propose", "service_price", p.id, body.model_dump(mode="json"))
    db.commit()
    return price_out(p)


@router.post("/prices/{price_id}/approve")
def approve_price(price_id: str, user: User = Depends(require("pricing.approve")), db: Session = Depends(get_db)):
    p = get_or_404(db, ServicePrice, price_id)
    if p.status != "draft":
        raise HTTPException(409, "Only draft prices can be approved")
    p.status, p.approved_by = "approved", user.id
    audit(db, user, "price.approve", "service_price", p.id, {"amount_xaf": p.amount_xaf, "category": p.category})
    db.commit()
    return price_out(p)


@router.post("/prices/{price_id}/retire")
def retire_price(price_id: str, user: User = Depends(require("pricing.approve")), db: Session = Depends(get_db)):
    p = get_or_404(db, ServicePrice, price_id)
    p.status = "retired"
    audit(db, user, "price.retire", "service_price", p.id)
    db.commit()
    return price_out(p)


# ---------------------------------------------------------------- appointments
@router.get("/appointments/slots")
def slots(department: str | None = None, date_from: date | None = None, days: int = Query(7, ge=1, le=31),
          _: User = Depends(require("appointments.view")), db: Session = Depends(get_db)):
    start = datetime.combine(date_from or local_now().date(), time.min)
    stmt = select(AppointmentSlot).where(AppointmentSlot.start_at >= start, AppointmentSlot.start_at < start + timedelta(days=days))
    if department:
        stmt = stmt.join(Department).where(Department.code == department)
    rows = db.scalars(stmt.order_by(AppointmentSlot.start_at).limit(500)).all()
    return {"items": [slot_dict(s) for s in rows]}


class SlotsIn(BaseModel):
    department_id: str
    specialist: str = Field(default="", max_length=120)
    day: date
    times: list[str] = Field(min_length=1, max_length=40)  # "09:00"
    capacity: int = Field(default=1, ge=1, le=50)
    category: str = Field(default="Standard", max_length=40)


@router.post("/appointments/slots")
def create_slots(body: SlotsIn, user: User = Depends(require("appointments.manage")), db: Session = Depends(get_db)):
    get_or_404(db, Department, body.department_id)
    created = 0
    for t in dict.fromkeys(x.strip() for x in body.times):  # de-duplicate, keep order
        try:
            start = datetime.combine(body.day, time.fromisoformat(t))
        except ValueError:
            raise HTTPException(422, f"Invalid time '{t}' (use HH:MM)") from None
        exists = db.scalar(select(AppointmentSlot).where(AppointmentSlot.department_id == body.department_id,
                                                         AppointmentSlot.specialist == body.specialist, AppointmentSlot.start_at == start))
        if not exists:
            db.add(AppointmentSlot(department_id=body.department_id, specialist=body.specialist, start_at=start,
                                   capacity=body.capacity, category=body.category))
            created += 1
    audit(db, user, "slots.create", "appointment_slot", "", {"day": body.day.isoformat(), "created": created})
    db.commit()
    return {"created": created}


@router.get("/appointments")
def appointments(status: str | None = None, date_from: date | None = None, page: Page = Depends(),
                 _: User = Depends(require("appointments.view")), db: Session = Depends(get_db)):
    stmt = select(Appointment).join(AppointmentSlot)
    if status:
        stmt = stmt.where(Appointment.status == status)
    if date_from:
        stmt = stmt.where(AppointmentSlot.start_at >= datetime.combine(date_from, time.min))
    rows = db.scalars(stmt.order_by(AppointmentSlot.start_at.desc()).limit(page.limit).offset(page.offset)).all()
    return {"items": [{**appointment_dict(a), "contact_phone": a.contact.phone, "is_synthetic": a.is_synthetic,
                       "created_at": a.created_at.isoformat()} for a in rows]}


class BookIn(BaseModel):
    slot_id: str
    patient_name: str = Field(min_length=2, max_length=80)
    phone: str = Field(pattern=r"^\+?\d{8,15}$")
    idempotency_key: str = Field(min_length=8, max_length=64)  # generated by the client once per form submission


@router.post("/appointments")
def book(body: BookIn, user: User = Depends(require("appointments.manage")), db: Session = Depends(get_db)):
    contact = get_or_create_contact(db, body.phone, body.patient_name, synthetic=False)
    db.commit()
    res = DbHospitalBackend(db).book_appointment(body.slot_id, contact.id, body.patient_name, f"agent:{body.idempotency_key}", source="agent")
    if not res["ok"]:
        raise HTTPException(409, {"slot_full": "This slot is now full", "unknown_slot": "Unknown slot"}.get(res["reason"], "Booking failed"))
    audit(db, user, "appointment.book", "appointment", res["ref"], {"slot_id": body.slot_id})
    db.commit()
    return DbHospitalBackend(db).get_appointment(res["ref"])


class RescheduleIn(BaseModel):
    new_slot_id: str


@router.post("/appointments/{ref}/reschedule")
def reschedule(ref: str, body: RescheduleIn, user: User = Depends(require("appointments.manage")), db: Session = Depends(get_db)):
    backend = DbHospitalBackend(db)
    res = backend.reschedule_appointment(ref, None, body.new_slot_id)
    if not res["ok"]:
        raise HTTPException(409 if res["reason"] == "slot_full" else 404,
                            {"slot_full": "The new slot is full", "unknown_slot": "Unknown slot"}.get(res["reason"], "No active appointment with this reference"))
    audit(db, user, "appointment.reschedule", "appointment", ref, {"new_slot_id": body.new_slot_id})
    db.commit()
    return backend.get_appointment(ref)


@router.post("/appointments/{ref}/cancel")
def cancel(ref: str, user: User = Depends(require("appointments.manage")), db: Session = Depends(get_db)):
    backend = DbHospitalBackend(db)
    if not backend.cancel_appointment(ref, None)["ok"]:
        raise HTTPException(404, "No active appointment with this reference")
    audit(db, user, "appointment.cancel", "appointment", ref)
    _announce_free_place(db, ref)
    db.commit()
    return backend.get_appointment(ref)


def _announce_free_place(db: Session, ref: str) -> None:
    """Tell booking staff that someone on the waiting list may now be seen. The patient is not messaged."""
    a = db.scalar(select(Appointment).where(Appointment.ref == ref))
    if a.slot.start_at <= local_now():
        return
    waiting = db.scalar(select(func.count()).select_from(WaitingEntry).where(
        WaitingEntry.department_id == a.slot.department_id, WaitingEntry.status == "waiting"))
    if waiting:
        for uid in staff_with(db, "appointments.manage", a.slot.department_id):
            notify(db, uid, "waiting_list", "A place opened for the waiting list",
                   f"{a.slot.department.name_en}: {waiting}", link="/appointments", entity_type="appointment", entity_id=ref)


# ---------------------------------------------------------------- tickets and complaints
def ticket_out(t: Ticket) -> dict:
    overdue = bool(t.due_at and t.status in ("open", "in_progress") and t.due_at < utcnow())
    return {"id": t.id, "ref": t.ref, "kind": t.kind, "status": t.status, "priority": t.priority, "description": t.description,
            "resolution": t.resolution, "history": t.history or [], "conversation_id": t.conversation_id,
            "assigned_user_id": t.assigned_user_id, "department_id": t.department_id, "is_synthetic": t.is_synthetic,
            "due_at": t.due_at.isoformat() if t.due_at else None, "overdue": overdue, "created_at": t.created_at.isoformat()}


@router.get("/tickets")
def tickets(status: str | None = None, page: Page = Depends(), _: User = Depends(require("tickets.view")), db: Session = Depends(get_db)):
    stmt = select(Ticket)
    if status:
        stmt = stmt.where(Ticket.status == status)
    rows = db.scalars(stmt.order_by(Ticket.created_at.desc()).limit(page.limit).offset(page.offset)).all()
    return {"items": [ticket_out(t) for t in rows]}


class TicketIn(BaseModel):
    kind: str = Field(default="complaint", pattern="^(complaint|enquiry)$")
    description: str = Field(min_length=5, max_length=4000)
    priority: str = Field(default="normal", pattern="^(low|normal|high|urgent)$")
    department_id: str | None = None
    conversation_id: str | None = None


@router.post("/tickets")
def create_ticket(body: TicketIn, user: User = Depends(require("tickets.manage")), db: Session = Depends(get_db)):
    hours = int(get_setting(db, "complaint_sla_hours") or 72)
    t = Ticket(ref=new_ref("TCK"), due_at=utcnow() + timedelta(hours=hours),
               history=[{"at": utcnow().isoformat(), "status": "open", "by": user.full_name}], **body.model_dump())
    db.add(t)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(422, "Unknown department or conversation") from None
    audit(db, user, "ticket.create", "ticket", t.id, {"ref": t.ref})
    if t.kind == "complaint":
        from app.services import workflows
        workflows.emit(db, "complaint.opened", {"contact_id": t.contact_id or "", "conversation_id": t.conversation_id or "", "kind": "complaint", "priority": t.priority}, t.id)
    db.commit()
    return ticket_out(t)


class TicketPatch(BaseModel):
    status: str | None = Field(default=None, pattern="^(open|in_progress|resolved|closed)$")
    priority: str | None = Field(default=None, pattern="^(low|normal|high|urgent)$")
    resolution: str | None = Field(default=None, max_length=4000)
    assign_to_me: bool = False
    comment: str | None = Field(default=None, max_length=2000)


@router.patch("/tickets/{ticket_id}")
def update_ticket(ticket_id: str, body: TicketPatch, user: User = Depends(require("tickets.manage")), db: Session = Depends(get_db)):
    t = get_or_404(db, Ticket, ticket_id)
    if body.status in ("resolved", "closed") and not (body.resolution or t.resolution):
        raise HTTPException(422, "Document the resolution before resolving or closing a ticket")
    entry = {"at": utcnow().isoformat(), "by": user.full_name}
    if body.status and body.status != t.status:
        t.status = entry["status"] = body.status
    if body.priority:
        t.priority = entry["priority"] = body.priority
    if body.resolution is not None:
        t.resolution = body.resolution
    if body.assign_to_me:
        t.assigned_user_id, entry["assigned"] = user.id, user.full_name
    if body.comment:
        entry["comment"] = body.comment
    t.history = (t.history or []) + [entry]
    audit(db, user, "ticket.update", "ticket", t.id, {k: v for k, v in entry.items() if k not in ("at", "by")})
    db.commit()
    notified = None
    if "status" in entry and t.kind == "complaint":
        from app.services.automation import notify_ticket_status
        notified = notify_ticket_status(db, t)  # tells the patient the new status (honours opt-out)
    return {**ticket_out(t), "patient_notification": notified}
