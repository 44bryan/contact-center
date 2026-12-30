"""SQLAlchemy 2.0 domain models.

Portable across PostgreSQL (target) and SQLite (zero-setup local development and tests).
Embeddings are stored as JSON and scored in Python, which is fine for a hospital-sized knowledge
base (thousands of chunks). Moving `DocumentChunk.embedding` to a pgvector column is a contained
change inside app/services/knowledge.py — see docs/ARCHITECTURE.md.
"""
from __future__ import annotations

import re
import uuid
from datetime import date, datetime

from sqlalchemy import JSON, Boolean, Date, DateTime, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, synonym

from app.core.security import utcnow


def uid() -> str:
    return uuid.uuid4().hex


class Base(DeclarativeBase):
    pass


def pk() -> Mapped[str]:
    return mapped_column(String(32), primary_key=True, default=uid)


def created() -> Mapped[datetime]:
    return mapped_column(DateTime, default=utcnow, index=True)


class Role(Base):
    __tablename__ = "roles"
    id: Mapped[str] = pk()
    name: Mapped[str] = mapped_column(String(80), unique=True)
    permissions: Mapped[list] = mapped_column(JSON, default=list)
    is_system: Mapped[bool] = mapped_column(Boolean, default=False)


class Department(Base):
    __tablename__ = "departments"
    id: Mapped[str] = pk()
    code: Mapped[str] = mapped_column(String(40), unique=True)
    name_en: Mapped[str] = mapped_column(String(120))
    name_fr: Mapped[str] = mapped_column(String(120))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = pk()
    email: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(160))
    password_hash: Mapped[str] = mapped_column(String(200))
    role_id: Mapped[str] = mapped_column(ForeignKey("roles.id"))
    department_id: Mapped[str | None] = mapped_column(ForeignKey("departments.id"), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    availability: Mapped[str] = mapped_column(String(20), default="offline")  # available|busy|away|offline|in_call
    languages: Mapped[list] = mapped_column(JSON, default=list, server_default="[]")  # empty = any
    skills: Mapped[list] = mapped_column(JSON, default=list, server_default="[]")  # request types, e.g. appointment
    failed_logins: Mapped[int] = mapped_column(Integer, default=0)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    mfa_secret: Mapped[str | None] = mapped_column(Text, nullable=True)  # encrypted, see core/crypto.py
    mfa_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    must_change_password: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")  # after a reset
    auth_version: Mapped[int] = mapped_column(Integer, default=0, server_default="0")  # raised to end every session of this user
    theme: Mapped[str] = mapped_column(String(20), default="", server_default="")  # "" = hospital default
    color_mode: Mapped[str] = mapped_column(String(10), default="", server_default="")  # light|dark|system
    created_at: Mapped[datetime] = created()
    role: Mapped[Role] = relationship(lazy="joined")


class Contact(Base):
    """Patient-engagement contact. This is NOT a clinical record."""
    __tablename__ = "contacts"
    id: Mapped[str] = pk()
    phone: Mapped[str | None] = mapped_column(String(40), unique=True, nullable=True, index=True)
    display_name: Mapped[str] = mapped_column(String(160), default="")
    preferred_language: Mapped[str | None] = mapped_column(String(5), nullable=True)
    consent_status: Mapped[str] = mapped_column(String(20), default="unknown")  # unknown|opted_in|opted_out
    patient_ref: Mapped[str | None] = mapped_column(String(60), nullable=True)
    email: Mapped[str | None] = mapped_column(String(200), nullable=True)
    email_consent: Mapped[str] = mapped_column(String(20), default="unknown", server_default="unknown")  # unknown|opted_in|opted_out
    tags: Mapped[list] = mapped_column(JSON, default=list)
    identity_verified_until: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False)
    preferred_channel: Mapped[str] = mapped_column(String(12), default="", server_default="")  # whatsapp | sms | email | voice | ""
    notes: Mapped[str] = mapped_column(Text, default="", server_default="")  # administrative notes, never clinical
    merged_into_id: Mapped[str | None] = mapped_column(ForeignKey("contacts.id"), nullable=True, index=True)  # set when this record was merged away
    merged_phone: Mapped[str | None] = mapped_column(String(40), nullable=True, index=True)  # the number it had, so new messages find the survivor
    merge_snapshot: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = created()


class ContactPoint(Base):
    """An extra phone number or email address for a patient. The first of each stays on the contact itself; any others live here.
    A phone number can belong to only one patient (checked here and in the application); an email only once per patient."""
    __tablename__ = "contact_points"
    id: Mapped[str] = pk()
    contact_id: Mapped[str] = mapped_column(ForeignKey("contacts.id"), index=True)
    kind: Mapped[str] = mapped_column(String(10))  # phone | email
    value: Mapped[str] = mapped_column(String(200))
    label: Mapped[str] = mapped_column(String(40), default="", server_default="")  # for example "work", "spouse"
    created_at: Mapped[datetime] = created()
    __table_args__ = (
        Index("uq_contact_point_phone", "value", unique=True, sqlite_where=text("kind = 'phone'"), postgresql_where=text("kind = 'phone'")),
        Index("uq_contact_point_email", "contact_id", "value", unique=True, sqlite_where=text("kind = 'email'"), postgresql_where=text("kind = 'email'")),
    )


class Conversation(Base):
    __tablename__ = "conversations"
    id: Mapped[str] = pk()
    contact_id: Mapped[str] = mapped_column(ForeignKey("contacts.id"), index=True)
    channel: Mapped[str] = mapped_column(String(20), index=True)  # whatsapp|webchat|email|sms|voice|playground
    status: Mapped[str] = mapped_column(String(30), default="new", index=True)
    control: Mapped[str] = mapped_column(String(10), default="ai")  # ai | human — exactly one side may reply
    priority: Mapped[str] = mapped_column(String(10), default="normal")
    department_id: Mapped[str | None] = mapped_column(ForeignKey("departments.id"), nullable=True)
    assigned_user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    assigned_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)  # set by routing only
    agent_key: Mapped[str | None] = mapped_column(String(40), nullable=True)
    last_intent: Mapped[str | None] = mapped_column(String(40), nullable=True)
    language: Mapped[str | None] = mapped_column(String(5), nullable=True)
    state: Mapped[dict] = mapped_column(JSON, default=dict)
    tags: Mapped[list] = mapped_column(JSON, default=list)
    unread: Mapped[int] = mapped_column(Integer, default=0)
    is_test: Mapped[bool] = mapped_column(Boolean, default=False)       # playground traffic, excluded from KPIs
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False)  # demo / simulator data
    resolved_by: Mapped[str | None] = mapped_column(String(10), nullable=True)  # ai | human
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_inbound_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow, index=True)
    contact: Mapped[Contact] = relationship(lazy="joined")


class Message(Base):
    __tablename__ = "messages"
    id: Mapped[str] = pk()
    conversation_id: Mapped[str] = mapped_column(ForeignKey("conversations.id"), index=True)
    direction: Mapped[str] = mapped_column(String(10))    # in | out | note
    sender_type: Mapped[str] = mapped_column(String(10))  # contact | ai | agent | system
    sender_user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    body: Mapped[str] = mapped_column(Text)
    external_id: Mapped[str | None] = mapped_column(String(200), nullable=True, index=True)
    delivery_status: Mapped[str] = mapped_column(String(20), default="received")
    meta: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = created()


class WebhookEvent(Base):
    """Idempotency ledger: a provider message id is processed at most once."""
    __tablename__ = "webhook_events"
    __table_args__ = (UniqueConstraint("source", "external_id", name="uq_webhook_event"),)
    id: Mapped[str] = pk()
    source: Mapped[str] = mapped_column(String(30))
    external_id: Mapped[str] = mapped_column(String(200))
    received_at: Mapped[datetime] = created()


class AIAgent(Base):
    __tablename__ = "ai_agents"
    id: Mapped[str] = pk()
    key: Mapped[str] = mapped_column(String(40), unique=True)
    name: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(Text, default="")
    system_instructions: Mapped[str] = mapped_column(Text, default="")
    tools: Mapped[list] = mapped_column(JSON, default=list)
    channels: Mapped[list] = mapped_column(JSON, default=list)
    languages: Mapped[list] = mapped_column(JSON, default=lambda: ["en", "fr"])
    model: Mapped[str] = mapped_column(String(120), default="")
    temperature: Mapped[float] = mapped_column(Float, default=0.2)
    max_tokens: Mapped[int] = mapped_column(Integer, default=400)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    prompt_version: Mapped[int] = mapped_column(Integer, default=1)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class PromptVersion(Base):
    __tablename__ = "prompt_versions"
    id: Mapped[str] = pk()
    agent_id: Mapped[str] = mapped_column(ForeignKey("ai_agents.id"), index=True)
    version: Mapped[int] = mapped_column(Integer)
    instructions: Mapped[str] = mapped_column(Text)
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = created()


