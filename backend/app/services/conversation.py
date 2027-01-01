"""Conversation management engine: the single entry point for every inbound patient message.

Guarantees:
  * a provider message id is processed once (duplicate webhooks are ignored);
  * exactly one side — AI or a human agent — may reply to a conversation at any time;
  * the global kill switch stops all automated replies while the inbox keeps working;
  * an AI failure never loses the message: it is escalated to staff.
"""
from __future__ import annotations

import logging
import contextvars
import os
from urllib.parse import urlsplit
import re
import threading

from fastapi import HTTPException
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.ai.messages import msg
from app.ai.orchestrator import DEFAULT_AGENTS, AgentProfile, Orchestrator, OrchestratorConfig, TurnContext
from app.ai.providers import ChatMessage, ProviderConfig, build_provider, ProviderError
from app.ai.tools import ToolRegistry
from app.channels.whatsapp import MockWhatsAppSender, WhatsAppCloudSender, within_service_window
from app.core.config import get_settings
from app.core.finops import estimate_llm_cost_usd
from app.core.security import utcnow
from app.core.automation import consent_command
from app.db.models import (FeedbackRequest, AIAgent, AIProviderConfig, AIToolExecution, AIUsageRecord, Contact, Conversation, Escalation,
                           Message, SurveyResponse, User, WebhookEvent)
from datetime import timedelta

from app.services import media
from app.services import memory as memory_svc
from app.services import ai_tasks, summaries, workflows
from app.services.routing import URGENT, auto_assign, is_open
from app.services.ai_control import LimitedProvider
from app.services.common import audit, get_setting, hub, local_now, notify, staff_with
from app.services.ehr import hospital_backend
from app.services.hospital import DbIdentity, load_retriever

log = logging.getLogger("micei.conversation")

# After these escalations the AI keeps answering (staff are notified through the queue);
# every other reason hands the conversation to a human and silences the AI.
NOTIFY_ONLY_REASONS = {"complaint", "clinical_question"}
OPEN_STATUSES = ("new", "ai_handling", "awaiting_patient", "awaiting_human", "assigned", "in_progress", "escalated")


AI_SECRET = re.compile(r"(ANTHROPIC|GROQ|OPENAI|AZURE_OPENAI|GOOGLE|GEMINI|MISTRAL|OLLAMA|AI)_([A-Z0-9_]*_)?(API_)?KEY")
AI_HOSTS = {"api.openai.com", "api.anthropic.com", "api.groq.com", "generativelanguage.googleapis.com", "localhost", "127.0.0.1", "ollama"}


def provider_problem(secret_env: str, base_url: str) -> str:
    """Why this provider configuration is not allowed, or "". Without this, whoever edits providers could name any
    server secret (such as the sign-in key) as the API key and have it sent to a host of their choosing."""
    allowed_names = {x.strip() for x in os.getenv("AI_SECRET_ENV_ALLOW", "").split(",") if x.strip()}
    if secret_env and not (AI_SECRET.fullmatch(secret_env) or secret_env in allowed_names):
        return "The secret name must be an AI provider key, for example OPENAI_API_KEY"
    if base_url:
        url = urlsplit(base_url)
        host = (url.hostname or "").lower()
        extra = {x.strip().lower() for x in os.getenv("AI_ALLOWED_HOSTS", "").split(",") if x.strip()}
        if url.scheme not in ("http", "https") or not (host in AI_HOSTS | extra or host.endswith(".openai.azure.com")):
            return "This address is not an approved AI provider host. IT can add it to AI_ALLOWED_HOSTS."
        if url.scheme == "http" and host not in ("localhost", "127.0.0.1", "ollama"):
            return "Use https for a provider outside this server"
    return ""


def provider_from_row(row: AIProviderConfig | None):
    if row is None:
        return build_provider(ProviderConfig(kind="mock"))
    problem = provider_problem(row.secret_env, row.base_url)
    if problem:
        raise ProviderError(problem)
    return build_provider(ProviderConfig(kind=row.kind, model=row.model, base_url=row.base_url, region=row.region,
                                         extra=row.extra or {}, api_key=os.getenv(row.secret_env, "") if row.secret_env else ""))


def default_provider_row(db: Session) -> AIProviderConfig | None:
    return db.scalar(select(AIProviderConfig).where(AIProviderConfig.is_default.is_(True)))


