"""Attendance and the appointment waiting list. Nothing here sends a message to a patient."""
from __future__ import annotations

from datetime import timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_or_404, require
from app.db.models import Appointment, AppointmentSlot, Department, User, WaitingEntry
from app.db.session import get_db
from app.services.common import audit, local_now
from app.services.conversation import get_or_create_contact
from app.services.hospital import DbHospitalBackend

router = APIRouter(tags=["attendance"])


class AttendanceIn(BaseModel):
    status: Literal["completed", "no_show"]


@router.post("/appointments/{ref}/attendance")
def attendance(ref: str, body: AttendanceIn, user: User = Depends(require("appointments.manage")),
               db: Session = Depends(get_db)):
    """Record whether the patient came. Allowed from the appointment time on; a mistake can be corrected."""
    a = db.scalar(select(Appointment).where(Appointment.ref == ref))
    if a is None or a.status == "cancelled":
        raise HTTPException(404, "No appointment with this reference")
    if a.slot.start_at > local_now():
        raise HTTPException(409, "This appointment has not started yet")
    a.status = body.status
    audit(db, user, "appointment.attendance", "appointment", ref, {"status": body.status})
    if body.status == "no_show" and not a.is_synthetic:
        from app.services import workflows
        workflows.emit(db, "appointment.no_show", {"appointment_ref": ref, "contact_id": a.contact_id or "", "kind": "appointment"}, a.id)
    db.commit()
    return DbHospitalBackend(db).get_appointment(ref)


@router.get("/appointments/attendance-summary")
def summary(days: int = Query(30, ge=1, le=366), _: User = Depends(require("appointments.view")),
            db: Session = Depends(get_db)):
    now = local_now()
    counts = dict(db.execute(select(Appointment.status, func.count()).join(AppointmentSlot).where(
        AppointmentSlot.start_at >= now - timedelta(days=days), AppointmentSlot.start_at <= now,
        Appointment.status != "cancelled").group_by(Appointment.status)).all())
    came, missed = counts.get("completed", 0), counts.get("no_show", 0)
    return {"days": days, "attended": came, "no_show": missed, "not_recorded": counts.get("booked", 0),
            "no_show_percent": round(100 * missed / (came + missed), 1) if came + missed else None}


class WaitingIn(BaseModel):
    department_id: str
    patient_name: str = Field(min_length=2, max_length=80)
    phone: str = Field(pattern=r"^\+?\d{8,15}$")
    note: str = Field(default="", max_length=300)


def _next_free(db: Session, department_id: str):
    return db.scalar(select(func.min(AppointmentSlot.start_at)).where(
        AppointmentSlot.department_id == department_id, AppointmentSlot.start_at > local_now(),
        AppointmentSlot.booked_count < AppointmentSlot.capacity))


def _out(db: Session, w: WaitingEntry) -> dict:
    free = _next_free(db, w.department_id) if w.status == "waiting" else None
    return {"id": w.id, "department_id": w.department_id, "department": w.department.name_en,
            "department_fr": w.department.name_fr, "patient_name": w.patient_name, "phone": w.contact.phone,
            "note": w.note, "status": w.status, "created_at": w.created_at.isoformat(),
            "next_free": free.isoformat() if free else None}


@router.get("/waiting-list")
def waiting_list(status: str = Query("waiting", pattern="^(waiting|booked|removed)$"),
                 _: User = Depends(require("appointments.view")), db: Session = Depends(get_db)):
    rows = db.scalars(select(WaitingEntry).where(WaitingEntry.status == status)
                      .order_by(WaitingEntry.created_at).limit(500)).all()
    return {"items": [_out(db, w) for w in rows]}


@router.post("/waiting-list", status_code=201)
def add(body: WaitingIn, user: User = Depends(require("appointments.manage")), db: Session = Depends(get_db)):
    get_or_404(db, Department, body.department_id)
    contact = get_or_create_contact(db, body.phone, body.patient_name, synthetic=False)
    if db.scalar(select(WaitingEntry).where(WaitingEntry.contact_id == contact.id, WaitingEntry.status == "waiting",
                                            WaitingEntry.department_id == body.department_id)):
        raise HTTPException(409, "This patient is already waiting for this department")
    w = WaitingEntry(department_id=body.department_id, contact_id=contact.id, patient_name=body.patient_name.strip(),
                     note=body.note.strip(), created_by=user.id)
    db.add(w)
    db.flush()
    audit(db, user, "waiting.add", "waiting_entry", w.id)
    db.commit()
    return _out(db, w)


class WaitingStatusIn(BaseModel):
    status: Literal["booked", "removed", "waiting"]


@router.post("/waiting-list/{entry_id}/status")
def set_status(entry_id: str, body: WaitingStatusIn, user: User = Depends(require("appointments.manage")),
               db: Session = Depends(get_db)):
    w = get_or_404(db, WaitingEntry, entry_id)
    w.status = body.status
    audit(db, user, "waiting.status", "waiting_entry", w.id, {"status": body.status})
    db.commit()
    return _out(db, w)
