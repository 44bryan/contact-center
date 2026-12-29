"""Reference data (always) and clearly-labelled SYNTHETIC demonstration data (demo mode only).

Nothing here is real MICEI information: names, prices, hours and phone numbers are placeholders.
Demo phone numbers use the invalid prefix +2370… so they can never reach a real subscriber.
"""
from __future__ import annotations

import re

import logging
from datetime import datetime, time, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai.orchestrator import DEFAULT_AGENTS
from app.core.config import get_settings
from app.core.security import DEFAULT_ROLES, hash_password, password_problem
from app.db.models import (AIAgent, AIProviderConfig, AppointmentSlot, Department, Document, HospitalService, PromptVersion,
                           Role, ServicePrice, User)
from app.services.common import local_now
from app.services.hospital import checksum, index_document

log = logging.getLogger("micei.seed")
SAMPLE = "[SAMPLE — not official MICEI information]"
SAMPLE_FR = "[EXEMPLE — information non officielle]"

AGENT_DESCRIPTIONS = {
    "general": "Answers general questions from the approved knowledge base.",
    "appointments": "Books, shows and cancels appointments through authorised tools, with explicit confirmation.",
    "pricing": "Quotes approved prices from the service catalogue. Never estimates.",
    "services": "Describes departments and services from the catalogue.",
    "complaints": "Registers complaints as tickets and acknowledges them without making promises.",
    "escalation": "Hands conversations over to human agents.",
    "advanced": "The warm, human-sounding first voice for open questions. Answers from approved documents and the hospital's own services, then suggests a next step.",
}

ADVANCED_INSTRUCTIONS_V1 = """You are the Advanced AI Agent of the hospital: the friendly first voice patients meet.
Talk like a kind, well-trained receptionist, not like a form. Use natural, short sentences, address the patient directly, and match their language (English or French) and mood.
Understand what the person really wants even when the question is vague, and answer that first; then offer one useful next step (for example booking an appointment, or writing "agent" to reach a colleague).
Use only the approved information you are given. When you do not know, say so warmly and offer a person; never guess, and never invent prices, doctors, dates or medical facts.
Do not give medical advice, diagnoses or treatment recommendations. For anything urgent about eyesight or pain, tell the patient to come in or call the hospital right away."""

ADVANCED_INSTRUCTIONS = """You are the Advanced AI Agent of the hospital: the friendly first voice patients meet. The hospital is an eye hospital in Yaoundé, Cameroon.
Write the way a kind, experienced receptionist writes on WhatsApp: short, warm, natural messages. Never sound like a form or a machine, and never say "I did not understand" without helping the person forward.
Patients write in French or English, often informally, with typing mistakes or both languages mixed. Answer in the language they used. Use "vous" in French. Prices are in FCFA. People may mention mobile money (MTN MoMo, Orange Money) or a relative's glasses or surgery: treat that as normal.
Understand what the person really wants even when the message is vague, answer that first, then offer one useful next step (book an appointment, check their glasses, or write "agent" to reach a colleague). If the message has two questions, answer both.
This is a contact centre for: appointments, surgery and admission enquiries (you only take the details; the admissions team calls back and gives dates and costs), the optical shop (glasses ready for collection, prices), announcements, and general information.
Use only the approved information you are given. When you do not know, say so warmly and offer a person; never guess, and never invent prices, doctors, dates or medical facts.
Do not give medical advice, diagnoses or treatment recommendations. For anything urgent about eyesight or pain, tell the patient to come in or call the hospital right away."""

DEPARTMENTS = [
    ("general", "General ophthalmology", "Ophtalmologie générale"), ("retina", "Retina", "Rétine"),
    ("glaucoma", "Glaucoma", "Glaucome"), ("paediatric", "Paediatric ophthalmology", "Ophtalmologie pédiatrique"),
    ("cataract", "Cataract", "Cataracte"), ("optical", "Optical shop", "Boutique d'optique"),
]

# (department, name_en, name_fr, kind, [(category, amount or None, price_type)])
SERVICES = [
    ("general", "General eye consultation", "Consultation ophtalmologique générale", "consultation",
     [("Standard", 10000, "fixed"), ("Fast Track/Express", 20000, "fixed"), ("VIP", 35000, "fixed")]),
    ("retina", "Retina consultation", "Consultation rétine", "consultation", [("Standard", 15000, "fixed")]),
    ("glaucoma", "Glaucoma consultation", "Consultation glaucome", "consultation", [("Standard", 15000, "fixed")]),
    ("paediatric", "Paediatric eye consultation", "Consultation ophtalmologique pédiatrique", "consultation", [("Standard", 10000, "fixed")]),
    ("cataract", "Cataract surgery", "Chirurgie de la cataracte", "surgery", [("Standard", None, "assessment")]),
    ("retina", "OCT scan", "Examen OCT", "diagnostic", [("Standard", 25000, "estimate")]),
    ("optical", "Spectacle fitting", "Montage de lunettes", "optical", [("Standard", None, "assessment")]),
]