def build_orchestrator(db: Session, synthetic: bool = False, preview: bool = False, external: bool = False) -> Orchestrator:
    settings = get_settings()
    agents = dict(DEFAULT_AGENTS)
    for a in db.scalars(select(AIAgent)).all():
        agents[a.key] = AgentProfile(a.key, a.name, a.system_instructions or "", set(a.tools or []), a.model or "",
                                     a.temperature, a.max_tokens, a.is_active)
    emergency = get_setting(db, "emergency_message") or {}
    chat_provider = ai_tasks.provider_for(db, "chatbot", allow_external=external)
    cfg = OrchestratorConfig(
        hospital_name=settings.hospital_name,
        default_language=get_setting(db, "default_language") or "en",
        confidence_threshold=float(ai_tasks.config(db, "rag")["min_confidence"] or get_setting(db, "confidence_threshold") or 0.5),
        emergency_patterns=get_setting(db, "emergency_patterns") or None,
        emergency_message={k: v for k, v in emergency.items() if v} or None)
    orch = Orchestrator(LimitedProvider(db, chat_provider), ToolRegistry(hospital_backend(db, synthetic, preview)),
                        load_retriever(db), DbIdentity(db), cfg, agents, today=lambda: local_now().date())
    orch.task_provider = chat_provider  # the provider that answered, for pricing the call
    orch.free = external
    return orch


def _sender(channel: str):
    s = get_settings()
    if channel == "whatsapp" and s.whatsapp_live_enabled:
        return WhatsAppCloudSender(s.whatsapp_access_token, s.whatsapp_phone_number_id, s.whatsapp_graph_version)
    return MockWhatsAppSender()


NATIVE_SHARE: contextvars.ContextVar = contextvars.ContextVar("native_share", default=None)  # a location or contact card being sent as a real WhatsApp message


def deliver(conv: Conversation, body: str) -> dict:
    """Send an outbound message through the conversation's channel. Non-live channels are marked 'simulated'."""
    if conv.is_synthetic or conv.is_test or conv.channel == "playground":
        return {"ok": True, "external_id": None, "status": "simulated"}
    if conv.channel == "webchat":
        return {"ok": True, "external_id": None, "status": "stored"}  # stored; the widget polls for it
    if conv.channel == "voice":
        return {"ok": True, "external_id": None, "status": "simulated"}  # spoken by the (simulated) voice bridge
    if conv.channel == "sms":
        s = get_settings()
        if not s.sms_api_url or s.app_mode == "demo":
            return {"ok": True, "external_id": None, "status": "simulated"}
        from app.channels.voice import HttpSmsSender
        return HttpSmsSender(s.sms_api_url, s.sms_api_token, s.sms_field_to, s.sms_field_text, s.sms_sender_id).send_text(
            conv.contact.phone or "", body)
    try:
        sender, share = _sender(conv.channel), NATIVE_SHARE.get()
        if share and conv.channel == "whatsapp":
            return sender.send_native(conv.contact.phone or "", share, body)
        return sender.send_text(conv.contact.phone or "", body)
    except Exception as exc:  # noqa: BLE001 - delivery problems are recorded on the message, not raised
        log.exception("delivery failed")
        return {"ok": False, "external_id": None, "status": "unknown", "error": "Delivery outcome unknown"}


def _add_out(db: Session, conv: Conversation, body: str, sender_type: str, user: User | None = None, meta: dict | None = None) -> Message:
    result = deliver(conv, body)
    m = Message(conversation_id=conv.id, direction="out", sender_type=sender_type, sender_user_id=user.id if user else None,
                body=body, external_id=result.get("external_id"), delivery_status=result["status"],
                meta={**(meta or {}), **({"delivery_error": result["error"]} if result.get("error") else {})})
    db.add(m)
    conv.updated_at = utcnow()
    return m