class AIProviderConfig(Base):
    """Non-secret provider settings. The API key is read from the environment variable named in `secret_env`."""
    __tablename__ = "ai_providers"
    id: Mapped[str] = pk()
    name: Mapped[str] = mapped_column(String(80), unique=True)
    kind: Mapped[str] = mapped_column(String(30))
    model: Mapped[str] = mapped_column(String(160), default="")
    base_url: Mapped[str] = mapped_column(String(300), default="")
    region: Mapped[str] = mapped_column(String(60), default="")
    extra: Mapped[dict] = mapped_column(JSON, default=dict)
    secret_env: Mapped[str] = mapped_column(String(80), default="")
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
    usd_per_million_input: Mapped[float] = mapped_column(Float, default=0.0)
    usd_per_million_output: Mapped[float] = mapped_column(Float, default=0.0)
    last_health: Mapped[dict] = mapped_column(JSON, default=dict)


class Document(Base):
    __tablename__ = "documents"
    id: Mapped[str] = pk()
    title: Mapped[str] = mapped_column(String(200))
    category: Mapped[str] = mapped_column(String(80), default="Frequently asked questions", index=True)
    language: Mapped[str] = mapped_column(String(5), default="en")
    access_level: Mapped[str] = mapped_column(String(15), default="public")  # public | internal | restricted
    status: Mapped[str] = mapped_column(String(15), default="draft", index=True)  # draft|under_review|approved|published|archived
    version: Mapped[int] = mapped_column(Integer, default=1)
    content: Mapped[str] = mapped_column(Text)
    source_filename: Mapped[str | None] = mapped_column(String(200), nullable=True)
    checksum: Mapped[str] = mapped_column(String(64), index=True)
    embedder: Mapped[str] = mapped_column(String(60), default="")
    is_sample: Mapped[bool] = mapped_column(Boolean, default=False)
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    approved_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    expires_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)
    chunks: Mapped[list["DocumentChunk"]] = relationship(cascade="all, delete-orphan", back_populates="document")


class DocumentChunk(Base):
    __tablename__ = "document_chunks"
    id: Mapped[str] = pk()
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"), index=True)
    idx: Mapped[int] = mapped_column(Integer)
    text: Mapped[str] = mapped_column(Text)
    embedding: Mapped[list] = mapped_column(JSON, default=list)
    document: Mapped[Document] = relationship(back_populates="chunks")


class HospitalService(Base):
    __tablename__ = "hospital_services"
    id: Mapped[str] = pk()
    department_id: Mapped[str] = mapped_column(ForeignKey("departments.id"), index=True)
    name_en: Mapped[str] = mapped_column(String(160))
    name_fr: Mapped[str] = mapped_column(String(160))
    kind: Mapped[str] = mapped_column(String(30), default="consultation")
    is_available: Mapped[bool] = mapped_column(Boolean, default=True)
    department: Mapped[Department] = relationship(lazy="joined")
    prices: Mapped[list["ServicePrice"]] = relationship(cascade="all, delete-orphan", back_populates="service")


class ServicePrice(Base):
    __tablename__ = "service_prices"
    id: Mapped[str] = pk()
    service_id: Mapped[str] = mapped_column(ForeignKey("hospital_services.id"), index=True)
    category: Mapped[str] = mapped_column(String(40), default="Standard")
    amount_xaf: Mapped[int | None] = mapped_column(Integer, nullable=True)
    price_type: Mapped[str] = mapped_column(String(15), default="fixed")  # fixed | estimate | assessment
    status: Mapped[str] = mapped_column(String(15), default="draft")      # draft | approved | retired
    effective_from: Mapped[date] = mapped_column(Date, default=lambda: utcnow().date())
    is_illustrative: Mapped[bool] = mapped_column(Boolean, default=False)
    approved_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    service: Mapped[HospitalService] = relationship(back_populates="prices")


class AppointmentSlot(Base):
    __tablename__ = "appointment_slots"
    __table_args__ = (UniqueConstraint("department_id", "specialist", "start_at", name="uq_slot"),)
    id: Mapped[str] = pk()
    department_id: Mapped[str] = mapped_column(ForeignKey("departments.id"), index=True)
    specialist: Mapped[str] = mapped_column(String(120), default="")
    start_at: Mapped[datetime] = mapped_column(DateTime, index=True)  # hospital local time (Africa/Douala)
    category: Mapped[str] = mapped_column(String(40), default="Standard")
    capacity: Mapped[int] = mapped_column(Integer, default=1)
    booked_count: Mapped[int] = mapped_column(Integer, default=0)
    department: Mapped[Department] = relationship(lazy="joined")


class Appointment(Base):
    __tablename__ = "appointments"
    id: Mapped[str] = pk()
    ref: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    slot_id: Mapped[str] = mapped_column(ForeignKey("appointment_slots.id"), index=True)
    contact_id: Mapped[str] = mapped_column(ForeignKey("contacts.id"), index=True)
    patient_name: Mapped[str] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(15), default="booked", index=True)  # booked|cancelled|completed|no_show
    idempotency_key: Mapped[str] = mapped_column(String(140), unique=True)
    source: Mapped[str] = mapped_column(String(10), default="ai")  # ai | agent
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = created()
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    slot: Mapped[AppointmentSlot] = relationship(lazy="joined")
    contact: Mapped[Contact] = relationship(lazy="joined")


class Ticket(Base):
    __tablename__ = "tickets"
    id: Mapped[str] = pk()
    ref: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    kind: Mapped[str] = mapped_column(String(15), default="complaint")  # complaint | enquiry
    contact_id: Mapped[str | None] = mapped_column(ForeignKey("contacts.id"), nullable=True)
    conversation_id: Mapped[str | None] = mapped_column(ForeignKey("conversations.id"), nullable=True)
    department_id: Mapped[str | None] = mapped_column(ForeignKey("departments.id"), nullable=True)
    assigned_user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    priority: Mapped[str] = mapped_column(String(10), default="normal")
    status: Mapped[str] = mapped_column(String(15), default="open", index=True)  # open|in_progress|resolved|closed
    description: Mapped[str] = mapped_column(Text)
    resolution: Mapped[str] = mapped_column(Text, default="")
    history: Mapped[list] = mapped_column(JSON, default=list)
    due_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class Escalation(Base):
    __tablename__ = "escalations"
    id: Mapped[str] = pk()
    conversation_id: Mapped[str] = mapped_column(ForeignKey("conversations.id"), index=True)
    reason: Mapped[str] = mapped_column(String(60))
    priority: Mapped[str] = mapped_column(String(10), default="normal")
    status: Mapped[str] = mapped_column(String(10), default="open", index=True)  # open | claimed | closed
    claimed_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = created()


class AIUsageRecord(Base):
    __tablename__ = "ai_usage_records"
    id: Mapped[str] = pk()
    conversation_id: Mapped[str | None] = mapped_column(ForeignKey("conversations.id"), nullable=True, index=True)
    provider: Mapped[str] = mapped_column(String(30))
    model: Mapped[str] = mapped_column(String(160))
    input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0)
    est_cost_usd: Mapped[float] = mapped_column(Float, default=0.0)  # ESTIMATE from configured unit prices, not a bill
    is_test: Mapped[bool] = mapped_column(Boolean, default=False)
    task: Mapped[str] = mapped_column(String(20), default="chatbot", index=True)  # which AI job made the call
    created_at: Mapped[datetime] = created()


class AIFeedback(Base):
    """What a member of staff thought of one AI reply."""
    __tablename__ = "ai_feedback"
    __table_args__ = (UniqueConstraint("message_id", "user_id", name="uq_ai_feedback"),)
    id: Mapped[str] = pk()
    message_id: Mapped[str] = mapped_column(ForeignKey("messages.id"), index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    verdict: Mapped[str] = mapped_column(String(10))  # good | wrong | unsafe
    note: Mapped[str] = mapped_column(String(500), default="")
    created_at: Mapped[datetime] = created()


class AIToolExecution(Base):
    __tablename__ = "ai_tool_executions"
    id: Mapped[str] = pk()
    conversation_id: Mapped[str | None] = mapped_column(ForeignKey("conversations.id"), nullable=True, index=True)
    tool: Mapped[str] = mapped_column(String(60))
    args: Mapped[dict] = mapped_column(JSON, default=dict)
    ok: Mapped[bool] = mapped_column(Boolean, default=False)
    error: Mapped[str | None] = mapped_column(String(300), nullable=True)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = created()


class IdentitySession(Base):
    __tablename__ = "identity_sessions"
    id: Mapped[str] = pk()
    contact_id: Mapped[str] = mapped_column(ForeignKey("contacts.id"), index=True)
    salt: Mapped[str] = mapped_column(String(32))
    code_hash: Mapped[str] = mapped_column(String(64))
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(10), default="pending")  # pending|verified|locked|expired
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    created_at: Mapped[datetime] = created()


