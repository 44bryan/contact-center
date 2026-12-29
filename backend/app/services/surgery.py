"""Surgery status for patients. Staff keep the cases up to date; the AI reads them only after the patient gives the EHR number and the date of
birth registered at admission. Three wrong tries in an hour lock the chat and hand it to a person. Costs, results and clinical details are never here."""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import utcnow
from app.db.models import Contact, StatusLookup, SurgeryCase, UpdateNotice

STATUSES = ("enquiry", "assessment", "scheduled", "admitted", "done", "followup", "cancelled")
LABEL = {
    "enquiry": {"en": "Your request is registered and with the admissions team", "fr": "Votre demande est enregistrée auprès du service des admissions"},
    "assessment": {"en": "The pre-operative assessment is in progress", "fr": "Le bilan pré-opératoire est en cours"},
    "scheduled": {"en": "Your surgery is scheduled", "fr": "Votre intervention est programmée"},
    "admitted": {"en": "You are admitted", "fr": "Vous êtes admis(e)"},
    "done": {"en": "The surgery has been done", "fr": "L'intervention a été réalisée"},
    "followup": {"en": "You are in post-operative follow-up", "fr": "Vous êtes en suivi post-opératoire"},
    "cancelled": {"en": "This request was cancelled. Please contact the admissions team", "fr": "Cette demande a été annulée. Merci de contacter le service des admissions"},
}
MAX_FAILS, WINDOW = 3, timedelta(hours=1)


def norm_ehr(raw: str | None) -> str:
    return re.sub(r"[\s\-./]", "", str(raw or "")).upper()[:40]


def parse_dob(raw) -> date | None:
    """dd/mm/yyyy (also - . or spaces), yyyy-mm-dd, ddmmyyyy; a spreadsheet date is accepted as it is."""
    if isinstance(raw, datetime):
        return raw.date()
    if isinstance(raw, date):
        return raw
    s = str(raw or "").strip()
    m = re.fullmatch(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})(?:[ T].*)?", s)
    if m:
        y, mo, d = map(int, m.groups())
    else:
        m = re.fullmatch(r"(\d{1,2})[-/. ](\d{1,2})[-/. ](\d{4})", s) or re.fullmatch(r"(\d{2})(\d{2})(\d{4})", s)
        if not m:
            return None
        d, mo, y = map(int, m.groups())
    try:
        out = date(y, mo, d)
    except ValueError:
        return None
    return out if date(1900, 1, 1) <= out <= date.today() else None


def locked(db: Session, contact_id: str) -> bool:
    since = utcnow() - WINDOW
    fails = db.scalar(select(func.count()).select_from(StatusLookup).where(StatusLookup.contact_id == contact_id, StatusLookup.ok.is_(False), StatusLookup.created_at >= since)) or 0
    return fails >= MAX_FAILS


def lookup(db: Session, contact_id: str, ehr_number: str, dob_raw: str) -> dict:
    """{ok, locked, cases}. Both checks must match one registered patient. The answer never says which check failed."""
    if locked(db, contact_id):
        return {"ok": False, "locked": True, "cases": []}
    ehr, dob = norm_ehr(ehr_number), parse_dob(dob_raw)
    rows = []
    if ehr and dob:
        rows = db.scalars(select(SurgeryCase).where(SurgeryCase.ehr_number == ehr, SurgeryCase.date_of_birth == dob, SurgeryCase.status != "cancelled")
                          .order_by(SurgeryCase.updated_at.desc()).limit(3)).all()
    db.add(StatusLookup(contact_id=contact_id, ok=bool(rows), case_ids=[c.id for c in rows]))
    db.commit()
    return {"ok": bool(rows), "locked": False if rows else locked(db, contact_id), "cases": [case_out(c) for c in rows]}


def case_out(c: SurgeryCase) -> dict:
    return {"id": c.id, "ref": c.ref, "ehr_number": c.ehr_number, "date_of_birth": c.date_of_birth.isoformat(), "patient_name": c.patient_name, "contact_id": c.contact_id,
            "procedure": c.procedure, "status": c.status, "scheduled_at": c.scheduled_at.isoformat() if c.scheduled_at else None,
            "patient_note": c.patient_note, "staff_note": c.staff_note, "updated_at": c.updated_at.isoformat()}


def when_text(dt: datetime | None, lang: str) -> str:
    if not dt:
        return ""
    return f"{dt:%d/%m/%Y}" + (f" {'à' if lang == 'fr' else 'at'} {dt:%H:%M}" if (dt.hour or dt.minute) else "")


def patient_text(c: SurgeryCase | dict, lang: str) -> str:
    """What the patient is told: the stage, the date, and the staff's patient-safe instructions. Nothing about cost or clinical detail."""
    g = (lambda k: c[k]) if isinstance(c, dict) else (lambda k: getattr(c, k))
    sched = g("scheduled_at")
    if isinstance(sched, str):
        sched = datetime.fromisoformat(sched)
    first = (g("patient_name") or "").split()[0] if g("patient_name") else ""
    lines = [f"• {'Intervention' if lang == 'fr' else 'Procedure'} : {g('procedure')}".replace(" :", " :" if lang == "fr" else ":"),
             f"• {'Statut' if lang == 'fr' else 'Status'}{' :' if lang == 'fr' else ':'} {LABEL[g('status')][lang]}"]
    if sched and g("status") in ("scheduled", "admitted"):
        lines.append(f"• {'Date' if lang == 'fr' else 'Date'}{' :' if lang == 'fr' else ':'} {when_text(sched, lang)}")
    if (g("patient_note") or "").strip():
        lines.append(f"• {'À savoir' if lang == 'fr' else 'Please note'}{' :' if lang == 'fr' else ':'} {g('patient_note').strip()}")
    return "\n".join(lines)


def raise_notice(db: Session, c: SurgeryCase, why: str) -> UpdateNotice | None:
    """Queue a message for staff to send when the stage or the date changes."""
    if c.status == "cancelled" and why != "status":
        return None
    first = (c.patient_name or "").split()[0]
    parts_en = f"Hello {first}, there is an update on your surgery file at the hospital: {LABEL[c.status]['en'].lower()}."
    parts_fr = f"Bonjour {first}, il y a du nouveau sur votre dossier d'intervention à l'hôpital : {LABEL[c.status]['fr'].lower()}."
    if c.scheduled_at and c.status in ("scheduled", "admitted"):
        parts_en += f" Date: {when_text(c.scheduled_at, 'en')}."
        parts_fr += f" Date : {when_text(c.scheduled_at, 'fr')}."
    parts_en += " Reply STATUS to see the details."
    parts_fr += " Répondez STATUT pour voir les détails."
    n = UpdateNotice(kind="surgery", entity_id=c.id, contact_id=c.contact_id, patient_name=c.patient_name, text_en=parts_en, text_fr=parts_fr)
    db.add(n)
    return n


def raise_optical_notice(db: Session, order, contact: Contact | None) -> UpdateNotice:
    first = (order.patient_name or "").split()[0]
    n = UpdateNotice(kind="optical", entity_id=order.id, contact_id=order.contact_id, patient_name=order.patient_name,
                     text_en=f"Hello, the glasses for {first} (reference {order.ref}) are ready for collection at the optical shop. Please bring your receipt.",
                     text_fr=f"Bonjour, les lunettes de {first} (référence {order.ref}) sont prêtes. Vous pouvez venir les retirer à la boutique d'optique. Merci d'apporter votre reçu.")
    db.add(n)
    return n