def _open_escalation(db: Session, conv: Conversation, reason: str, priority: str) -> None:
    exists = db.scalar(select(Escalation).where(Escalation.conversation_id == conv.id, Escalation.status == "open",
                                                Escalation.reason == reason))
    if not exists:
        db.add(Escalation(conversation_id=conv.id, reason=reason, priority=priority))
        if conv.is_test:
            return
        workflows.emit(db, "handover.requested", workflows.ctx_of(conv, reason=reason), f"{conv.id}:{reason}:{utcnow().timestamp():.0f}")
        chosen = auto_assign(db, conv, priority)
        summaries.auto(db, conv, "handover")
        # The owner, or everyone who can answer. A new conversation has no owner yet, so staff would not be told otherwise.
        # An urgent case that routing just handed to one person is still announced to everyone.
        everyone = not conv.assigned_user_id or (chosen is not None and priority in ("high", "urgent"))
        for uid in staff_with(db, "conversations.reply", conv.department_id) if everyone else [conv.assigned_user_id]:
            notify(db, uid, "escalation", "A patient needs urgent help" if priority in ("high", "urgent") else "A patient needs staff",
                   conv.contact.display_name or conv.contact.phone or "",
                   link=f"/inbox?id={conv.id}", entity_type="conversation", entity_id=conv.id)


def get_or_create_contact(db: Session, sender: str, name: str, synthetic: bool) -> Contact:
    contact = db.scalar(select(Contact).where(Contact.phone == sender))
    if contact is None:  # a number that belonged to a record merged into another finds the surviving one
        old = db.scalar(select(Contact).where(Contact.merged_phone == sender, Contact.merged_into_id.is_not(None)))
        contact = db.get(Contact, old.merged_into_id) if old else None
    if contact is None:  # an extra number of a patient (a second phone, a spouse's number) finds the same patient
        from app.db.models import ContactPoint
        pid = db.scalar(select(ContactPoint.contact_id).where(ContactPoint.kind == "phone", ContactPoint.value.in_({sender, "+" + sender.lstrip("+")})).limit(1))
        contact = db.get(Contact, pid) if pid else None
    if contact is None:
        contact = Contact(phone=sender, display_name=name or "", is_synthetic=synthetic)
        db.add(contact)
        db.flush()
    elif contact.is_synthetic != synthetic:
        raise HTTPException(409, "Use a separate number for simulated conversations")
    elif name and not contact.display_name:
        contact.display_name = name
    return contact


# One patient's messages are answered one after the other. Without this, "Good morning" sent a second after "Hi" is read while the first
# reply is still being sent, and the patient gets the same answer twice. A fixed set of locks: two patients rarely share one, and then only wait.
# This holds within one server process, which is how the system is deployed.
_SENDER_LOCKS = tuple(threading.Lock() for _ in range(64))


def handle_inbound(db: Session, *, channel: str, sender: str, text: str, sender_name: str = "",
                   external_id: str | None = None, **kw) -> dict:
    """The duplicate marker is saved before the message is processed. If processing then fails, the marker is removed again, so the
    provider's retry is handled instead of being dropped as a duplicate (otherwise a database error would lose the patient's message)."""
    try:
        with _SENDER_LOCKS[hash((channel, sender)) % len(_SENDER_LOCKS)]:
            return _handle_inbound(db, channel=channel, sender=sender, text=text, sender_name=sender_name, external_id=external_id, **kw)
    except Exception:
        db.rollback()
        if external_id:
            db.execute(delete(WebhookEvent).where(WebhookEvent.source == channel, WebhookEvent.external_id == external_id))
            db.commit()
        raise