class DemoOutbox(Base):
    """DEMO MODE ONLY: shows what the mock SMS adapter 'sent' (e.g. one-time codes). Never written in production."""
    __tablename__ = "demo_outbox"
    id: Mapped[str] = pk()
    channel: Mapped[str] = mapped_column(String(20))
    recipient: Mapped[str] = mapped_column(String(60))
    body: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = created()


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[str] = pk()
    user_id: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)
    actor: Mapped[str] = mapped_column(String(200), default="system")
    action: Mapped[str] = mapped_column(String(80), index=True)
    entity: Mapped[str] = mapped_column(String(60), default="")
    entity_id: Mapped[str] = mapped_column(String(64), default="")
    detail: Mapped[dict] = mapped_column(JSON, default=dict)
    ip: Mapped[str] = mapped_column(String(60), default="")
    created_at: Mapped[datetime] = created()


class AppSetting(Base):
    __tablename__ = "app_settings"
    key: Mapped[str] = mapped_column(String(80), primary_key=True)
    value: Mapped[dict] = mapped_column(JSON, default=dict)  # stored as {"v": ...}
    updated_by: Mapped[str | None] = mapped_column(String(32), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class CallRecord(Base):
    __tablename__ = "call_records"
    id: Mapped[str] = pk()
    contact_id: Mapped[str | None] = mapped_column(ForeignKey("contacts.id"), nullable=True, index=True)
    conversation_id: Mapped[str | None] = mapped_column(ForeignKey("conversations.id"), nullable=True)
    phone: Mapped[str] = mapped_column(String(40))
    direction: Mapped[str] = mapped_column(String(10), default="inbound")
    status: Mapped[str] = mapped_column(String(20), default="in_progress", index=True)  # in_progress|completed|transferred
    disposition: Mapped[str] = mapped_column(String(60), default="")
    turns: Mapped[int] = mapped_column(Integer, default=0)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=True)
    started_at: Mapped[datetime] = created()
    ended_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class AutomationRun(Base):
    """One row per automated message; the unique key makes every automation idempotent."""
    __tablename__ = "automation_runs"
    __table_args__ = (UniqueConstraint("kind", "target_ref", name="uq_automation_run"),)
    id: Mapped[str] = pk()
    kind: Mapped[str] = mapped_column(String(40), index=True)
    target_ref: Mapped[str] = mapped_column(String(80))
    contact_id: Mapped[str | None] = mapped_column(ForeignKey("contacts.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(30))  # simulated|sent|failed|skipped_opt_out|needs_template
    detail: Mapped[str] = mapped_column(String(300), default="")
    created_at: Mapped[datetime] = created()


class SurveyResponse(Base):
    __tablename__ = "survey_responses"
    id: Mapped[str] = pk()
    conversation_id: Mapped[str] = mapped_column(ForeignKey("conversations.id"), index=True)
    contact_id: Mapped[str] = mapped_column(ForeignKey("contacts.id"))
    rating: Mapped[int] = mapped_column(Integer)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = created()


class ContactBlock(Base):
    """A blocked contact: nothing is sent to them and what they write is kept quietly in the archive, with no automatic reply or alert."""
    __tablename__ = "contact_blocks"
    id: Mapped[str] = pk()
    contact_id: Mapped[str] = mapped_column(ForeignKey("contacts.id"), unique=True, index=True)
    reason: Mapped[str] = mapped_column(String(300), default="")
    blocked_by: Mapped[str | None] = mapped_column(String(32), nullable=True)
    created_at: Mapped[datetime] = created()


class ConversationPin(Base):
    """A conversation a staff member pinned to the top of their own list (per person, as in WhatsApp)."""
    __tablename__ = "conversation_pins"
    __table_args__ = (UniqueConstraint("conversation_id", "user_id", name="uq_conversation_pin"),)
    id: Mapped[str] = pk()
    conversation_id: Mapped[str] = mapped_column(ForeignKey("conversations.id"), index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    created_at: Mapped[datetime] = created()


class MessageStar(Base):
    """A message a staff member starred to find again (per person)."""
    __tablename__ = "message_stars"
    __table_args__ = (UniqueConstraint("message_id", "user_id", name="uq_message_star"),)
    id: Mapped[str] = pk()
    message_id: Mapped[str] = mapped_column(ForeignKey("messages.id"), index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    created_at: Mapped[datetime] = created()


class OpticalOrder(Base):
    """A pair of glasses (or lenses) ordered at the optical shop, followed until the patient collects it."""
    __tablename__ = "optical_orders"
    id: Mapped[str] = pk()
    ref: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    contact_id: Mapped[str] = mapped_column(ForeignKey("contacts.id"), index=True)  # who to tell: the number on file
    patient_name: Mapped[str] = mapped_column(String(120))  # who the glasses are for (a child, a parent...)
    description: Mapped[str] = mapped_column(String(300), default="")
    status: Mapped[str] = mapped_column(String(15), default="received", index=True)  # received | in_lab | ready | collected | cancelled
    expected_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    ready_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    collected_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    notified_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False)
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class SurgeryCase(Base):
    """Where a patient's surgery stands. Kept up to date by call-centre and admissions staff; the AI only reads it, after the patient is checked.
    Surgery is never booked here or by the AI: this is information for the patient."""
    __tablename__ = "surgery_cases"
    id: Mapped[str] = pk()
    ref: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    ehr_number: Mapped[str] = mapped_column(String(40), index=True)  # as registered; the patient is asked for it
    date_of_birth: Mapped[date] = mapped_column(Date)  # as registered; the second check
    patient_name: Mapped[str] = mapped_column(String(160))
    contact_id: Mapped[str | None] = mapped_column(ForeignKey("contacts.id"), nullable=True, index=True)  # who to inform
    procedure: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(15), default="enquiry", index=True)  # enquiry|assessment|scheduled|admitted|done|followup|cancelled
    scheduled_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)  # hospital local time
    patient_note: Mapped[str] = mapped_column(Text, default="")  # safe to tell the patient: what to bring, fasting, where to go
    staff_note: Mapped[str] = mapped_column(Text, default="")  # never shown to the patient
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False)
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class StatusLookup(Base):
    """Every time someone asked for a status: who, whether the checks passed, and which case was shown. Failed tries lock the chat after three."""
    __tablename__ = "status_lookups"
    id: Mapped[str] = pk()
    contact_id: Mapped[str] = mapped_column(ForeignKey("contacts.id"), index=True)
    ok: Mapped[bool] = mapped_column(Boolean, default=False)
    case_ids: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = created()


class UpdateNotice(Base):
    """A change the patient should be told about (a surgery date or status, glasses ready). Staff review it, then send it from the patient's chat."""
    __tablename__ = "update_notices"
    id: Mapped[str] = pk()
    kind: Mapped[str] = mapped_column(String(12))  # surgery | optical
    entity_id: Mapped[str] = mapped_column(String(32), index=True)
    contact_id: Mapped[str | None] = mapped_column(ForeignKey("contacts.id"), nullable=True, index=True)
    patient_name: Mapped[str] = mapped_column(String(160), default="")
    text_en: Mapped[str] = mapped_column(Text, default="")
    text_fr: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(10), default="pending", index=True)  # pending | sent | dismissed
    decided_by: Mapped[str | None] = mapped_column(String(32), nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = created()


class FeedbackRequest(Base):
    """A patient who was sent a feedback request by a campaign. A 1 to 5 reply within a week is counted as their answer in the Feedback module."""
    __tablename__ = "feedback_requests"
    id: Mapped[str] = pk()
    campaign_id: Mapped[str] = mapped_column(ForeignKey("campaigns.id"), index=True)
    contact_id: Mapped[str] = mapped_column(ForeignKey("contacts.id"), index=True)
    status: Mapped[str] = mapped_column(String(10), default="pending", index=True)  # pending | answered
    rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    answered_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = created()


class MessageOccasion(Base):
    """A planned message to patients: a holiday greeting, an eye-health tip or an awareness day. Staff review the wording, then make a campaign
    from it; the campaign still goes through the usual approval before anything is sent."""
    __tablename__ = "message_occasions"
    id: Mapped[str] = pk()
    occasion_date: Mapped[date] = mapped_column(Date, index=True)
    kind: Mapped[str] = mapped_column(String(12))  # holiday | tip | awareness | custom
    title_en: Mapped[str] = mapped_column(String(160))
    title_fr: Mapped[str] = mapped_column(String(160), default="")
    text_en: Mapped[str] = mapped_column(Text)
    text_fr: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(12), default="planned", index=True)  # planned | campaign | skipped
    campaign_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    created_at: Mapped[datetime] = created()


