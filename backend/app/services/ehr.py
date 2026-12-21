"""Where appointment and patient data comes from.

`HospitalBackend` (app/ai/tools.py) is the whole contract the assistant can use: named operations, never free SQL.
EHR_CONNECTOR selects the implementation:

- `local` (default): the contact centre's own tables;
- `mock_ehr`: the same data behind a stand-in for a remote records system, to exercise failures. Never in production.

A real records connector implements the same operations and is wrapped in `Guarded`, which retries reads, never
retries writes (a retried booking could book twice) and stops calling a system that keeps failing.
"""
from __future__ import annotations

import time

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.services.hospital import DbHospitalBackend

READS = frozenset({"get_departments", "get_hospital_services", "get_consultation_price", "get_available_appointments",
                   "get_appointment", "get_patient_appointments"})
WRITES = frozenset({"book_appointment", "cancel_appointment", "reschedule_appointment", "create_complaint"})


class EhrUnavailable(RuntimeError):
    pass


class CircuitBreaker:
    def __init__(self, failures: int = 3, reset_after: float = 30.0, clock=time.monotonic):
        self.limit, self.reset_after, self.clock = failures, reset_after, clock
        self.failures, self.opened_at = 0, None

    @property
    def state(self) -> str:
        if self.opened_at is None:
            return "closed"
        return "half_open" if self.clock() - self.opened_at >= self.reset_after else "open"

    def record(self, ok: bool) -> None:
        if ok:
            self.failures, self.opened_at = 0, None
            return
        self.failures += 1
        if self.failures >= self.limit or self.opened_at is not None:
            self.opened_at = self.clock()


class Guarded:
    """Wraps a remote implementation of HospitalBackend. Only the listed operations pass."""

    def __init__(self, backend, breaker: CircuitBreaker, read_attempts: int = 3):
        self.backend, self.breaker, self.read_attempts = backend, breaker, read_attempts

    def __getattr__(self, name: str):
        if name not in READS | WRITES:
            raise AttributeError(name)
        operation = getattr(self.backend, name)

        def call(*args, **kwargs):
            if self.breaker.state == "open":
                raise EhrUnavailable("The records system is not responding")
            for attempt in range(self.read_attempts if name in READS else 1):
                try:
                    result = operation(*args, **kwargs)
                except (ConnectionError, TimeoutError) as exc:
                    error = exc
                    continue
                self.breaker.record(True)
                return result
            self.breaker.record(False)
            raise EhrUnavailable("The records system is not responding") from error

        return call


class MockEhrBackend(DbHospitalBackend):
    """A STAND-IN, not a records system. Set `down` to make every call fail."""

    down = False

    def __getattribute__(self, name: str):
        if name in READS | WRITES and type(self).down:
            def fail(*_args, **_kwargs):
                raise ConnectionError("mock records system is down")
            return fail
        return super().__getattribute__(name)


breaker = CircuitBreaker()


def connector() -> str:
    s = get_settings()
    if s.ehr_connector not in ("local", "mock_ehr"):
        raise RuntimeError("EHR_CONNECTOR must be local or mock_ehr")
    return s.ehr_connector


class PreviewBackend(DbHospitalBackend):
    """For the playground: reads are real, nothing is written."""

    def book_appointment(self, slot_id, contact_id, patient_name, idempotency_key, source="ai"):
        return {"ok": True, "ref": "TEST-NOT-BOOKED"}

    def cancel_appointment(self, ref, contact_id):
        return {"ok": True}

    def reschedule_appointment(self, ref, contact_id, new_slot_id):
        return {"ok": True}

    def create_complaint(self, contact_id, conversation_id, description):
        return {"ref": "TEST-NO-TICKET"}


def hospital_backend(db: Session, synthetic: bool = False, preview: bool = False):
    if preview:
        return PreviewBackend(db, synthetic)
    if connector() == "mock_ehr":
        return Guarded(MockEhrBackend(db, synthetic), breaker)
    return DbHospitalBackend(db, synthetic)
