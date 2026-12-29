"""Authorised hospital tools.

The model never touches a database. Every action goes through a named tool with a typed argument
schema, an allow-list per AI agent, and an execution record for the audit trail.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Protocol

from pydantic import BaseModel, Field, ValidationError


class ToolError(Exception):
    """The tool ran and failed (integration down, unexpected error)."""


class ToolDenied(Exception):
    """The agent is not authorised to use this tool, or the arguments are invalid."""


class HospitalBackend(Protocol):
    """Implemented by the database-backed service (production) and the in-memory backend (tests)."""
    def get_departments(self) -> list[dict]: ...
    def get_hospital_services(self, department: str | None) -> list[dict]: ...
    def get_consultation_price(self, query: str) -> list[dict]: ...
    def get_available_appointments(self, department: str, date_from: date, days: int, limit: int) -> list[dict]: ...
    def book_appointment(self, slot_id: str, contact_id: str, patient_name: str, idempotency_key: str) -> dict: ...
    def get_appointment(self, ref: str) -> dict | None: ...
    def get_patient_appointments(self, contact_id: str) -> list[dict]: ...
    def cancel_appointment(self, ref: str, contact_id: str) -> dict: ...
    def reschedule_appointment(self, ref: str, contact_id: str, new_slot_id: str) -> dict: ...
    def create_complaint(self, contact_id: str, conversation_id: str, description: str) -> dict: ...
    def get_optical_orders(self, contact_id: str) -> list[dict]: ...
    def create_admission_inquiry(self, contact_id: str, conversation_id: str, patient_name: str, procedure: str, period: str) -> dict: ...
    def get_surgery_status(self, contact_id: str, ehr_number: str, date_of_birth: str, language: str) -> dict: ...


class NoArgs(BaseModel):
    pass


class ServicesArgs(BaseModel):
    department: str | None = Field(default=None, max_length=40)


class PriceArgs(BaseModel):
    query: str = Field(min_length=1, max_length=300)


class AvailabilityArgs(BaseModel):
    department: str = Field(min_length=1, max_length=40)
    date_from: date
    days: int = Field(default=7, ge=1, le=31)
    limit: int = Field(default=5, ge=1, le=10)


class BookArgs(BaseModel):
    slot_id: str = Field(min_length=1, max_length=64)
    contact_id: str = Field(min_length=1, max_length=64)
    patient_name: str = Field(min_length=2, max_length=80)
    idempotency_key: str = Field(min_length=8, max_length=140)


class RefArgs(BaseModel):
    ref: str = Field(min_length=3, max_length=40)


class ContactArgs(BaseModel):
    contact_id: str = Field(min_length=1, max_length=64)


class CancelArgs(BaseModel):
    ref: str = Field(min_length=3, max_length=40)
    contact_id: str = Field(min_length=1, max_length=64)


class RescheduleArgs(BaseModel):
    ref: str = Field(min_length=3, max_length=40)
    contact_id: str = Field(min_length=1, max_length=64)
    new_slot_id: str = Field(min_length=1, max_length=64)


class ComplaintArgs(BaseModel):
    contact_id: str = Field(min_length=1, max_length=64)
    conversation_id: str = Field(min_length=1, max_length=64)
    description: str = Field(min_length=5, max_length=4000)


class AdmissionArgs(BaseModel):
    contact_id: str = Field(min_length=1, max_length=64)
    conversation_id: str = Field(min_length=1, max_length=64)
    patient_name: str = Field(min_length=2, max_length=80)
    procedure: str = Field(min_length=2, max_length=200)
    period: str = Field(default="", max_length=120)


class SurgeryStatusArgs(BaseModel):
    contact_id: str = Field(min_length=1, max_length=64)
    ehr_number: str = Field(min_length=1, max_length=60)
    date_of_birth: str = Field(min_length=1, max_length=40)
    language: str = Field(default="en", max_length=5)


TOOL_SCHEMAS: dict[str, type[BaseModel]] = {
    "get_departments": NoArgs,
    "get_hospital_services": ServicesArgs,
    "get_consultation_price": PriceArgs,
    "get_available_appointments": AvailabilityArgs,
    "book_appointment": BookArgs,
    "get_appointment": RefArgs,
    "get_patient_appointments": ContactArgs,
    "cancel_appointment": CancelArgs,
    "reschedule_appointment": RescheduleArgs,
    "create_complaint": ComplaintArgs,
    "get_optical_orders": ContactArgs,
    "create_admission_inquiry": AdmissionArgs,
    "get_surgery_status": SurgeryStatusArgs,
}

# Tools that expose or change a patient's own data: the orchestrator must have a verified identity.
IDENTITY_REQUIRED = {"get_patient_appointments", "cancel_appointment", "reschedule_appointment"}


@dataclass
class ToolRegistry:
    backend: HospitalBackend
    executions: list[dict] = field(default_factory=list)

    def call(self, name: str, args: dict[str, Any], allowed: set[str], *, identity_verified: bool = False) -> Any:
        started = time.monotonic()
        record = {"tool": name, "args": {k: str(v)[:120] for k, v in args.items()}, "ok": False, "error": None}
        self.executions.append(record)
        try:
            schema = TOOL_SCHEMAS.get(name)
            if schema is None:
                raise ToolDenied(f"unknown tool '{name}'")
            if name not in allowed:
                raise ToolDenied(f"agent is not authorised to use '{name}'")
            if name in IDENTITY_REQUIRED and not identity_verified:
                raise ToolDenied(f"'{name}' requires a verified identity")
            try:
                parsed = schema(**args)
            except ValidationError as exc:
                raise ToolDenied(f"invalid arguments for '{name}': {exc.errors()[0]['msg']}") from exc
            try:
                result = getattr(self.backend, name)(**parsed.model_dump())
            except Exception as exc:  # noqa: BLE001 - any backend failure is an integration failure
                raise ToolError(f"{name} failed: {exc}") from exc
            record["ok"] = True
            return result
        except (ToolDenied, ToolError) as exc:
            record["error"] = str(exc)[:300]
            raise
        finally:
            record["duration_ms"] = int((time.monotonic() - started) * 1000)
