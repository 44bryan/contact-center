"""Sending the queued surgery and glasses updates by themselves, when an administrator has switched it on.
Safe by default: off; only patients who agreed to messages; only within sending hours (hospital local time); each update at most once;
a surgery message never carries the stage or date (the patient replies STATUS and passes the EHR number and date of birth check)."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import utcnow
from app.db.models import Contact, ContactBlock, UpdateNotice
from app.services.common import get_setting, local_now
from app.services.conversation import send_notification

DEFAULTS = {"enabled": False, "start_hour": 8, "end_hour": 19, "surgery_template": "surgery_update_notice", "optical_template": "optical_ready_notice"}
BATCH = 20


def config(db: Session) -> dict:
    return {**DEFAULTS, **(get_setting(db, "auto_updates") or {})}


def in_hours(cfg: dict, hour: int) -> bool:
    s, e = int(cfg["start_hour"]), int(cfg["end_hour"])
    return s <= hour < e if s < e else hour >= s or hour < e


def body_for(n: UpdateNotice, lang: str) -> str:
    """What goes out. For surgery only that an update exists: the details need the patient's identity check."""
    first = (n.patient_name or "").split()[0] if n.patient_name else ""
    if n.kind == "surgery":
        return (f"Bonjour {first}, il y a du nouveau sur votre dossier d'intervention à l'hôpital. Répondez STATUT pour le voir en toute sécurité." if lang == "fr"
                else f"Hello {first}, there is an update on your surgery file at the hospital. Reply STATUS to see it securely.")
    return n.text_fr if lang == "fr" else n.text_en


def run_updates(db: Session) -> dict:
    cfg = config(db)
    summary = {"enabled": bool(cfg["enabled"]), "sent": 0, "waiting": 0}
    if not cfg["enabled"] or not in_hours(cfg, local_now().hour):
        return summary
    rows = db.scalars(select(UpdateNotice).where(UpdateNotice.status == "pending", UpdateNotice.contact_id.is_not(None)).order_by(UpdateNotice.created_at).limit(BATCH)).all()
    for n in rows:
        contact = db.get(Contact, n.contact_id)
        if contact is None or contact.consent_status != "opted_in" or db.scalar(select(ContactBlock.id).where(ContactBlock.contact_id == contact.id)):
            summary["waiting"] += 1  # stays in the staff list: no consent, or blocked
            continue
        lang = "fr" if contact.preferred_language == "fr" else "en"
        template = cfg["surgery_template"] if n.kind == "surgery" else cfg["optical_template"]
        # claim first so two workers never send the same update
        claimed = db.execute(UpdateNotice.__table__.update().where(UpdateNotice.id == n.id, UpdateNotice.status == "pending").values(status="sending")).rowcount
        db.commit()
        if not claimed:
            continue
        try:
            result = send_notification(db, contact, body_for(n, lang), f"update_{n.kind}", template)
        except Exception:  # noqa: BLE001
            db.rollback()
            result = "failed"
        n = db.get(UpdateNotice, n.id)
        if result in ("sent", "simulated", "unknown"):  # unknown may have gone out: never risk a second copy
            n.status = "simulated" if result == "simulated" else "sent"
            n.decided_by, n.decided_at = "auto", utcnow()
            summary["sent"] += 1
        else:  # needs an approved template, failed: back to the staff list
            n.status = "pending"
            summary["waiting"] += 1
        db.commit()
    return summary