def _handle_inbound(db: Session, *, channel: str, sender: str, text: str, sender_name: str = "",
                   external_id: str | None = None, is_test: bool = False, synthetic: bool = False,
                   files: list[dict] | None = None) -> dict:
    # 1-3. validate source upstream (webhook signature); de-duplicate here
    if external_id:
        db.add(WebhookEvent(source=channel, external_id=external_id))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            return {"duplicate": True}

    # 4. conversation and contact
    contact = get_or_create_contact(db, sender, sender_name, synthetic)
    conv = db.scalar(select(Conversation).where(Conversation.contact_id == contact.id, Conversation.channel == channel,
                                                Conversation.status != "closed").order_by(Conversation.created_at.desc()))
    if conv is None:
        conv = Conversation(contact_id=contact.id, channel=channel, is_test=is_test, is_synthetic=synthetic, state={})
        db.add(conv)
        db.flush()
    previous_resolution = None
    if conv is not None and conv.status == "resolved":  # the patient wrote again: reopen
        conv.assigned_user_id = None
        previous_resolution = (conv.resolved_by, conv.resolved_at)
        keep = {k: v for k, v in (conv.state or {}).items() if k in ("lang", "survey_pending")}
        conv.status, conv.resolved_by, conv.resolved_at, conv.control, conv.state = "new", None, None, "ai", keep
    first_turn = db.scalar(select(Message.id).where(Message.conversation_id == conv.id, Message.direction == "out").limit(1)) is None
    history_rows = db.scalars(select(Message).where(Message.conversation_id == conv.id, Message.direction.in_(("in", "out")))
                              .order_by(Message.created_at.desc()).limit(12)).all()
    history = [ChatMessage("user" if m.direction == "in" else "assistant", m.body) for m in reversed(history_rows)]
    inbound = Message(conversation_id=conv.id, direction="in", sender_type="contact", body=text, external_id=external_id)
    db.add(inbound)
    if files:
        db.flush()
        media.attach_inbound(db, inbound, files)
        text = inbound.body  # the caption or the transcript is what the assistant reads
    conv.last_inbound_at, conv.updated_at, conv.unread = utcnow(), utcnow(), (conv.unread or 0) + 1
    db.commit()
    base = {"conversation_id": conv.id, "duplicate": False}
    from app.services import chat_state
    chat_state.record_poll_vote(db, conv, text, contact.id)
    from app.services import vip as vipsvc
    vipsvc.on_inbound(db, conv, contact)  # a VIP: at least high priority, the coordinator is told
    if re.fullmatch(r"\s*[1-5]\s*", text or "") and db.scalar(select(FeedbackRequest.id).where(FeedbackRequest.contact_id == contact.id, FeedbackRequest.status == "pending",
                                                                                              FeedbackRequest.created_at >= utcnow() - timedelta(days=7))):
        conv.state = {**(conv.state or {}), "survey_pending": True}  # a reply to a feedback request counts as the answer
    if chat_state.on_inbound(db, conv, contact):  # blocked: kept, put away quietly, no reply and no alert
        db.commit()
        return {**base, "handled_by": "blocked", "reply": None}
    db.commit()
    if files and not media.readable(inbound):
        # A file or a voice note the assistant cannot read: a person answers. It is never guessed at.
        conv.control, conv.status = "human", "awaiting_human"
        _open_escalation(db, conv, "media_received", "normal")
        db.commit()
        hub.publish({"type": "conversation.updated", "id": conv.id})
        return {**base, "handled_by": "none", "reply": None, "escalated": True, "escalation_reason": "media_received"}

    # Opt-out / opt-in keywords (STOP / START) are honoured immediately, whoever is in control.
    command = consent_command(text) if channel in ("whatsapp", "sms") else None
    if command:
        lang = conv.language or contact.preferred_language or "en"
        contact.consent_status = "opted_out" if command == "opt_out" else "opted_in"
        reply = msg("opt_out_ack" if command == "opt_out" else "opt_in_ack", lang)
        _add_out(db, conv, reply, "system", meta={"reason": command})
        if conv.status == "new":
            conv.status = "awaiting_patient"
        db.commit()
        hub.publish({"type": "conversation.updated", "id": conv.id})
        return {**base, "handled_by": "system", "reply": reply, "consent": contact.consent_status}

    # A human is in control: never let the AI talk over them.
    if conv.control == "human":
        hub.publish({"type": "conversation.updated", "id": conv.id})
        return {**base, "handled_by": "human", "reply": None}

    from app.core import pilot
    mode = pilot.ai_mode()
    # The Playground and listed staff test phones get the full assistant (text typed by staff for testing). Real patients never do in controlled mode.
    ai_free = bool(is_test or channel == "playground" or pilot.ai_test_phone(contact.phone or ""))
    if mode != "demo" and not ai_free:
        from app.ai.guardrails import screen_input
        screen = screen_input(text)
        reason = "medical_emergency" if screen.emergency else "pilot_human_review"
        priority = "urgent" if screen.emergency else "normal"
        reply = None
        if (mode == "3" and get_setting(db, "ai_enabled") and not files and not (conv.state or {}).get("flow")
                and not (screen.emergency or screen.clinical or screen.injection)):
            reply = pilot.approved_faq(text)
        if reply:
            _add_out(db, conv, reply, "ai", meta={"reason": "approved_faq"})
            conv.status = "awaiting_patient"
        else:
            conv.control, conv.status, conv.priority = "human", "awaiting_human", priority
            _open_escalation(db, conv, reason, priority)
        db.commit()
        hub.publish({"type": "conversation.updated", "id": conv.id})
        return {**base, "handled_by": "ai" if reply else "human", "reply": reply,
                "escalated": not reply, "escalation_reason": None if reply else reason}

    # Global kill switch: keep receiving, stop automated answers.
    if not get_setting(db, "ai_enabled"):
        lang = conv.language or contact.preferred_language or "en"
        conv.control, conv.status = "human", "awaiting_human"
        _open_escalation(db, conv, "ai_disabled", "normal")
        reply = None
        if not (conv.state or {}).get("paused_notice"):
            reply = msg("ai_paused", lang)
            _add_out(db, conv, reply, "system", meta={"reason": "ai_disabled"})
            conv.state = {**(conv.state or {}), "paused_notice": True}
        db.commit()
        hub.publish({"type": "conversation.updated", "id": conv.id})
        return {**base, "handled_by": "none", "reply": reply, "escalated": True, "escalation_reason": "ai_disabled"}

    # 5-15. orchestrate
    verified = bool(contact.identity_verified_until and contact.identity_verified_until > utcnow())
    ctx = TurnContext(conversation_id=conv.id, contact_id=contact.id, text=text, state=dict(conv.state or {}),
                      history=history, preferred_language=conv.language or contact.preferred_language,
                      identity_verified=verified, first_turn=first_turn,
                      names=(contact.display_name or "", sender_name or ""), memory=memory_svc.recall(db, contact.id),
                      may_stay_quiet=channel in ("whatsapp", "sms", "webchat"))
    try:
        orchestrator = build_orchestrator(db, synthetic or is_test, preview=is_test, external=ai_free)
        r = orchestrator.handle(ctx)
    except Exception:  # noqa: BLE001 - never lose a patient message because the AI failed
        log.exception("orchestrator failure")
        db.rollback()
        conv = db.get(Conversation, conv.id)
        conv.control, conv.status, conv.priority = "human", "awaiting_human", "high"
        _open_escalation(db, conv, "ai_error", "high")
        reply = msg("handoff", conv.language or "en")
        _add_out(db, conv, reply, "system", meta={"reason": "ai_error"})
        db.commit()
        hub.publish({"type": "conversation.updated", "id": conv.id})
        return {**base, "handled_by": "none", "reply": reply, "escalated": True, "escalation_reason": "ai_error"}

    # An agent may have taken over while the model was thinking: drop the AI reply.
    db.refresh(conv)
    if conv.control == "human":
        return {**base, "handled_by": "human", "reply": None, "discarded_ai_reply": True}

    if r.silent:  # a second greeting: recorded, nothing sent
        conv.state, conv.status = r.state, "awaiting_patient"
        db.commit()
        hub.publish({"type": "conversation.updated", "id": conv.id})
        return {**base, "handled_by": "ai", "reply": None, "silent": True, "escalated": False}

    # 16-19. deliver, record, update status
    usage = r.usage or {}
    # A long back-and-forth goes to a person. Applied after the reply is worked out, so emergencies are handled as usual.
    most = (get_setting(db, "ai_limits") or {}).get("max_replies_per_conversation")
    if most and not r.escalate and not is_test and db.scalar(select(func.count()).select_from(Message).where(
            Message.conversation_id == conv.id, Message.sender_type == "ai")) >= most:
        r.escalate, r.escalation_reason = True, "reply_limit"
        r.reply = f"{r.reply}\n\n{msg('handoff', r.language)}" if r.reply else msg("handoff", r.language)
    if not r.reply:
        r.reply = msg("handoff", r.language)
    _add_out(db, conv, r.reply, "ai", meta={
        "intent": r.intent, "agent": r.agent, "sources": r.sources, "flags": r.flags, "confidence": r.confidence,
        "provider": usage.get("provider"), "model": usage.get("model"), "steps": r.steps})
    conv.state, conv.language, conv.agent_key, conv.last_intent = r.state, r.language, r.agent, r.intent
    contact.preferred_language = r.language
    workflows.after_inbound(db, conv)
    if r.escalate:
        _open_escalation(db, conv, r.escalation_reason or "unspecified", r.priority)
        if r.priority in ("high", "urgent"):
            conv.priority = r.priority
        if r.escalation_reason not in NOTIFY_ONLY_REASONS:
            conv.control = "human"
            conv.status = "escalated" if r.priority in ("high", "urgent") else "awaiting_human"
            # Not added to urgent cases: their own message must stay short and clear.
            if r.priority not in URGENT and not is_test and not is_open(db) and not conv.state.get("closed_notice"):
                notice = get_setting(db, "out_of_hours_message")
                _add_out(db, conv, notice.get(r.language) or notice["en"], "system", meta={"reason": "out_of_hours"})
                conv.state = {**conv.state, "closed_notice": True}
        else:
            conv.status = "awaiting_patient"
    else:
        conv.status = "awaiting_patient"
    if r.survey_rating:
        for fr in db.scalars(select(FeedbackRequest).where(FeedbackRequest.contact_id == contact.id, FeedbackRequest.status == "pending")):
            fr.status, fr.rating, fr.answered_at = "answered", r.survey_rating, utcnow()
        db.add(SurveyResponse(conversation_id=conv.id, contact_id=contact.id, rating=r.survey_rating, is_synthetic=synthetic))
        if previous_resolution:  # a rating does not reopen a resolved conversation
            conv.status, conv.resolved_by, conv.resolved_at = "resolved", previous_resolution[0], previous_resolution[1]
    if not (synthetic or is_test):
        memory_svc.remember(db, contact, language=r.language, intent=r.intent, names=r.names)
    if r.usage:
        row = getattr(orchestrator, "task_provider", None) and orchestrator.task_provider.used or default_provider_row(db)
        cost = estimate_llm_cost_usd(usage["input_tokens"], usage["output_tokens"],
                                     row.usd_per_million_input if row else 0.0, row.usd_per_million_output if row else 0.0)
        db.add(AIUsageRecord(conversation_id=conv.id, provider=usage["provider"], model=usage["model"],
                             input_tokens=usage["input_tokens"], output_tokens=usage["output_tokens"],
                             latency_ms=usage["latency_ms"], est_cost_usd=cost, is_test=is_test, task="chatbot"))
    for t in r.tool_calls:
        db.add(AIToolExecution(conversation_id=conv.id, tool=t["tool"], args=t.get("args") or {}, ok=bool(t.get("ok")),
                               error=t.get("error"), duration_ms=t.get("duration_ms") or 0))
    db.commit()
    hub.publish({"type": "conversation.updated", "id": conv.id})
    return {**base, "handled_by": "ai", "reply": r.reply, "language": r.language, "intent": r.intent, "agent": r.agent,
            "escalated": r.escalate, "escalation_reason": r.escalation_reason, "priority": r.priority,
            "sources": r.sources, "flags": r.flags, "confidence": r.confidence, "steps": r.steps,
            "tool_calls": r.tool_calls, "usage": r.usage, "control": conv.control, "status": conv.status}


