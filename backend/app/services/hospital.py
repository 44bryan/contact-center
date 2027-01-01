"""Database-backed implementation of the authorised hospital tools, identity verification and knowledge indexing.

This is the "local scheduling" adapter used in demonstration mode and wherever the contact centre is
the appointment system of record. When the MICEI EHR becomes the authority, implement the same
`HospitalBackend` protocol (app/ai/tools.py) against the EHR API and select it in
`conversation.build_orchestrator` — do not keep two independent appointment stores.
"""
from __future__ import annotations

import hashlib
from functools import lru_cache
from datetime import date, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.ai.intent import DEPARTMENT_SYNONYMS
from app.ai.textutil import content_tokens
from app.core import identity as otp
from app.core.config import get_settings
from app.core.security import utcnow
from app.db.models import (Appointment, AppointmentSlot, Contact, DemoOutbox, Department, Document, DocumentChunk,
                           HospitalService, IdentitySession, ServicePrice, Ticket)
from app.rag import voyage
from app.rag.core import Chunk, HashingEmbedder, HybridRetriever, chunk_text
from app.services.common import get_setting, local_now, new_ref

PRICE_WORDS = {"price", "cost", "combien", "prix", "tarif", "coute", "coutent", "fee", "much", "frai", "pay", "payer"}


def slot_dict(slot: AppointmentSlot) -> dict:
    return {"id": slot.id, "start_at": slot.start_at.isoformat(), "specialist": slot.specialist, "category": slot.category,
            "department": slot.department.code, "capacity": slot.capacity, "booked_count": slot.booked_count}


def appointment_dict(a: Appointment) -> dict:
    return {"ref": a.ref, "status": a.status, "patient_name": a.patient_name, "start_at": a.slot.start_at.isoformat(),
            "specialist": a.slot.specialist, "category": a.slot.category, "department": a.slot.department.code,
            "contact_id": a.contact_id, "source": a.source}