class VipProfile(Base):
    """A patient who gets personal attention. Visible to staff only, never mentioned to the patient."""
    __tablename__ = "vip_profiles"
    id: Mapped[str] = pk()
    contact_id: Mapped[str] = mapped_column(ForeignKey("contacts.id"), unique=True, index=True)
    coordinator_user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    note: Mapped[str] = mapped_column(String(300), default="")
    created_by: Mapped[str | None] = mapped_column(String(32), nullable=True)
    created_at: Mapped[datetime] = created()


class PatientMemory(Base):
    """What the assistant remembers about a patient so it can talk like a person: how to address them, relatives they ask about, recent topics.
    Administrative only, never clinical. Staff can read and erase it."""
    __tablename__ = "patient_memory"
    id: Mapped[str] = pk()
    contact_id: Mapped[str] = mapped_column(ForeignKey("contacts.id"), unique=True, index=True)
    facts: Mapped[dict] = mapped_column(JSON, default=dict)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class ConversationArchive(Base):
    """A conversation put away from the main inbox. It comes back by itself when the patient writes again (unless blocked)."""
    __tablename__ = "conversation_archives"
    id: Mapped[str] = pk()
    conversation_id: Mapped[str] = mapped_column(ForeignKey("conversations.id"), unique=True, index=True)
    archived_by: Mapped[str | None] = mapped_column(String(32), nullable=True)
    created_at: Mapped[datetime] = created()


class Survey(Base):
    """A questionnaire written by staff. Patients answer on a public page reached by a link, without signing in. Answers are anonymous."""
    __tablename__ = "surveys"
    id: Mapped[str] = pk()
    slug: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(200))
    title_fr: Mapped[str] = mapped_column(String(200), default="")
    intro: Mapped[str] = mapped_column(Text, default="")
    intro_fr: Mapped[str] = mapped_column(Text, default="")
    thanks: Mapped[str] = mapped_column(Text, default="")
    thanks_fr: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(10), default="draft", index=True)  # draft | open | closed
    created_by: Mapped[str | None] = mapped_column(String(32), nullable=True)
    created_at: Mapped[datetime] = created()


class SurveyQuestion(Base):
    __tablename__ = "survey_questions"
    id: Mapped[str] = pk()
    survey_id: Mapped[str] = mapped_column(ForeignKey("surveys.id"), index=True)
    position: Mapped[int] = mapped_column(Integer, default=0)
    kind: Mapped[str] = mapped_column(String(10))  # rating (1-5) | yesno | choice | text
    text: Mapped[str] = mapped_column(String(300))
    text_fr: Mapped[str] = mapped_column(String(300), default="")
    options: Mapped[list] = mapped_column(JSON, default=list)  # choice: [{"en": "...", "fr": "..."}]
    required: Mapped[bool] = mapped_column(Boolean, default=False)


class SurveySubmission(Base):
    __tablename__ = "survey_submissions"
    id: Mapped[str] = pk()
    survey_id: Mapped[str] = mapped_column(ForeignKey("surveys.id"), index=True)
    language: Mapped[str] = mapped_column(String(5), default="en")
    created_at: Mapped[datetime] = created()


class SurveyAnswer(Base):
    __tablename__ = "survey_answers"
    id: Mapped[str] = pk()
    submission_id: Mapped[str] = mapped_column(ForeignKey("survey_submissions.id"), index=True)
    question_id: Mapped[str] = mapped_column(ForeignKey("survey_questions.id"), index=True)
    number: Mapped[int | None] = mapped_column(Integer, nullable=True)  # rating 1-5, yes=1/no=0, or the chosen option's index
    text: Mapped[str] = mapped_column(Text, default="")


class BackupRecord(Base):
    __tablename__ = "backup_records"
    id: Mapped[str] = pk()
    filename: Mapped[str] = mapped_column(String(200))
    size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    sha256: Mapped[str] = mapped_column(String(64), default="")
    status: Mapped[str] = mapped_column(String(20), default="ok")  # ok | verified | failed
    detail: Mapped[str] = mapped_column(String(300), default="")
    created_by: Mapped[str | None] = mapped_column(String(32), nullable=True)
    created_at: Mapped[datetime] = created()


class Notification(Base):
    __tablename__ = "notifications"
    id: Mapped[str] = pk()
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    kind: Mapped[str] = mapped_column(String(40))  # escalation|ticket|appointment|system|mention
    title: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(String(500), default="")
    link: Mapped[str] = mapped_column(String(200), default="")  # frontend route to navigate to
    entity_type: Mapped[str] = mapped_column(String(40), default="")
    entity_id: Mapped[str] = mapped_column(String(64), default="")
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    created_at: Mapped[datetime] = created()


class ConversationTag(Base):
    """Tags applied to conversations for organisation and reporting."""
    __tablename__ = "conversation_tags"
    __table_args__ = (UniqueConstraint("conversation_id", "tag", name="uq_conv_tag"),)
    id: Mapped[str] = pk()
    conversation_id: Mapped[str] = mapped_column(ForeignKey("conversations.id"), index=True)
    tag: Mapped[str] = mapped_column(String(60))
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = created()


# ---------------------------------------------------------------------------
# Marketing & Campaigns
# ---------------------------------------------------------------------------

class Campaign(Base):
    __tablename__ = "campaigns"
    id: Mapped[str] = pk()
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    campaign_type: Mapped[str] = mapped_column(String(40))  # whatsapp|email|sms|multi
    status: Mapped[str] = mapped_column(String(30), default="draft", index=True)  # draft|pending_approval|approved|scheduled|running|paused|completed|cancelled|failed
    channel: Mapped[str] = mapped_column(String(20), default="whatsapp")
    audience_filter: Mapped[dict] = mapped_column(JSON, default=dict)  # segmentation criteria
    template_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    content: Mapped[dict] = mapped_column(JSON, default=dict)  # channel-specific content
    schedule_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    total_recipients: Mapped[int] = mapped_column(Integer, default=0)
    sent_count: Mapped[int] = mapped_column(Integer, default=0)
    delivered_count: Mapped[int] = mapped_column(Integer, default=0)
    read_count: Mapped[int] = mapped_column(Integer, default=0)
    failed_count: Mapped[int] = mapped_column(Integer, default=0)
    estimated_cost_usd: Mapped[float] = mapped_column(Float, default=0.0)
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    approved_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    submitted_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    reviewed_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    scheduled_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    last_edited_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)  # last person to change the material content
    approved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    approved_hash: Mapped[str] = mapped_column(String(64), default="")  # fingerprint of the content that was approved
    rejection_comment: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

    @property
    def ref(self) -> str:
        """Short reference derived from the ID. There is no database column for it."""
        return f"CMP-{(self.id or '')[:6].upper()}"

    @ref.setter
    def ref(self, _value: str) -> None:
        """Accepted so that the routes can pass a reference, but not stored."""


class CampaignRecipient(Base):
    __tablename__ = "campaign_recipients"
    __table_args__ = (UniqueConstraint("campaign_id", "contact_id", name="uq_campaign_recipient"),)
    id: Mapped[str] = pk()
    campaign_id: Mapped[str] = mapped_column(ForeignKey("campaigns.id"), index=True)
    contact_id: Mapped[str] = mapped_column(ForeignKey("contacts.id"), index=True)
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending|sent|delivered|read|failed|opted_out
    external_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    error: Mapped[str] = mapped_column(String(300), default="")
    sent_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    read_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = created()
    contact: Mapped["Contact"] = relationship()