# ---------------------------------------------------------------- human agent actions
def takeover(db: Session, conv: Conversation, user: User) -> None:
    if conv.control == "human" and conv.assigned_user_id not in (None, user.id):
        raise HTTPException(409, "This conversation is already handled by another agent")
    conv.control, conv.assigned_user_id, conv.status = "human", user.id, "in_progress"
    for e in db.scalars(select(Escalation).where(Escalation.conversation_id == conv.id, Escalation.status == "open")).all():
        e.status, e.claimed_by = "claimed", user.id
    db.add(Message(conversation_id=conv.id, direction="note", sender_type="system", body=f"{user.full_name} took over the conversation"))
    audit(db, user, "conversation.takeover", "conversation", conv.id)


def release_to_ai(db: Session, conv: Conversation, user: User) -> None:
    if not get_setting(db, "ai_enabled"):
        raise HTTPException(409, "AI responses are disabled by the global kill switch")
    conv.control, conv.assigned_user_id, conv.status = "ai", None, "ai_handling"
    conv.state = {"lang": (conv.state or {}).get("lang")} if (conv.state or {}).get("lang") else {}
    db.add(Message(conversation_id=conv.id, direction="note", sender_type="system", body=f"{user.full_name} returned the conversation to the AI assistant"))
    audit(db, user, "conversation.release", "conversation", conv.id)