class DbHospitalBackend:
    def __init__(self, db: Session, synthetic: bool = False):
        self.db = db
        self.synthetic = synthetic

    def get_departments(self) -> list[dict]:
        rows = self.db.scalars(select(Department).where(Department.is_active.is_(True)).order_by(Department.name_en)).all()
        return [{"code": d.code, "name_en": d.name_en, "name_fr": d.name_fr} for d in rows]

    def get_hospital_services(self, department: str | None) -> list[dict]:
        q = select(HospitalService).join(Department).where(HospitalService.is_available.is_(True))
        if department:
            q = q.where(Department.code == department)
        return [{"name_en": s.name_en, "name_fr": s.name_fr, "kind": s.kind, "department": s.department.code}
                for s in self.db.scalars(q.order_by(HospitalService.name_en)).all()]

    def get_consultation_price(self, query: str) -> list[dict]:
        """Approved, currently effective prices whose service best matches the question. Never estimates."""
        q_tokens = set(content_tokens(query)) - PRICE_WORDS
        today = local_now().date()
        scored: list[tuple[int, HospitalService]] = []
        for s in self.db.scalars(select(HospitalService).where(HospitalService.is_available.is_(True))).all():
            words = set(content_tokens(f"{s.name_en} {s.name_fr} {s.department.name_en} {s.department.name_fr} "
                                       + " ".join(DEPARTMENT_SYNONYMS.get(s.department.code, []))))
            overlap = len(q_tokens & words) if q_tokens else 1  # a general question ("your prices") lists every approved price
            if overlap:
                scored.append((overlap, s))
        if not scored:
            return []
        best = max(score for score, _ in scored)
        out = []
        for _, s in [x for x in scored if x[0] == best]:
            latest: dict[str, ServicePrice] = {}
            for p in s.prices:
                if p.status == "approved" and p.effective_from <= today:
                    if p.category not in latest or p.effective_from > latest[p.category].effective_from:
                        latest[p.category] = p
            for p in latest.values():
                out.append({"service_en": s.name_en, "service_fr": s.name_fr, "category": p.category,
                            "amount_xaf": p.amount_xaf, "price_type": p.price_type,
                            "effective_from": p.effective_from.isoformat(), "is_illustrative": p.is_illustrative})
        return out

    def get_available_appointments(self, department: str, date_from: date, days: int, limit: int) -> list[dict]:
        start = max(datetime.combine(date_from, datetime.min.time()), local_now())
        end = datetime.combine(date_from + timedelta(days=days), datetime.min.time())
        rows = self.db.scalars(
            select(AppointmentSlot).join(Department).where(
                Department.code == department, AppointmentSlot.start_at >= start, AppointmentSlot.start_at < end,
                AppointmentSlot.booked_count < AppointmentSlot.capacity).order_by(AppointmentSlot.start_at).limit(limit)).all()
        return [slot_dict(s) for s in rows]

    def book_appointment(self, slot_id: str, contact_id: str, patient_name: str, idempotency_key: str, source: str = "ai") -> dict:
        db = self.db
        existing = db.scalar(select(Appointment).where(Appointment.idempotency_key == idempotency_key))
        if existing and existing.status == "booked":
            return {"ok": True, "ref": existing.ref, "duplicate": True}  # retried confirmation: same booking
        if existing:
            idempotency_key = f"{idempotency_key}:{new_ref('R')}"  # a deliberate re-booking after a cancellation
        if db.get(AppointmentSlot, slot_id) is None:
            return {"ok": False, "reason": "unknown_slot"}
        db.commit()  # start the booking in its own transaction
        # Atomic capacity check: only one of two simultaneous requests can win the last place.
        res = db.execute(update(AppointmentSlot)
                         .where(AppointmentSlot.id == slot_id, AppointmentSlot.booked_count < AppointmentSlot.capacity)
                         .values(booked_count=AppointmentSlot.booked_count + 1)
                         .execution_options(synchronize_session=False))
        if res.rowcount != 1:
            db.rollback()
            return {"ok": False, "reason": "slot_full"}
        appt = Appointment(ref=new_ref("APT"), slot_id=slot_id, contact_id=contact_id, patient_name=patient_name,
                           idempotency_key=idempotency_key, source=source, is_synthetic=self.synthetic)
        db.add(appt)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()  # the same idempotency key was committed by a concurrent duplicate request
            dup = db.scalar(select(Appointment).where(Appointment.idempotency_key == idempotency_key))
            return {"ok": True, "ref": dup.ref, "duplicate": True} if dup else {"ok": False, "reason": "conflict"}
        db.expire_all()
        if source == "ai" and not self.synthetic:
            try:  # tell the reception team, so a booking made in the chat is never a surprise
                from app.services.common import notify, staff_with
                dep = db.get(AppointmentSlot, slot_id)
                for uid in staff_with(db, "appointments.manage", dep.department_id)[:10]:
                    notify(db, uid, "appointment", "New appointment booked by the AI assistant",
                           f"{patient_name}, {dep.start_at:%d/%m/%Y %H:%M}", link="/appointments", entity_type="appointment", entity_id=appt.ref)
                db.commit()
            except Exception:  # noqa: BLE001 - the booking is done; a notification problem must not undo it
                db.rollback()
        return {"ok": True, "ref": appt.ref}

    def get_appointment(self, ref: str) -> dict | None:
        a = self.db.scalar(select(Appointment).where(Appointment.ref == ref))
        return appointment_dict(a) if a else None

    def get_patient_appointments(self, contact_id: str) -> list[dict]:
        rows = self.db.scalars(
            select(Appointment).join(AppointmentSlot).where(
                Appointment.contact_id == contact_id, Appointment.status == "booked",
                AppointmentSlot.start_at >= local_now()).order_by(AppointmentSlot.start_at)).all()
        return [appointment_dict(a) for a in rows]

    def cancel_appointment(self, ref: str, contact_id: str | None) -> dict:
        db = self.db
        a = db.scalar(select(Appointment).where(Appointment.ref == ref))
        if not a or a.status != "booked" or (contact_id is not None and a.contact_id != contact_id):
            return {"ok": False, "reason": "not_found"}
        appointment_id, old_slot_id = a.id, a.slot_id
        db.commit()
        changed = db.execute(update(Appointment).where(
            Appointment.id == appointment_id, Appointment.status == "booked", Appointment.slot_id == old_slot_id
        ).values(status="cancelled", cancelled_at=utcnow()).execution_options(synchronize_session=False))
        if changed.rowcount != 1:
            db.rollback()
            return {"ok": False, "reason": "not_found"}
        db.execute(update(AppointmentSlot).where(AppointmentSlot.id == old_slot_id, AppointmentSlot.booked_count > 0)
                   .values(booked_count=AppointmentSlot.booked_count - 1).execution_options(synchronize_session=False))
        db.commit()
        db.expire_all()
        return {"ok": True}

    def reschedule_appointment(self, ref: str, contact_id: str | None, new_slot_id: str) -> dict:
        db = self.db
        a = db.scalar(select(Appointment).where(Appointment.ref == ref))
        if not a or a.status != "booked" or (contact_id is not None and a.contact_id != contact_id):
            return {"ok": False, "reason": "not_found"}
        if a.slot_id == new_slot_id:
            return {"ok": True}
        if db.get(AppointmentSlot, new_slot_id) is None:
            return {"ok": False, "reason": "unknown_slot"}
        appointment_id, old_slot_id = a.id, a.slot_id
        db.commit()
        # Serialize competing moves and cancellations before changing either capacity.
        changed = db.execute(update(Appointment).where(
            Appointment.id == appointment_id, Appointment.status == "booked", Appointment.slot_id == old_slot_id
        ).values(slot_id=new_slot_id).execution_options(synchronize_session=False))
        if changed.rowcount != 1:
            db.rollback()
            return {"ok": False, "reason": "not_found"}
        # Reserve the new place first; if that fails nothing has changed.
        res = db.execute(update(AppointmentSlot)
                         .where(AppointmentSlot.id == new_slot_id, AppointmentSlot.booked_count < AppointmentSlot.capacity)
                         .values(booked_count=AppointmentSlot.booked_count + 1).execution_options(synchronize_session=False))
        if res.rowcount != 1:
            db.rollback()
            return {"ok": False, "reason": "slot_full"}
        db.execute(update(AppointmentSlot).where(AppointmentSlot.id == old_slot_id, AppointmentSlot.booked_count > 0)
                   .values(booked_count=AppointmentSlot.booked_count - 1).execution_options(synchronize_session=False))
        db.commit()  # all three changes succeed or fail together
        db.expire_all()
        return {"ok": True}

    def create_complaint(self, contact_id: str, conversation_id: str, description: str) -> dict:
        hours = int(get_setting(self.db, "complaint_sla_hours") or 72)
        t = Ticket(ref=new_ref("TCK"), kind="complaint", contact_id=contact_id, conversation_id=conversation_id,
                   description=description, due_at=utcnow() + timedelta(hours=hours), is_synthetic=self.synthetic,
                   history=[{"at": utcnow().isoformat(), "status": "open", "by": "AI assistant"}])
        self.db.add(t)
        self.db.flush()
        if not self.synthetic:
            from app.services import workflows
            workflows.emit(self.db, "complaint.opened", {"contact_id": contact_id, "conversation_id": conversation_id, "kind": "complaint"}, t.id)
        self.db.commit()
        return {"ref": t.ref}


    def get_optical_orders(self, contact_id: str) -> list[dict]:
        """The glasses ordered under this phone number, newest first. Only the first name of who they are for, and the status."""
        from app.db.models import OpticalOrder
        rows = self.db.scalars(select(OpticalOrder).where(OpticalOrder.contact_id == contact_id, OpticalOrder.status.in_(("received", "in_lab", "ready")))
                               .order_by(OpticalOrder.created_at.desc()).limit(5)).all()
        return [{"ref": o.ref, "for": (o.patient_name or "").split()[0] if o.patient_name else "", "full_name": o.patient_name, "status": o.status,
                 "expected_on": o.expected_on.isoformat() if o.expected_on else None} for o in rows]

    def create_admission_inquiry(self, contact_id: str, conversation_id: str, patient_name: str, procedure: str, period: str) -> dict:
        """A surgery or admission question for the admissions team to answer. It is a ticket; the AI promises nothing beyond a call back."""
        hours = int(get_setting(self.db, "complaint_sla_hours") or 72)
        text = f"[Surgery / admission inquiry] Patient: {patient_name}. Procedure asked about: {procedure}." + (f" Preferred period: {period}." if period else "")
        t = Ticket(ref=new_ref("TCK"), kind="enquiry", contact_id=contact_id, conversation_id=conversation_id, description=text, priority="high",
                   due_at=utcnow() + timedelta(hours=min(hours, 24)), is_synthetic=self.synthetic,
                   history=[{"at": utcnow().isoformat(), "status": "open", "by": "AI assistant"}])
        self.db.add(t)
        self.db.commit()
        return {"ref": t.ref}


    def get_surgery_status(self, contact_id: str, ehr_number: str, date_of_birth: str, language: str) -> dict:
        """The status of this patient's surgery, only when the EHR number and date of birth both match the registration. Returns ready-to-send text."""
        from app.services import surgery
        res = surgery.lookup(self.db, contact_id, ehr_number, date_of_birth)
        return {"ok": res["ok"], "locked": res["locked"], "text": "\n\n".join(surgery.patient_text(c, language if language in ("en", "fr") else "en") for c in res["cases"])}