class Newsletter(Base):
    __tablename__ = "newsletters"
    id: Mapped[str] = pk()
    name: Mapped[str] = mapped_column(String(200))
    subject: Mapped[str] = mapped_column(String(300), default="")
    subject_fr: Mapped[str] = mapped_column(String(300), default="")
    preheader: Mapped[str] = mapped_column(String(200), default="")
    html_content: Mapped[str] = mapped_column(Text, default="")
    text_content: Mapped[str] = mapped_column(Text, default="")
    template_key: Mapped[str] = mapped_column(String(60), default="blank")
    status: Mapped[str] = mapped_column(String(30), default="draft", index=True)  # draft|review|approved|scheduled|sending|sent|failed
    audience_filter: Mapped[dict] = mapped_column(JSON, default=dict)
    schedule_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    total_recipients: Mapped[int] = mapped_column(Integer, default=0)
    sent_count: Mapped[int] = mapped_column(Integer, default=0)
    bounced_count: Mapped[int] = mapped_column(Integer, default=0)
    opened_count: Mapped[int] = mapped_column(Integer, default=0)
    clicked_count: Mapped[int] = mapped_column(Integer, default=0)
    unsubscribed_count: Mapped[int] = mapped_column(Integer, default=0)
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    approved_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    submitted_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    reviewed_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    scheduled_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    last_edited_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)  # last person to change the material content
    approved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    approved_hash: Mapped[str] = mapped_column(String(64), default="")  # fingerprint of the content that was approved
    rejection_comment: Mapped[str] = mapped_column(Text, default="")
    blocks: Mapped[list] = mapped_column(JSON, default=list)   # the studio's design: header, text, image, button ...
    design: Mapped[dict] = mapped_column(JSON, default=dict)   # brand colours, hospital name, address
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)
    open_count = synonym("opened_count")
    click_count = synonym("clicked_count")

    @property
    def ref(self) -> str:
        """Short reference derived from the ID. There is no database column for it."""
        return f"NWS-{(self.id or '')[:6].upper()}"

    @ref.setter
    def ref(self, _value: str) -> None:
        """Accepted so that the routes can pass a reference, but not stored."""


# ---------------------------------------------------------------------------
# WhatsApp Templates & Broadcasts
# ---------------------------------------------------------------------------

class OutgoingSendClaim(Base):
    __tablename__ = "outgoing_send_claims"
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    payload: Mapped[str] = mapped_column(String(64))
    message_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    created_at: Mapped[datetime] = created()


class WhatsAppTemplate(Base):
    __tablename__ = "whatsapp_templates"
    __table_args__ = (Index("uq_wa_name_language", "name", "language", unique=True),)
    id: Mapped[str] = pk()
    name: Mapped[str] = mapped_column(String(120), index=True)
    language: Mapped[str] = mapped_column(String(10), default="en")
    category: Mapped[str] = mapped_column(String(30), default="MARKETING")
    status: Mapped[str] = mapped_column(String(20), default="PENDING")  # APPROVED|PENDING|REJECTED
    components: Mapped[list] = mapped_column(JSON, default=list)
    external_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = created()
    # Template management (migration 0023). `status` is kept as the older mirror that broadcasts read (APPROVED or not);
    # `origin_status` is the truth: LOCAL_DRAFT | SUBMITTED | APPROVED | REJECTED | PAUSED | DISABLED.
    origin_status: Mapped[str] = mapped_column(String(20), default="LOCAL_DRAFT", server_default="LOCAL_DRAFT", index=True)
    meta_status: Mapped[str | None] = mapped_column(String(40), nullable=True)  # the word Meta last used, unmapped
    rejected_reason: Mapped[str] = mapped_column(Text, default="", server_default="")
    buttons: Mapped[list] = mapped_column(JSON, default=list)
    variable_spec: Mapped[list] = mapped_column(JSON, default=list)  # [{index, name, example}]
    version: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    wording_approved: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")
    wording_approved_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    wording_approved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    seed_key: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    submitted_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    missing_at_meta: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")
    availability_flag: Mapped[str] = mapped_column(String(20), default="", server_default="")  # paused | disabled | missing
    supersedes_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    updated_at: Mapped[datetime | None] = mapped_column(DateTime, default=utcnow, onupdate=utcnow, nullable=True)
    meta_template_id = synonym("external_id")
    synced_at = synonym("last_synced_at")

    def _part(self, kind: str) -> str:
        return next((c.get("text", "") for c in self.components or [] if str(c.get("type", "")).upper() == kind), "")

    @property
    def body_text(self) -> str:
        return self._part("BODY")

    @property
    def header(self) -> str:
        return self._part("HEADER")

    @property
    def footer(self) -> str:
        return self._part("FOOTER")

    @property
    def variables(self) -> list[str]:
        return sorted(set(re.findall(r"\{\{(\w+)\}\}", self.body_text)))


class WhatsAppTemplateVersion(Base):
    """One row per saved edit of a template. A snapshot, never changed afterwards."""
    __tablename__ = "whatsapp_template_versions"
    __table_args__ = (UniqueConstraint("template_id", "version", name="uq_wa_template_version"),)
    id: Mapped[str] = pk()
    template_id: Mapped[str] = mapped_column(ForeignKey("whatsapp_templates.id"), index=True)
    version: Mapped[int] = mapped_column(Integer)
    snapshot: Mapped[dict] = mapped_column(JSON, default=dict)
    state: Mapped[str] = mapped_column(String(20), default="LOCAL_DRAFT")  # origin_status when the snapshot was taken
    note: Mapped[str] = mapped_column(String(300), default="")
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = created()


class WhatsAppBroadcast(Base):
    __tablename__ = "whatsapp_broadcasts"
    id: Mapped[str] = pk()
    name: Mapped[str] = mapped_column(String(200))
    template_id: Mapped[str | None] = mapped_column(ForeignKey("whatsapp_templates.id"), nullable=True)
    variables: Mapped[dict] = mapped_column(JSON, default=dict)
    audience_filter: Mapped[dict] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(30), default="draft", index=True)  # draft|approved|scheduled|sending|sent|failed|cancelled
    schedule_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    total_recipients: Mapped[int] = mapped_column(Integer, default=0)
    sent_count: Mapped[int] = mapped_column(Integer, default=0)
    delivered_count: Mapped[int] = mapped_column(Integer, default=0)
    read_count: Mapped[int] = mapped_column(Integer, default=0)
    failed_count: Mapped[int] = mapped_column(Integer, default=0)
    estimated_cost_usd: Mapped[float] = mapped_column(Float, default=0.0)
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    approved_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    submitted_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    reviewed_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    scheduled_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    last_edited_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)  # last person to change the material content
    approved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    approved_hash: Mapped[str] = mapped_column(String(64), default="")  # fingerprint of the content that was approved
    rejection_comment: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)
    recipient_count = synonym("total_recipients")
    template: Mapped["WhatsAppTemplate | None"] = relationship()

    @property
    def ref(self) -> str:
        """Short reference derived from the ID. There is no database column for it."""
        return f"WBC-{(self.id or '')[:6].upper()}"

    @ref.setter
    def ref(self, _value: str) -> None:
        """Accepted so that the routes can pass a reference, but not stored."""


# ---------------------------------------------------------------------------
# Outreach
# ---------------------------------------------------------------------------

class OutreachEvent(Base):
    __tablename__ = "outreach_events"
    id: Mapped[str] = pk()
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    event_type: Mapped[str] = mapped_column(String(40), default="screening")  # screening|awareness|education|fundraiser
    location: Mapped[str] = mapped_column(String(300), default="")
    region: Mapped[str] = mapped_column(String(100), default="")
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    organizer: Mapped[str] = mapped_column(String(200), default="")
    status: Mapped[str] = mapped_column(String(20), default="planned", index=True)  # planned|active|completed|cancelled
    max_participants: Mapped[int] = mapped_column(Integer, default=0)
    registered_count: Mapped[int] = mapped_column(Integer, default=0)
    attended_count: Mapped[int] = mapped_column(Integer, default=0)
    referred_count: Mapped[int] = mapped_column(Integer, default=0)
    campaign_id: Mapped[str | None] = mapped_column(ForeignKey("campaigns.id"), nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="")
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

    @property
    def ref(self) -> str:
        """Short reference derived from the ID. There is no database column for it."""
        return f"OUT-{(self.id or '')[:6].upper()}"

    @ref.setter
    def ref(self, _value: str) -> None:
        """Accepted so that the routes can pass a reference, but not stored."""


class OutreachParticipant(Base):
    __tablename__ = "outreach_participants"
    __table_args__ = (UniqueConstraint("event_id", "contact_id", name="uq_outreach_participant"),)
    id: Mapped[str] = pk()
    event_id: Mapped[str] = mapped_column(ForeignKey("outreach_events.id"), index=True)
    contact_id: Mapped[str] = mapped_column(ForeignKey("contacts.id"), index=True)
    status: Mapped[str] = mapped_column(String(20), default="registered")  # registered|confirmed|attended|no_show|cancelled
    referred: Mapped[bool] = mapped_column(Boolean, default=False)
    referral_notes: Mapped[str] = mapped_column(String(300), default="")
    registered_via: Mapped[str] = mapped_column(String(20), default="staff")  # staff|whatsapp|website|qrcode
    created_at: Mapped[datetime] = created()
    notes = synonym("referral_notes")
    registered_at = synonym("created_at")
    contact: Mapped["Contact"] = relationship()


# ---------------------------------------------------------------------------
# Agent Productivity
# ---------------------------------------------------------------------------