def agent_reply(db: Session, conv: Conversation, user: User, body: str) -> Message:
    if conv.control != "human" or conv.assigned_user_id != user.id:
        raise HTTPException(409, "Take over the conversation before replying (the AI assistant is currently in control)")
    from app.services import chat_state
    chat_state.refuse_if_blocked(db, conv.contact_id)
    from app.services import whatsapp_templates as wat  # the window rule and its error code live with the templates
    refusal = wat.free_text_refusal(conv)
    if refusal:  # `code` lets the Inbox switch to the template flow; the window applies to real contacts even when not live
        raise HTTPException(409, detail=refusal)
    m = _add_out(db, conv, body, "agent", user)
    conv.status, conv.unread = "in_progress", 0
    return m


def resolve(db: Session, conv: Conversation, user: User) -> None:
    conv.status, conv.resolved_by, conv.resolved_at, conv.unread = "resolved", "human", utcnow(), 0
    for e in db.scalars(select(Escalation).where(Escalation.conversation_id == conv.id, Escalation.status != "closed")).all():
        e.status = "closed"
    db.add(Message(conversation_id=conv.id, direction="note", sender_type="system", body=f"Resolved by {user.full_name}"))
    db.flush()
    summaries.auto(db, conv, "closing")
    automation = get_setting(db, "automation") or {}
    if (automation.get("survey_enabled") and conv.channel in ("whatsapp", "webchat", "sms") and not conv.is_test
            and conv.contact.consent_status != "opted_out"
            and (conv.channel != "whatsapp" or not get_settings().whatsapp_live_enabled
                 or within_service_window(conv.last_inbound_at, utcnow()))):
        lang = conv.language or conv.contact.preferred_language or "en"
        _add_out(db, conv, msg("survey_ask", lang, hospital=get_settings().hospital_name), "system", meta={"kind": "survey"})
        conv.state = {"lang": lang, "survey_pending": True}
    audit(db, user, "conversation.resolve", "conversation", conv.id)