class DbIdentity:
    """OTP verification. Demo mode: the code goes to the mock SMS outbox. Other modes: the code is sent through the
    configured HTTP SMS gateway (SMS_API_URL); without one, verification is unavailable and a human takes over.
    Contacts without a real phone number (web chat, playground outside demo) cannot be verified here."""
    MAX_SESSIONS_PER_HOUR = 3

    def __init__(self, db: Session):
        self.db = db

    def start(self, contact_id: str) -> str:
        db = self.db
        contact = db.get(Contact, contact_id)
        settings = get_settings()
        demo = settings.app_mode == "demo"
        if not contact or not contact.phone or contact.phone.startswith("web:"):
            return "unavailable"
        if not demo and (contact.is_synthetic or not settings.sms_api_url or not contact.phone.lstrip("+").isdigit()):
            return "unavailable"
        since = utcnow() - timedelta(hours=1)
        recent = db.scalars(select(IdentitySession).where(IdentitySession.contact_id == contact_id,
                                                          IdentitySession.created_at >= since)).all()
        if len(recent) >= self.MAX_SESSIONS_PER_HOUR:
            return "unavailable"
        for s in recent:
            if s.status == "pending":
                s.status = "expired"
        code, salt = otp.new_code(), otp.new_salt()
        db.add(IdentitySession(contact_id=contact_id, salt=salt, code_hash=otp.hash_code(code, salt),
                               expires_at=utcnow() + otp.OTP_TTL))
        if demo:
            db.add(DemoOutbox(channel="sms (mock)", recipient=contact.phone,
                              body=f"[DEMO] Verification code: {code} (valid 5 minutes)"))
        else:
            from app.channels.voice import HttpSmsSender
            sent = HttpSmsSender(settings.sms_api_url, settings.sms_api_token, settings.sms_field_to, settings.sms_field_text,
                                 settings.sms_sender_id).send_text(contact.phone, f"{settings.hospital_name}: code {code} (5 min)")
            if not sent["ok"]:
                db.rollback()
                return "unavailable"
        db.commit()
        return "sent"

    def check(self, contact_id: str, code: str) -> str:
        db = self.db
        s = db.scalar(select(IdentitySession).where(IdentitySession.contact_id == contact_id, IdentitySession.status == "pending")
                      .order_by(IdentitySession.created_at.desc()))
        if not s:
            return "expired"
        outcome, s.attempts = otp.evaluate_attempt(code_hash=s.code_hash, salt=s.salt, expires_at=s.expires_at,
                                                   attempts=s.attempts, status=s.status, code=code, now=utcnow())
        if outcome == "ok":
            s.status = "verified"
            contact = db.get(Contact, contact_id)
            contact.identity_verified_until = utcnow() + otp.VERIFIED_SESSION_TTL
        elif outcome in ("locked", "expired"):
            s.status = outcome
        db.commit()
        return outcome