class SavedReply(Base):
    __tablename__ = "saved_replies"
    id: Mapped[str] = pk()
    title: Mapped[str] = mapped_column(String(120))
    body_en: Mapped[str] = mapped_column(Text, default="")
    body_fr: Mapped[str] = mapped_column(Text, default="")
    category: Mapped[str] = mapped_column(String(60), default="general")
    scope: Mapped[str] = mapped_column(String(20), default="personal")  # personal|department|organization
    department_id: Mapped[str | None] = mapped_column(ForeignKey("departments.id"), nullable=True)
    owner_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    usage_count: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class SLAPolicy(Base):
    __tablename__ = "sla_policies"
    id: Mapped[str] = pk()
    name: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(String(300), default="")
    priority: Mapped[str] = mapped_column(String(10), default="normal")
    department_id: Mapped[str | None] = mapped_column(ForeignKey("departments.id"), nullable=True)
    first_response_minutes: Mapped[int] = mapped_column(Integer, default=30)
    resolution_minutes: Mapped[int] = mapped_column(Integer, default=1440)
    business_hours_only: Mapped[bool] = mapped_column(Boolean, default=True)
    business_start: Mapped[str] = mapped_column(String(5), default="07:00")
    business_end: Mapped[str] = mapped_column(String(5), default="18:00")
    business_days: Mapped[list] = mapped_column(JSON, default=lambda: [1,2,3,4,5])  # Mon=1..Sun=7
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = created()


# ---------------------------------------------------------------------------
# Sentiment & Quality
# ---------------------------------------------------------------------------

class SentimentResult(Base):
    __tablename__ = "sentiment_results"
    id: Mapped[str] = pk()
    conversation_id: Mapped[str | None] = mapped_column(ForeignKey("conversations.id"), nullable=True, index=True)
    message_id: Mapped[str | None] = mapped_column(ForeignKey("messages.id"), nullable=True, index=True)
    scope: Mapped[str] = mapped_column(String(20), default="message")  # message|conversation
    sentiment: Mapped[str] = mapped_column(String(20), index=True)  # positive|negative|neutral|mixed|uncertain
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    intensity: Mapped[float] = mapped_column(Float, default=0.0)
    topics: Mapped[list] = mapped_column(JSON, default=list)
    model_id: Mapped[str] = mapped_column(String(80), default="")
    model_version: Mapped[str] = mapped_column(String(40), default="")
    human_correction: Mapped[str | None] = mapped_column(String(20), nullable=True)  # null=not reviewed
    corrected_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    corrected_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = created()


class Referral(Base):
    __tablename__ = "referrals"
    id: Mapped[str] = pk()
    ref: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    contact_id: Mapped[str] = mapped_column(ForeignKey("contacts.id"), index=True)
    referrer_name: Mapped[str] = mapped_column(String(200))
    referrer_type: Mapped[str] = mapped_column(String(40), default="doctor")  # doctor|clinic|hospital|community_org|insurance|other
    referrer_organization: Mapped[str] = mapped_column(String(200), default="")
    referrer_phone: Mapped[str] = mapped_column(String(40), default="")
    referrer_email: Mapped[str] = mapped_column(String(200), default="")
    reason: Mapped[str] = mapped_column(Text, default="")
    department_id: Mapped[str | None] = mapped_column(ForeignKey("departments.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="received", index=True)  # received|contacted|booked|completed|lost
    appointment_id: Mapped[str | None] = mapped_column(ForeignKey("appointments.id"), nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="")
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)
    department: Mapped["Department | None"] = relationship()
    is_synthetic = False  # no column: nothing marks a referral as synthetic yet


class QAScorecard(Base):
    __tablename__ = "qa_scorecards"
    id: Mapped[str] = pk()
    conversation_id: Mapped[str | None] = mapped_column(ForeignKey("conversations.id"), nullable=True, index=True)
    call_id: Mapped[str | None] = mapped_column(ForeignKey("call_records.id"), nullable=True)
    agent_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    reviewer_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    scores: Mapped[dict] = mapped_column(JSON, default=dict)  # {professionalism:4, accuracy:5, ...}
    overall_score: Mapped[float] = mapped_column(Float, default=0.0)
    max_score: Mapped[float] = mapped_column(Float, default=50.0)
    coaching_notes: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(20), default="draft")  # draft|submitted|reviewed|approved
    ai_assisted: Mapped[bool] = mapped_column(Boolean, default=False)
    reviewed_by: Mapped[str | None] = mapped_column(String(32), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    approved_by: Mapped[str | None] = mapped_column(String(32), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


# ---------------------------------------------------------------------------
# Workflow Automation
# ---------------------------------------------------------------------------

class WorkflowDefinition(Base):
    __tablename__ = "workflow_definitions"
    id: Mapped[str] = pk()
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    trigger_type: Mapped[str] = mapped_column(String(40))  # event|schedule|webhook|manual
    trigger_config: Mapped[dict] = mapped_column(JSON, default=dict)
    nodes: Mapped[list] = mapped_column(JSON, default=list)  # visual node graph
    edges: Mapped[list] = mapped_column(JSON, default=list)  # connections between nodes
    status: Mapped[str] = mapped_column(String(20), default="draft", index=True)  # draft|published|paused|archived
    version: Mapped[int] = mapped_column(Integer, default=1)          # the draft's revision number
    published_version: Mapped[int | None] = mapped_column(Integer, nullable=True)  # the snapshot that runs
    total_runs: Mapped[int] = mapped_column(Integer, default=0)
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    last_edited_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class WorkflowVersion(Base):
    """What was published, kept as it was. Runs use a published version, never the draft being edited."""
    __tablename__ = "workflow_versions"
    __table_args__ = (UniqueConstraint("workflow_id", "number", name="uq_workflow_version"),)
    id: Mapped[str] = pk()
    workflow_id: Mapped[str] = mapped_column(ForeignKey("workflow_definitions.id"), index=True)
    number: Mapped[int] = mapped_column(Integer)
    trigger_type: Mapped[str] = mapped_column(String(40))
    trigger_config: Mapped[dict] = mapped_column(JSON, default=dict)
    nodes: Mapped[list] = mapped_column(JSON, default=list)
    edges: Mapped[list] = mapped_column(JSON, default=list)
    note: Mapped[str] = mapped_column(String(300), default="")
    published_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = created()


class WorkflowRun(Base):
    __tablename__ = "workflow_runs"
    __table_args__ = (UniqueConstraint("workflow_id", "dedupe_key", name="uq_workflow_run_once"),)
    id: Mapped[str] = pk()
    workflow_id: Mapped[str] = mapped_column(ForeignKey("workflow_definitions.id"), index=True)
    status: Mapped[str] = mapped_column(String(20), default="running", index=True)  # running|waiting|awaiting_approval|completed|failed|cancelled|rejected
    trigger_data: Mapped[dict] = mapped_column(JSON, default=dict)
    execution_log: Mapped[list] = mapped_column(JSON, default=list)  # step-by-step log
    error: Mapped[str] = mapped_column(String(500), default="")
    version: Mapped[int] = mapped_column(Integer, default=1)
    dedupe_key: Mapped[str | None] = mapped_column(String(200), nullable=True)  # the same event never starts the same workflow twice
    state: Mapped[dict] = mapped_column(JSON, default=dict)  # where it is: next node, context, who must approve
    resume_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, index=True)
    is_test: Mapped[bool] = mapped_column(Boolean, default=False)
    started_at: Mapped[datetime] = created()
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class Shift(Base):
    """A planned period of work. Times are hospital local time, like appointment slots."""
    __tablename__ = "shifts"
    id: Mapped[str] = pk()
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    start_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    end_at: Mapped[datetime] = mapped_column(DateTime)
    department_id: Mapped[str | None] = mapped_column(ForeignKey("departments.id"), nullable=True)  # the queue they cover; empty = any
    breaks: Mapped[list] = mapped_column(JSON, default=list)  # [{"start_at": iso, "end_at": iso}]
    note: Mapped[str] = mapped_column(String(200), default="")
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = created()


class Leave(Base):
    __tablename__ = "leaves"
    id: Mapped[str] = pk()
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    start_date: Mapped[date] = mapped_column(Date, index=True)
    end_date: Mapped[date] = mapped_column(Date)
    kind: Mapped[str] = mapped_column(String(12), default="annual")  # annual|sick|training|other
    status: Mapped[str] = mapped_column(String(12), default="requested", index=True)  # requested|approved|rejected|cancelled
    note: Mapped[str] = mapped_column(String(300), default="")
    decided_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = created()


class Holiday(Base):
    __tablename__ = "holidays"
    id: Mapped[str] = pk()
    day: Mapped[date] = mapped_column(Date, unique=True)
    name: Mapped[str] = mapped_column(String(120))
    closed: Mapped[bool] = mapped_column(Boolean, default=True)  # closed: the hospital is not open and only urgent cases are handed out
    created_at: Mapped[datetime] = created()


class RetentionPolicy(Base):
    """How long one kind of administrative record is kept. Nothing is ever disposed of under a policy that is not approved."""
    __tablename__ = "retention_policies"
    id: Mapped[str] = pk()
    category: Mapped[str] = mapped_column(String(30), index=True)
    name: Mapped[str] = mapped_column(String(160))
    retention_days: Mapped[int] = mapped_column(Integer)
    basis: Mapped[str] = mapped_column(Text)  # the hospital rule or legal obligation this period comes from
    status: Mapped[str] = mapped_column(String(10), default="draft", index=True)  # draft | approved | retired
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    approved_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = created()


class RetentionHold(Base):
    """While a hold is active nothing about its subject is disposed of or anonymised."""
    __tablename__ = "retention_holds"
    id: Mapped[str] = pk()
    scope: Mapped[str] = mapped_column(String(12))  # contact | conversation
    subject_id: Mapped[str] = mapped_column(String(32), index=True)
    reason: Mapped[str] = mapped_column(String(300))
    active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    placed_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    released_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    released_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = created()


class DataRequest(Base):
    """A patient's request to see, correct or remove what this system holds about them."""
    __tablename__ = "data_requests"
    id: Mapped[str] = pk()
    ref: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    kind: Mapped[str] = mapped_column(String(12))  # access | correction | deletion
    contact_id: Mapped[str] = mapped_column(ForeignKey("contacts.id"), index=True)
    status: Mapped[str] = mapped_column(String(12), default="received", index=True)  # received | verified | approved | rejected | completed | blocked
    requester_note: Mapped[str] = mapped_column(Text, default="")
    correction: Mapped[dict] = mapped_column(JSON, default=dict)  # the fields to change, for a correction
    identity_method: Mapped[str] = mapped_column(String(60), default="")
    identity_checked_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    identity_checked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    due_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, index=True)
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    decided_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    decision_note: Mapped[str] = mapped_column(Text, default="")
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    result: Mapped[dict] = mapped_column(JSON, default=dict)  # counts only, never the personal data itself
    created_at: Mapped[datetime] = created()