def send_notification(db: Session, contact: Contact, body: str, kind: str, template: str = "") -> str:
    """Proactive message (reminder, ticket update) on the contact's WhatsApp thread.

    Returns: simulated | sent | failed | skipped_opt_out | needs_template. Opt-outs are always honoured; in live
    mode a message outside the 24-hour window is only sent through an approved template.
    """
    if contact.consent_status == "opted_out":
        return "skipped_opt_out"
    if not contact.phone or contact.phone.startswith(("web:", "pg:")):
        return "failed"
    conv = db.scalar(select(Conversation).where(Conversation.contact_id == contact.id, Conversation.channel == "whatsapp",
                                                Conversation.status != "closed").order_by(Conversation.created_at.desc()))
    if conv is None:
        conv = Conversation(contact_id=contact.id, channel="whatsapp", is_synthetic=contact.is_synthetic, state={},
                            status="awaiting_patient")
        db.add(conv)
        db.flush()
    s = get_settings()
    if template:
        from app.services import whatsapp_templates as wat
        if wat.blocked_reason(db, template, "fr" if contact.preferred_language == "fr" else "en"):
            return "template_unavailable"  # paused, disabled, missing at Meta or not approved: never sent
    if not contact.is_synthetic and s.whatsapp_live_enabled and not within_service_window(conv.last_inbound_at, utcnow()):
        if not template:
            return "needs_template"
        result = WhatsAppCloudSender(s.whatsapp_access_token, s.whatsapp_phone_number_id, s.whatsapp_graph_version).send_template(
            contact.phone, template, "fr" if (contact.preferred_language == "fr") else "en")
        db.add(Message(conversation_id=conv.id, direction="out", sender_type="system", body=f"[template: {template}] {body}",
                       external_id=result.get("external_id"), delivery_status=result["status"], meta={"kind": kind}))
        return "sent" if result["ok"] else result.get("status", "unknown")
    m = _add_out(db, conv, body, "system", meta={"kind": kind})
    return m.delivery_status if m.delivery_status in ("simulated", "sent", "unknown") else "failed"
