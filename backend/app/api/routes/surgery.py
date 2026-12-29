"""Surgery status tracker and the list of updates waiting to be sent to patients."""
from __future__ import annotations

from datetime import date, datetime

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.api.deps import Page, get_or_404, require
from app.core.security import utcnow
from app.db.models import Contact, SurgeryCase, UpdateNotice, User
from app.db.session import get_db
from app.services import contact_import, surgery
from app.services.common import audit, new_ref

router = APIRouter(tags=["surgery"])
VIEW, MANAGE = require("appointments.view"), require("appointments.manage")


@router.get("/surgery/cases")
def cases(status: str | None = None, q: str | None = None, page: Page = Depends(), _: User = Depends(VIEW), db: Session = Depends(get_db)):
    stmt = select(SurgeryCase)
    if status:
        stmt = stmt.where(SurgeryCase.status == status)
    if q:
        like = f"%{q.lower()}%"
        stmt = stmt.where(or_(SurgeryCase.patient_name.ilike(like), SurgeryCase.ehr_number.ilike(like.upper()), SurgeryCase.ref.ilike(like)))
    rows = db.scalars(stmt.order_by(SurgeryCase.updated_at.desc()).limit(page.limit).offset(page.offset)).all()
    return {"items": [surgery.case_out(c) for c in rows]}


class CaseIn(BaseModel):
    ehr_number: str = Field(min_length=2, max_length=40)
    date_of_birth: date
    patient_name: str = Field(min_length=2, max_length=160)
    contact_id: str | None = None
    procedure: str = Field(min_length=2, max_length=200)
    status: str = "enquiry"
    scheduled_at: datetime | None = None
    patient_note: str = Field(default="", max_length=800)
    staff_note: str = Field(default="", max_length=2000)


def _check(body: CaseIn, db: Session) -> None:
    if body.status not in surgery.STATUSES:
        raise HTTPException(422, "Unknown status")
    if body.date_of_birth > date.today():
        raise HTTPException(422, "The date of birth is in the future")
    if body.contact_id:
        get_or_404(db, Contact, body.contact_id)


@router.post("/surgery/cases", status_code=201)
def create_case(body: CaseIn, user: User = Depends(MANAGE), db: Session = Depends(get_db)):
    _check(body, db)
    c = SurgeryCase(ref=new_ref("SRG"), ehr_number=surgery.norm_ehr(body.ehr_number), date_of_birth=body.date_of_birth, patient_name=body.patient_name.strip(),
                    contact_id=body.contact_id, procedure=body.procedure.strip(), status=body.status, scheduled_at=body.scheduled_at,
                    patient_note=body.patient_note.strip(), staff_note=body.staff_note.strip(), created_by=user.id)
    db.add(c)
    db.flush()
    audit(db, user, "surgery.create", "surgery_case", c.id, {"ref": c.ref})
    db.commit()
    return surgery.case_out(c)


@router.put("/surgery/cases/{case_id}")
def update_case(case_id: str, body: CaseIn, user: User = Depends(MANAGE), db: Session = Depends(get_db)):
    _check(body, db)
    c = get_or_404(db, SurgeryCase, case_id)
    changed = c.status != body.status or c.scheduled_at != body.scheduled_at
    c.ehr_number, c.date_of_birth, c.patient_name = surgery.norm_ehr(body.ehr_number), body.date_of_birth, body.patient_name.strip()
    c.contact_id, c.procedure, c.status, c.scheduled_at = body.contact_id, body.procedure.strip(), body.status, body.scheduled_at
    c.patient_note, c.staff_note = body.patient_note.strip(), body.staff_note.strip()
    notice = surgery.raise_notice(db, c, "status") if changed and c.contact_id else None
    audit(db, user, "surgery.update", "surgery_case", c.id, {"ref": c.ref, "status": c.status, "notice": bool(notice)})
    db.commit()
    return {**surgery.case_out(c), "notice_created": bool(notice)}


HEADS = {"ehr": "ehr", "ehr number": "ehr", "ehr no": "ehr", "patient id": "ehr", "dossier": "ehr", "numero de dossier": "ehr", "mrn": "ehr", "numero ehr": "ehr",
         "name": "name", "patient": "name", "patient name": "name", "nom": "name", "nom du patient": "name",
         "date of birth": "dob", "dob": "dob", "birth date": "dob", "date de naissance": "dob", "naissance": "dob",
         "phone": "phone", "telephone": "phone", "tel": "phone", "mobile": "phone", "whatsapp": "phone",
         "procedure": "procedure", "surgery": "procedure", "intervention": "procedure", "operation": "procedure", "chirurgie": "procedure",
         "status": "status", "statut": "status", "date": "when", "surgery date": "when", "date intervention": "when", "scheduled": "when",
         "note": "note", "patient note": "note", "instructions": "note", "consignes": "note"}