class DisposalRun(Base):
    """One controlled clean-up under an approved policy: previewed, approved by a second person, then carried out."""
    __tablename__ = "disposal_runs"
    id: Mapped[str] = pk()
    policy_id: Mapped[str] = mapped_column(ForeignKey("retention_policies.id"), index=True)
    status: Mapped[str] = mapped_column(String(10), default="previewed", index=True)  # previewed | approved | executed | cancelled
    preview: Mapped[dict] = mapped_column(JSON, default=dict)
    result: Mapped[dict] = mapped_column(JSON, default=dict)
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    approved_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    executed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = created()


Index("ix_messages_conv_created", Message.conversation_id, Message.created_at)


class Delivery(Base):
    """One bulk message to one person. See services/outbound.py."""
    __tablename__ = "deliveries"
    __table_args__ = (UniqueConstraint("kind", "target_id", "contact_id", name="uq_delivery"),)
    id: Mapped[str] = pk()
    kind: Mapped[str] = mapped_column(String(12))  # campaign|newsletter|broadcast
    target_id: Mapped[str] = mapped_column(String(32), index=True)
    contact_id: Mapped[str] = mapped_column(ForeignKey("contacts.id"), index=True)
    channel: Mapped[str] = mapped_column(String(12))
    status: Mapped[str] = mapped_column(String(12), default="pending", index=True)  # pending|sending|simulated|sent|failed|skipped
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    next_attempt_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    error: Mapped[str] = mapped_column(String(300), default="")
    external_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    receipt: Mapped[str] = mapped_column(String(12), default="", server_default="")  # ""|delivered|read
    sent_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = created()
    contact: Mapped["Contact"] = relationship()


class WaitingEntry(Base):
    """A patient who wants an earlier or any appointment in a department."""
    __tablename__ = "waiting_list"
    id: Mapped[str] = pk()
    department_id: Mapped[str] = mapped_column(ForeignKey("departments.id"), index=True)
    contact_id: Mapped[str] = mapped_column(ForeignKey("contacts.id"), index=True)
    patient_name: Mapped[str] = mapped_column(String(120))
    note: Mapped[str] = mapped_column(String(300), default="")
    status: Mapped[str] = mapped_column(String(12), default="waiting", index=True)  # waiting|booked|removed
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = created()
    department: Mapped["Department"] = relationship(lazy="joined")
    contact: Mapped["Contact"] = relationship(lazy="joined")


class EmailTemplate(Base):
    __tablename__ = "email_templates"
    id: Mapped[str] = pk()
    name: Mapped[str] = mapped_column(String(120), unique=True)
    subject: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(Text)
    subject_fr: Mapped[str] = mapped_column(String(200), default="")
    body_fr: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = created()


class EmailSignature(Base):
    __tablename__ = "email_signatures"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), primary_key=True)
    body: Mapped[str] = mapped_column(String(1000), default="")


class EmailMessage(Base):
    """One email, written by staff or received. Exactly what was submitted or received is kept."""
    __tablename__ = "email_messages"
    id: Mapped[str] = pk()
    thread_id: Mapped[str | None] = mapped_column(ForeignKey("email_threads.id"), index=True, nullable=True)
    direction: Mapped[str] = mapped_column(String(3), default="out", server_default="out")  # out | in
    contact_id: Mapped[str | None] = mapped_column(ForeignKey("contacts.id"), index=True, nullable=True)
    from_address: Mapped[str] = mapped_column(String(200), default="", server_default="")
    address: Mapped[str] = mapped_column(String(200))  # the main recipient
    cc: Mapped[list] = mapped_column(JSON, default=list, server_default="[]")
    bcc: Mapped[list] = mapped_column(JSON, default=list, server_default="[]")
    subject: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(12), index=True)  # draft|scheduled|sending|simulated|sent|failed|bounced|received
    error: Mapped[str] = mapped_column(String(300), default="")
    message_id: Mapped[str] = mapped_column(String(300), default="", server_default="", index=True)
    in_reply_to: Mapped[str] = mapped_column(String(300), default="", server_default="")
    schedule_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    sent_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    idempotency_key: Mapped[str] = mapped_column(String(64), unique=True)
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), index=True, nullable=True)
    created_at: Mapped[datetime] = created()
    contact: Mapped["Contact | None"] = relationship(lazy="joined")


class Mailbox(Base):
    __tablename__ = "mailboxes"
    id: Mapped[str] = pk()
    name: Mapped[str] = mapped_column(String(120), unique=True)
    address: Mapped[str] = mapped_column(String(200), unique=True)
    department_id: Mapped[str | None] = mapped_column(ForeignKey("departments.id"), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = created()


class EmailThread(Base):
    __tablename__ = "email_threads"
    id: Mapped[str] = pk()
    mailbox_id: Mapped[str | None] = mapped_column(ForeignKey("mailboxes.id"), index=True, nullable=True)
    contact_id: Mapped[str | None] = mapped_column(ForeignKey("contacts.id"), index=True, nullable=True)
    subject: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(8), default="open", index=True)  # open | closed
    assigned_user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), index=True, nullable=True)
    category: Mapped[str] = mapped_column(String(60), default="")
    tags: Mapped[list] = mapped_column(JSON, default=list)
    unread: Mapped[bool] = mapped_column(Boolean, default=False)
    last_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True)
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = created()
    contact: Mapped["Contact | None"] = relationship(lazy="joined")


class MessageMedia(Base):
    """An image, document or voice note on a conversation message. The file lives under UPLOAD_DIR/media."""
    __tablename__ = "message_media"
    id: Mapped[str] = pk()
    message_id: Mapped[str] = mapped_column(ForeignKey("messages.id"), index=True)
    kind: Mapped[str] = mapped_column(String(10))  # image | document | audio
    filename: Mapped[str] = mapped_column(String(160))
    content_type: Mapped[str] = mapped_column(String(100))
    size: Mapped[int] = mapped_column(Integer)
    sha256: Mapped[str] = mapped_column(String(64), default="")
    duration_ms: Mapped[int] = mapped_column(Integer, default=0)
    waveform: Mapped[list] = mapped_column(JSON, default=list)
    transcript: Mapped[str] = mapped_column(Text, default="")
    transcript_status: Mapped[str] = mapped_column(String(12), default="none")  # none | pending | done | unavailable | failed | manual
    external_media_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = created()