# ---------------------------------------------------------------- knowledge
EMBEDDER = HashingEmbedder()


@lru_cache(maxsize=4096)
def _word_vector(text: str) -> list[float]:
    return EMBEDDER.embed(text)


def _meaning_vectors(doc: Document, pieces: list[str]) -> tuple[list, str] | None:
    """Vectors by meaning for a public document, when Voyage is set up and answers."""
    model = voyage.configured()
    if not model or doc.access_level != "public" or not pieces:
        return None
    vectors = model.documents([f"{doc.title}\n{p}" for p in pieces])
    return (vectors, model.name) if vectors else None


def checksum(text: str) -> str:
    return hashlib.sha256(text.strip().encode()).hexdigest()


def index_document(db: Session, doc: Document) -> int:
    """(Re)build chunks and embeddings for a document. Caller commits."""
    doc.chunks.clear()
    db.flush()
    pieces = chunk_text(doc.content)
    meaning = _meaning_vectors(doc, pieces)
    for i, piece in enumerate(pieces):
        vector = meaning[0][i] if meaning else EMBEDDER.embed(f"{doc.title} {piece}")
        doc.chunks.append(DocumentChunk(idx=i, text=piece, embedding=vector))
    doc.embedder = meaning[1] if meaning else EMBEDDER.name
    return len(pieces)


