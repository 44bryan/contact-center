"""In-memory hospital backend and identity service used by unit tests (no database, no network)."""
from __future__ import annotations

from datetime import date, datetime, timedelta

from app.ai.textutil import content_tokens
from app.core import identity as otp

DEPARTMENTS = [
    {"code": "general", "name_en": "General ophthalmology", "name_fr": "Ophtalmologie générale"},
    {"code": "retina", "name_en": "Retina", "name_fr": "Rétine"},
    {"code": "glaucoma", "name_en": "Glaucoma", "name_fr": "Glaucome"},
    {"code": "paediatric", "name_en": "Paediatric ophthalmology", "name_fr": "Ophtalmologie pédiatrique"},
]


class InMemoryBackend:
    def __init__(self, today: date):
        self.fail = False
        self.services = [
            {"department": "general", "name_en": "General eye consultation", "name_fr": "Consultation ophtalmologique générale"},
            {"department": "retina", "name_en": "Retina consultation", "name_fr": "Consultation rétine"},
        ]
        self.prices = [
            {"service_en": "General eye consultation", "service_fr": "Consultation ophtalmologique générale",
             "category": "Standard", "amount_xaf": 10000, "price_type": "fixed", "is_illustrative": True},
            {"service_en": "Cataract surgery", "service_fr": "Chirurgie de la cataracte",
             "category": "Standard", "amount_xaf": None, "price_type": "assessment", "is_illustrative": True},
        ]
        self.slots: dict[str, dict] = {}
        for i in range(1, 4):
            start = datetime.combine(today + timedelta(days=i), datetime.min.time()).replace(hour=9)
            self.slots[f"s{i}"] = {"id": f"s{i}", "department": "retina", "start_at": start.isoformat(),
                                   "specialist": "Dr Demo", "category": "Standard", "capacity": 1, "booked": 0}
        self.appointments: dict[str, dict] = {}
        self.complaints: list[dict] = []

    def _check(self):
        if self.fail:
            raise ConnectionError("EHR unreachable")

    def get_departments(self):
        self._check()
        return DEPARTMENTS

    def get_hospital_services(self, department):
        self._check()
        return [s for s in self.services if not department or s["department"] == department]

    def get_consultation_price(self, query):
        self._check()
        q = set(content_tokens(query))
        return [p for p in self.prices if q & set(content_tokens(p["service_en"] + " " + p["service_fr"]))]

    def get_available_appointments(self, department, date_from, days, limit):
        self._check()
        end = date_from + timedelta(days=days)
        out = [s for s in self.slots.values() if s["department"] == department and s["booked"] < s["capacity"]
               and date_from <= datetime.fromisoformat(s["start_at"]).date() < end]
        return sorted(out, key=lambda s: s["start_at"])[:limit]

    def book_appointment(self, slot_id, contact_id, patient_name, idempotency_key):
        self._check()
        for a in self.appointments.values():
            if a["idempotency_key"] == idempotency_key:
                return {"ok": True, "ref": a["ref"], "duplicate": True}
        slot = self.slots.get(slot_id)
        if not slot:
            return {"ok": False, "reason": "unknown_slot"}
        if slot["booked"] >= slot["capacity"]:
            return {"ok": False, "reason": "slot_full"}
        slot["booked"] += 1
        ref = f"APT-{len(self.appointments) + 1:04d}"
        self.appointments[ref] = {"ref": ref, "slot_id": slot_id, "contact_id": contact_id, "patient_name": patient_name,
                                  "status": "booked", "idempotency_key": idempotency_key, **{
                                      k: slot[k] for k in ("start_at", "specialist", "category", "department")}}
        return {"ok": True, "ref": ref}

    def get_appointment(self, ref):
        self._check()
        return self.appointments.get(ref)

    def get_patient_appointments(self, contact_id):
        self._check()
        return [a for a in self.appointments.values() if a["contact_id"] == contact_id]

    def cancel_appointment(self, ref, contact_id):
        self._check()
        a = self.appointments.get(ref)
        if not a or a["contact_id"] != contact_id or a["status"] != "booked":
            return {"ok": False, "reason": "not_found"}
        a["status"] = "cancelled"
        self.slots[a["slot_id"]]["booked"] -= 1
        return {"ok": True}

    def reschedule_appointment(self, ref, contact_id, new_slot_id):
        self._check()
        a = self.appointments.get(ref)
        new = self.slots.get(new_slot_id)
        if not a or a["contact_id"] != contact_id or a["status"] != "booked":
            return {"ok": False, "reason": "not_found"}
        if not new:
            return {"ok": False, "reason": "unknown_slot"}
        if new["booked"] >= new["capacity"]:
            return {"ok": False, "reason": "slot_full"}
        self.slots[a["slot_id"]]["booked"] -= 1
        new["booked"] += 1
        a.update(slot_id=new_slot_id, start_at=new["start_at"], specialist=new["specialist"], category=new["category"])
        return {"ok": True}

    def get_optical_orders(self, contact_id):
        self._check()
        return [o for o in getattr(self, "optical", []) if o["contact_id"] == contact_id]

    def create_admission_inquiry(self, contact_id, conversation_id, patient_name, procedure, period):
        self._check()
        ref = f"TCK-A{len(self.complaints) + 1:03d}"
        self.complaints.append({"ref": ref, "contact_id": contact_id, "description": f"{patient_name} / {procedure} / {period}", "kind": "admission"})
        return {"ref": ref}

    def get_surgery_status(self, contact_id, ehr_number, date_of_birth, language):
        self._check()
        cases = getattr(self, "surgery", {})
        hit = cases.get((ehr_number.strip().upper(), date_of_birth.strip()))
        self.surgery_tries = getattr(self, "surgery_tries", 0) + (0 if hit else 1)
        if not hit and self.surgery_tries >= 3:
            return {"ok": False, "locked": True, "text": ""}
        return {"ok": bool(hit), "locked": False, "text": hit or ""}

    def create_complaint(self, contact_id, conversation_id, description):
        self._check()
        ref = f"TCK-{len(self.complaints) + 1:04d}"
        self.complaints.append({"ref": ref, "contact_id": contact_id, "description": description})
        return {"ref": ref}


class InMemoryIdentity:
    """Stores the last issued code so tests can read it; real delivery is out-of-band."""

    def __init__(self, available: bool = True):
        self.available = available
        self.sessions: dict[str, dict] = {}
        self.last_code: str | None = None

    def start(self, contact_id):
        if not self.available:
            return "unavailable"
        code, salt = otp.new_code(), otp.new_salt()
        self.last_code = code
        self.sessions[contact_id] = {"code_hash": otp.hash_code(code, salt), "salt": salt, "attempts": 0,
                                     "status": "pending", "expires_at": datetime.now() + otp.OTP_TTL}
        return "sent"

    def check(self, contact_id, code):
        s = self.sessions.get(contact_id)
        if not s:
            return "expired"
        outcome, s["attempts"] = otp.evaluate_attempt(code=code, now=datetime.now(), **s)
        if outcome in ("ok", "locked", "expired"):
            s["status"] = {"ok": "verified"}.get(outcome, outcome)
        return outcome