class EmailAttachment(Base):
    """The file itself is kept under UPLOAD_DIR/email, outside the database backup."""
    __tablename__ = "email_attachments"
    id: Mapped[str] = pk()
    message_id: Mapped[str] = mapped_column(ForeignKey("email_messages.id"), index=True)
    filename: Mapped[str] = mapped_column(String(160))
    content_type: Mapped[str] = mapped_column(String(100))
    size: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = created()


class FollowUpTask(Base):
    """Something a person must do for a patient: call back, chase, collect an order. Administrative, never clinical."""
    __tablename__ = "follow_up_tasks"
    id: Mapped[str] = pk()
    title: Mapped[str] = mapped_column(String(160))
    detail: Mapped[str] = mapped_column(Text, default="")
    kind: Mapped[str] = mapped_column(String(20), default="follow_up")  # callback|follow_up|appointment|missed_appointment|optical_order|complaint|other
    status: Mapped[str] = mapped_column(String(12), default="open", index=True)  # open | done | cancelled
    priority: Mapped[str] = mapped_column(String(10), default="normal")
    due_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, index=True)
    remind_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    reminded_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    escalated_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    recurrence: Mapped[str] = mapped_column(String(10), default="none")  # none | daily | weekly | monthly
    recur_until: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    parent_id: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)
    assigned_user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    department_id: Mapped[str | None] = mapped_column(ForeignKey("departments.id"), nullable=True)
    contact_id: Mapped[str | None] = mapped_column(ForeignKey("contacts.id"), nullable=True, index=True)
    conversation_id: Mapped[str | None] = mapped_column(ForeignKey("conversations.id"), nullable=True, index=True)
    appointment_id: Mapped[str | None] = mapped_column(ForeignKey("appointments.id"), nullable=True, unique=True)  # one automatic task per missed visit
    ticket_id: Mapped[str | None] = mapped_column(ForeignKey("tickets.id"), nullable=True)
    outcome: Mapped[str] = mapped_column(Text, default="")
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    completed_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    history: Mapped[list] = mapped_column(JSON, default=list)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class NewsletterTemplate(Base):
    """A newsletter layout the hospital saved for reuse. The built-in ones live in code."""
    __tablename__ = "newsletter_templates"
    id: Mapped[str] = pk()
    name: Mapped[str] = mapped_column(String(120), unique=True)
    description: Mapped[str] = mapped_column(String(300), default="")
    blocks: Mapped[list] = mapped_column(JSON, default=list)
    design: Mapped[dict] = mapped_column(JSON, default=dict)
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = created()


class EmailSuppression(Base):
    """An address that must not receive bulk email: unsubscribed, bounced, complained or blocked by staff."""
    __tablename__ = "email_suppressions"
    id: Mapped[str] = pk()
    email: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    reason: Mapped[str] = mapped_column(String(20))  # unsubscribed | bounced | complaint | manual
    source: Mapped[str] = mapped_column(String(120), default="")
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = created()


class SandboxEmail(Base):
    """A test email kept inside the application. Nothing here was delivered to anyone."""
    __tablename__ = "sandbox_emails"
    id: Mapped[str] = pk()
    recipient: Mapped[str] = mapped_column(String(200))
    subject: Mapped[str] = mapped_column(String(300))
    html: Mapped[str] = mapped_column(Text)
    text: Mapped[str] = mapped_column(Text)
    newsletter_id: Mapped[str | None] = mapped_column(ForeignKey("newsletters.id"), nullable=True, index=True)
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = created()


class ConversationSummary(Base):
    """A saved summary of one conversation. Every change is a new version; the latest one is current.

    `sections` holds the structured parts. Nothing here is verified clinical information: it is a working note for staff.
    """
    __tablename__ = "conversation_summaries"
    __table_args__ = (UniqueConstraint("conversation_id", "version", name="uq_summary_version"),)
    id: Mapped[str] = pk()
    conversation_id: Mapped[str] = mapped_column(ForeignKey("conversations.id"), index=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    trigger: Mapped[str] = mapped_column(String(12), default="manual")  # handover | closing | manual | regenerated | edited
    generated_by: Mapped[str] = mapped_column(String(10), default="rules")  # rules | ai | staff
    provider: Mapped[str] = mapped_column(String(40), default="")
    model: Mapped[str] = mapped_column(String(80), default="")
    sections: Mapped[dict] = mapped_column(JSON, default=dict)
    narrative: Mapped[str] = mapped_column(Text, default="")  # a model's short text, when one was used
    message_count: Mapped[int] = mapped_column(Integer, default=0)  # messages the summary was built from
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class CostEntry(Base):
    """A cost someone typed in: either what a supplier billed (an invoice) or an estimate. Never mixed up: `kind` says which."""
    __tablename__ = "cost_entries"
    id: Mapped[str] = pk()
    category: Mapped[str] = mapped_column(String(16), index=True)  # ai | whatsapp | email | sms | telephony | infrastructure | other
    period: Mapped[str] = mapped_column(String(7), index=True)  # YYYY-MM
    kind: Mapped[str] = mapped_column(String(8))  # billed | estimate
    amount: Mapped[float] = mapped_column(Float)
    currency: Mapped[str] = mapped_column(String(3), default="USD")  # USD | XAF
    reference: Mapped[str] = mapped_column(String(80), default="")  # an invoice number, or what the estimate is based on
    note: Mapped[str] = mapped_column(String(300), default="")
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = created()


class ApprovalEvent(Base):
    """Every step of a bulk message's approval: who did what, to which version of the content, with what comment. Never edited or deleted."""
    __tablename__ = "approval_events"
    id: Mapped[str] = pk()
    entity_type: Mapped[str] = mapped_column(String(20), index=True)  # campaign|newsletter|broadcast|workflow
    entity_id: Mapped[str] = mapped_column(String(32), index=True)
    action: Mapped[str] = mapped_column(String(30))  # submit|review|approve|reject|schedule|invalidate|cancel|publish
    actor_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    comment: Mapped[str] = mapped_column(Text, default="")
    content_hash: Mapped[str] = mapped_column(String(64), default="")
    from_status: Mapped[str] = mapped_column(String(30), default="")
    to_status: Mapped[str] = mapped_column(String(30), default="")
    created_at: Mapped[datetime] = created()


class AuthSession(Base):
    """One sign-in on one device. The access token carries `sid` and every request checks this row, so a session can be ended
    at once and the answer is the same in every API process and in the worker (the database is the shared truth)."""
    __tablename__ = "sessions"
    id: Mapped[str] = mapped_column(String(48), primary_key=True)  # random; this is the `sid` claim
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)  # idle timeout counts from here
    expires_at: Mapped[datetime] = mapped_column(DateTime)  # absolute end, whatever the activity
    ip: Mapped[str] = mapped_column(String(64), default="")
    user_agent: Mapped[str] = mapped_column(String(200), default="")
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, index=True)
    revoked_by: Mapped[str | None] = mapped_column(String(32), nullable=True)  # user id, or null when the system did it
    revoke_reason: Mapped[str] = mapped_column(String(60), default="")
    mfa_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    auth_version: Mapped[int] = mapped_column(Integer, default=0)  # snapshot of users.auth_version at sign-in
    refresh_hash: Mapped[str] = mapped_column(String(64), default="")  # sha256 of the current refresh token
    prev_refresh_hash: Mapped[str] = mapped_column(String(64), default="")  # the one before; presenting it again means theft
    refresh_rotated_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class LoginAttempt(Base):
    """A failed sign-in, kept in the database so limits survive restarts and are shared by every process.
    kind is `ip` or `account`; key is a hash, so no email address is stored here."""
    __tablename__ = "login_attempts"
    id: Mapped[str] = pk()
    kind: Mapped[str] = mapped_column(String(8))
    key: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    __table_args__ = (Index("ix_login_attempts_kind_key_created", "kind", "key", "created_at"),)


class WsTicket(Base):
    """A 30-second, single-use pass to open the live-feed socket. Only its hash is stored."""
    __tablename__ = "ws_tickets"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)  # sha256 of the ticket
    session_id: Mapped[str] = mapped_column(String(48), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    used_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class VoiceSession(Base):
    """Links a provider's call id to our CallRecord, and remembers the last turn so a repeated request is answered the same way."""
    __tablename__ = "voice_sessions"
    id: Mapped[str] = pk()
    provider: Mapped[str] = mapped_column(String(20))
    call_sid: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    call_id: Mapped[str] = mapped_column(ForeignKey("call_records.id"), index=True)
    silences: Mapped[int] = mapped_column(Integer, default=0)
    last_key: Mapped[str] = mapped_column(String(64), default="")
    last_reply: Mapped[str] = mapped_column(Text, default="")
    last_language: Mapped[str] = mapped_column(String(2), default="en")
    last_action: Mapped[str] = mapped_column(String(10), default="listen")
    created_at: Mapped[datetime] = created()