@router.post("/surgery/import")
async def import_cases(file: UploadFile = File(...), commit: bool = Form(False), user: User = Depends(MANAGE), db: Session = Depends(get_db)):
    """Preview (commit=false) or save a .csv or .xlsx of surgery cases. A patient is matched by EHR number and procedure, so a second upload updates instead of duplicating."""
    data = await file.read(contact_import.MAX_BYTES + 1)
    try:
        rows = contact_import.read_rows(file.filename or "", data)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None
    head = [contact_import._key(h) for h in rows[0]]
    col = {HEADS[h]: i for i, h in reversed(list(enumerate(head))) if h in HEADS}
    if not {"ehr", "name", "dob", "procedure"} <= set(col):
        raise HTTPException(422, "The first row must name the columns: EHR number, Name, Date of birth and Procedure (Phone, Status, Date and Note are optional)")
    out = {"dry_run": not commit, "total": len(rows) - 1, "created": 0, "updated": 0, "skipped": 0, "errors": []}
    from app.services.contact_points import norm_phone, owner_of_phone
    for n, row in enumerate(rows[1:], start=2):
        get = lambda k: (row[col[k]] if k in col and col[k] < len(row) else None)  # noqa: E731
        ehr, name, dob, proc = surgery.norm_ehr(get("ehr")), str(get("name") or "").strip(), surgery.parse_dob(get("dob")), str(get("procedure") or "").strip()
        status = str(get("status") or "enquiry").strip().lower()
        status = status if status in surgery.STATUSES else "enquiry"
        if not ehr or len(name) < 2 or not dob or len(proc) < 2:
            out["skipped"] += 1
            out["errors"].append({"row": n, "reason": "EHR number, name, a valid date of birth and the procedure are all needed"}) if len(out["errors"]) < 100 else None
            continue
        when = get("when")
        sched = when if isinstance(when, datetime) else None
        if sched is None and when:
            try:
                sched = datetime.fromisoformat(str(when).strip().replace("/", "-")[:19])
            except ValueError:
                sched = None
        phone = norm_phone(get("phone")) if get("phone") else None
        owner = owner_of_phone(db, phone) if phone else None
        existing = db.scalar(select(SurgeryCase).where(SurgeryCase.ehr_number == ehr, SurgeryCase.procedure == proc))
        if existing:
            changed = existing.status != status or (sched and existing.scheduled_at != sched)
            out["updated"] += 1
            if commit:
                existing.status, existing.scheduled_at, existing.date_of_birth, existing.patient_name = status, sched or existing.scheduled_at, dob, name
                existing.contact_id = owner or existing.contact_id
                if get("note"):
                    existing.patient_note = str(get("note")).strip()[:800]
                if changed and existing.contact_id:
                    surgery.raise_notice(db, existing, "status")
        else:
            out["created"] += 1
            if commit:
                db.add(SurgeryCase(ref=new_ref("SRG"), ehr_number=ehr, date_of_birth=dob, patient_name=name, contact_id=owner, procedure=proc, status=status,
                                   scheduled_at=sched, patient_note=str(get("note") or "").strip()[:800], created_by=user.id))
    if commit:
        audit(db, user, "surgery.import", "surgery_case", "import", {k: out[k] for k in ("total", "created", "updated", "skipped")})
        db.commit()
    else:
        db.rollback()
    return out


# ---- updates waiting to be sent ----
def notice_out(n: UpdateNotice, c: Contact | None) -> dict:
    return {"id": n.id, "kind": n.kind, "entity_id": n.entity_id, "contact_id": n.contact_id, "patient_name": n.patient_name, "text_en": n.text_en, "text_fr": n.text_fr,
            "status": n.status, "created_at": n.created_at.isoformat(), "contact_phone": c.phone if c else "", "consent": c.consent_status if c else "",
            "language": (c.preferred_language if c else None) or "fr"}


class AutoIn(BaseModel):
    enabled: bool
    start_hour: int = Field(ge=0, le=23)
    end_hour: int = Field(ge=1, le=24)


@router.get("/updates/auto")
def auto_get(_: User = Depends(VIEW), db: Session = Depends(get_db)):
    from app.services.updates import config
    c = config(db)
    return {k: c[k] for k in ("enabled", "start_hour", "end_hour")}


@router.put("/updates/auto")
def auto_set(body: AutoIn, user: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
    from app.services.common import set_setting
    from app.services.updates import config
    c = {**config(db), **body.model_dump()}
    set_setting(db, "auto_updates", c)
    audit(db, user, "updates.auto", "setting", "auto_updates", body.model_dump())
    db.commit()
    return {k: c[k] for k in ("enabled", "start_hour", "end_hour")}


@router.get("/updates")
def updates(status: str = "pending", page: Page = Depends(), _: User = Depends(VIEW), db: Session = Depends(get_db)):
    rows = db.execute(select(UpdateNotice, Contact).outerjoin(Contact, Contact.id == UpdateNotice.contact_id).where(UpdateNotice.status == status)
                      .order_by(UpdateNotice.created_at.desc()).limit(page.limit).offset(page.offset)).all()
    return {"items": [notice_out(n, c) for n, c in rows]}


@router.post("/updates/{notice_id}/open")
def open_update(notice_id: str, user: User = Depends(require("conversations.reply")), db: Session = Depends(get_db)):
    """Open the patient's WhatsApp chat to send this update (the approved template outside the 24-hour window). Nothing is sent from here."""
    from app.services import chat_state
    n = get_or_404(db, UpdateNotice, notice_id)
    if not n.contact_id:
        raise HTTPException(409, "No patient is linked to this update")
    conv = chat_state.start_whatsapp_chat(db, db.get(Contact, n.contact_id), user)
    audit(db, user, "update.open", "update_notice", n.id, {"kind": n.kind})
    db.commit()
    return {"conversation_id": conv.id}


class DecideIn(BaseModel):
    status: str


@router.post("/updates/{notice_id}/decide")
def decide_update(notice_id: str, body: DecideIn, user: User = Depends(require("conversations.reply")), db: Session = Depends(get_db)):
    if body.status not in ("sent", "dismissed"):
        raise HTTPException(422, "Choose sent or dismissed")
    n = get_or_404(db, UpdateNotice, notice_id)
    n.status, n.decided_by, n.decided_at = body.status, user.id, utcnow()
    audit(db, user, "update.decide", "update_notice", n.id, {"status": body.status})
    db.commit()
    return {"status": n.status}