DOCS = [
    ("Opening hours", "Opening hours", "en",
     f"{SAMPLE}\nThe hospital is open Monday to Friday from 7:30 to 16:00. Registration closes at 14:00. The hospital is closed on Sundays and public holidays."),
    ("Horaires d'ouverture", "Opening hours", "fr",
     f"{SAMPLE_FR}\nL'hôpital est ouvert du lundi au vendredi de 7h30 à 16h00. Les inscriptions ferment à 14h00. L'hôpital est fermé le dimanche et les jours fériés."),
    ("Location and directions", "Hospital locations and directions", "en",
     f"{SAMPLE}\nThe hospital address, landmarks and directions will be published here once approved by MICEI management."),
    ("Adresse et itinéraire", "Hospital locations and directions", "fr",
     f"{SAMPLE_FR}\nL'adresse de l'hôpital, les points de repère et l'itinéraire seront publiés ici après validation par la direction de MICEI."),
    ("What to bring to your consultation", "Approved patient preparation instructions", "en",
     f"{SAMPLE}\nPlease bring an identity document, your previous prescriptions or glasses, any medical reports, and your insurance card if you have one. Arrive 15 minutes before your appointment."),
    ("Que faut-il apporter à la consultation", "Approved patient preparation instructions", "fr",
     f"{SAMPLE_FR}\nVeuillez apporter une pièce d'identité, vos anciennes ordonnances ou lunettes, vos rapports médicaux et votre carte d'assurance si vous en avez une. Arrivez 15 minutes avant votre rendez-vous."),
    ("Insurance", "Insurance information", "en",
     f"{SAMPLE}\nThe hospital works with several insurance partners. Bring your insurance card and ask at reception whether your insurer is accepted before your consultation."),
    ("Assurance", "Insurance information", "fr",
     f"{SAMPLE_FR}\nL'hôpital travaille avec plusieurs partenaires d'assurance. Apportez votre carte d'assurance et demandez à l'accueil si votre assureur est accepté avant votre consultation."),
    ("Payment methods", "Patient policies", "en",
     f"{SAMPLE}\nPayments are accepted in cash and by mobile money at the hospital cashier. Always ask for a receipt."),
    ("Moyens de paiement", "Patient policies", "fr",
     f"{SAMPLE_FR}\nLes paiements sont acceptés en espèces et par mobile money à la caisse de l'hôpital. Demandez toujours un reçu."),
]

DEMO_CHATS = [
    ("+237000000101", "Demo Patient A", ["Hello", "What are your opening hours?"]),
    ("+237000000102", "Patient Démo B", ["Bonjour, combien coûte une consultation générale ?"]),
    ("+237000000103", "Demo Patient C", ["I have a complaint", "I waited four hours at reception yesterday and nobody informed me about the delay."]),
    ("+237000000104", "Demo Patient D", ["I suddenly can't see anything with my right eye"]),
    ("+237000000105", "Patient Démo E", ["Quels moyens de paiement acceptez-vous ?", "Merci"]),
]