def refresh_search_index(db: Session) -> int:
    """Give published public documents their vectors by meaning (after the Voyage key or model is added or changed)."""
    model, done = voyage.configured(), 0
    if not model:
        return 0
    for doc in db.scalars(select(Document).where(Document.status == "published", Document.access_level == "public", Document.embedder != model.name)).all():
        chunks = list(doc.chunks)
        meaning = _meaning_vectors(doc, [c.text for c in chunks])
        if not meaning:
            continue
        for chunk, vector in zip(chunks, meaning[0]):
            chunk.embedding = vector
        doc.embedder = meaning[1]
        db.commit()
        done += 1
    return done


def load_retriever(db: Session, include_internal: bool = False) -> HybridRetriever:
    """Only PUBLISHED, unexpired documents are ever retrievable. Access level is filtered again at search time."""
    today = local_now().date()
    model = voyage.configured()
    q = (select(DocumentChunk, Document).join(Document, DocumentChunk.document_id == Document.id)
         .where(Document.status == "published"))
    chunks = []
    for chunk, doc in db.execute(q).all():
        if doc.expires_at and doc.expires_at < today:
            continue
        if doc.access_level == "restricted" or (doc.access_level == "internal" and not include_internal):
            continue
        words, meaning = chunk.embedding, None
        if doc.embedder and doc.embedder != EMBEDDER.name:  # stored by meaning: the word vector is worked out here
            words = _word_vector(f"{doc.title} {chunk.text}")
            meaning = chunk.embedding if model and doc.embedder == model.name else None
        chunks.append(Chunk(chunk.id, doc.id, doc.title, chunk.text, doc.language, doc.access_level, words, meaning))
    return HybridRetriever(chunks, EMBEDDER, model)