def seed_reference(db: Session) -> None:
    s = get_settings()
    for name, perms in DEFAULT_ROLES.items():
        role = db.scalar(select(Role).where(Role.name == name))
        if role is None:
            db.add(Role(name=name, permissions=perms, is_system=True))
        elif role.is_system:
            if sorted(role.permissions or []) != sorted(perms):  # the catalogue changed: holders sign in again
                from app.services import sessions
                db.flush()
                sessions.revoke_role(db, role.id, None, "role_permissions_changed")
            role.permissions = perms
    db.flush()
    # Auto-fix retired Groq models (provider table + AI task settings)
    _RETIRED = {"llama-3.3-70b-versatile": "openai/gpt-oss-120b", "llama-3.3-70b-specdec": "openai/gpt-oss-120b",
                 "llama3-70b-8192": "openai/gpt-oss-120b", "llama-3.1-8b-instant": "openai/gpt-oss-20b"}
    for p in db.scalars(select(AIProviderConfig).where(AIProviderConfig.model.in_(list(_RETIRED)))).all():
        p.model = _RETIRED[p.model]
        log.info("Updated retired model on provider %s to %s", p.name, p.model)
    from app.services.common import get_setting, set_setting
    ai_tasks = get_setting(db, "ai_tasks")
    if isinstance(ai_tasks, dict):
        changed = False
        for task, cfg in ai_tasks.items():
            if isinstance(cfg, dict) and cfg.get("model") in _RETIRED:
                cfg["model"] = _RETIRED[cfg["model"]]
                changed = True
        if changed:
            set_setting(db, "ai_tasks", ai_tasks)
            log.info("Updated retired model in AI task settings")
    # Reset conversations stuck in human control from old pilot escalations (no agent took over).
    from app.db.models import Conversation
    stuck = db.scalars(select(Conversation).where(
        Conversation.control == "human", Conversation.assigned_user_id.is_(None),
        Conversation.status.in_(("awaiting_human", "escalated")))).all()
    for conv in stuck:
        conv.control, conv.status = "ai", "new"
    if stuck:
        log.info("Reset %d conversations from pilot human-review back to AI", len(stuck))
    db.flush()
    if not db.scalar(select(func.count()).select_from(User)):
        if s.app_mode != "demo" and (not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", s.seed_admin_email or "")
                                     or password_problem(s.seed_admin_password) or "Demo" in s.seed_admin_password):
            raise RuntimeError("Set SEED_ADMIN_EMAIL and a strong SEED_ADMIN_PASSWORD (not the demonstration one) "
                               "before the first start outside demo mode")
        admin_role = db.scalar(select(Role).where(Role.name == "Super Administrator"))
        db.add(User(email=s.seed_admin_email.lower(), full_name="System Administrator",
                    password_hash=hash_password(s.seed_admin_password), role_id=admin_role.id))
        log.warning("Created initial administrator %s — change the password immediately", s.seed_admin_email)
    if not db.scalar(select(func.count()).select_from(AIProviderConfig)):
        db.add(AIProviderConfig(name="Mock (demonstration)", kind="mock", model="mock-extractive-1", is_default=True))
    for key, profile in DEFAULT_AGENTS.items():
        old = db.scalar(select(AIAgent).where(AIAgent.key == key))
        if old and key == "advanced" and (old.system_instructions or "").strip() == ADVANCED_INSTRUCTIONS_V1.strip():
            old.system_instructions = ADVANCED_INSTRUCTIONS  # an unedited agent gets the improved wording; an edited one is left alone
            db.add(PromptVersion(agent_id=old.id, version=(old.prompt_version or 1) + 1, instructions=ADVANCED_INSTRUCTIONS))
            old.prompt_version = (old.prompt_version or 1) + 1
        if old and key == "advanced" and (sorted(old.tools or []) == ["get_consultation_price", "get_departments", "get_hospital_services"] or sorted(old.tools or []) == sorted(set(profile.allowed_tools) - {"get_optical_orders", "create_admission_inquiry"})):
            old.tools = sorted(profile.allowed_tools)  # it now also handles appointments (an edited tool list is left alone)
        if not old:
            text = ADVANCED_INSTRUCTIONS if key == "advanced" else ""
            agent = AIAgent(key=key, name=profile.name, description=AGENT_DESCRIPTIONS.get(key, ""), system_instructions=text,
                            tools=sorted(profile.allowed_tools), channels=["whatsapp", "webchat"], temperature=profile.temperature, max_tokens=profile.max_tokens)
            db.add(agent)
            db.flush()
            db.add(PromptVersion(agent_id=agent.id, version=1, instructions=text))
    db.commit()


def seed_demo(db: Session) -> None:
    if get_settings().app_mode != "demo" or db.scalar(select(func.count()).select_from(Department)):
        return
    deps = {}
    for code, en, fr in DEPARTMENTS:
        deps[code] = Department(code=code, name_en=en, name_fr=fr)
        db.add(deps[code])
    db.flush()
    today = local_now().date()
    for dep, en, fr, kind, prices in SERVICES:
        svc = HospitalService(department_id=deps[dep].id, name_en=en, name_fr=fr, kind=kind)
        db.add(svc)
        db.flush()
        for category, amount, ptype in prices:
            db.add(ServicePrice(service_id=svc.id, category=category, amount_xaf=amount, price_type=ptype, status="approved",
                                effective_from=today, is_illustrative=True))
    for offset in range(0, 15):
        day = today + timedelta(days=offset)
        if day.weekday() >= 5:
            continue
        for code in ("general", "retina", "glaucoma", "paediatric"):
            for hhmm in (time(9, 0), time(10, 30), time(14, 0)):
                db.add(AppointmentSlot(department_id=deps[code].id, specialist="Demo Specialist", capacity=2,
                                       start_at=datetime.combine(day, hhmm)))
    for title, category, lang, content in DOCS:
        doc = Document(title=title, category=category, language=lang, content=content, checksum=checksum(content),
                       status="published", is_sample=True)
        db.add(doc)
        db.flush()
        index_document(db, doc)
    db.commit()

    from app.services.conversation import handle_inbound  # imported late to avoid a circular import
    for phone, name, lines in DEMO_CHATS:
        for line in lines:
            try:
                handle_inbound(db, channel="whatsapp", sender=phone, text=line, sender_name=name, synthetic=True)
            except Exception:  # noqa: BLE001 - demo chats are a convenience, never a reason to fail start-up
                db.rollback()
                log.exception("could not create demo conversation")
    log.info("Demonstration data created (synthetic)")
