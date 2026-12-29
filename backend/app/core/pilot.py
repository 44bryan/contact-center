"""Controlled pilot mode. Set by the person who deploys (environment), not from a screen, so a stolen administrator login cannot switch it off.

PILOT_MODE=true                  every real send is limited to the recipients listed below; anyone else is recorded as simulated
PILOT_ALLOWED_PHONES=+2376...,   test phones (WhatsApp, SMS, one-time codes), comma separated
PILOT_ALLOWED_EMAILS=a@b.c,      test mailboxes
PILOT_BANNER=text                shown on every screen so nobody mistakes the pilot for production

The limit is applied twice: when a bulk message chooses how to send (outbound.transmit) and again in the lowest layer that talks to a provider
(WhatsApp, SMS, e-mail senders), so no route can reach a real person who is not on the list.
"""
from __future__ import annotations

import os
import re


def enabled() -> bool:
    return os.getenv("PILOT_MODE", "").strip().lower() in ("1", "true", "yes", "on")


def _list(name: str) -> set[str]:
    return {x.strip().lower() for x in os.getenv(name, "").split(",") if x.strip()}


def _digits(phone: str) -> str:
    return re.sub(r"\D", "", phone or "")


def phone_ok(phone: str) -> bool:
    return not enabled() or _digits(phone) in {_digits(p) for p in _list("PILOT_ALLOWED_PHONES")} - {""}


def ai_test_phone(phone: str) -> bool:
    """A phone on PILOT_AI_TEST_PHONES: staff test phones whose chats get the full AI assistant even in controlled mode.
    Everyone else is still handled as the controlled mode says (a person answers). Set by whoever deploys, never from a screen."""
    listed = {_digits(p) for p in _list("PILOT_AI_TEST_PHONES")} - {""}
    return bool(listed) and _digits(phone) in listed


def email_ok(email: str) -> bool:
    return not enabled() or (email or "").strip().lower() in _list("PILOT_ALLOWED_EMAILS")


def recipient_ok(channel: str, contact) -> bool:
    return email_ok(contact.email) if channel == "email" else phone_ok(contact.phone)


def blocked(kind: str, recipient: str) -> dict | None:
    """A send result for a recipient the pilot does not allow, or None when the send may go ahead."""
    ok = email_ok(recipient) if kind == "email" else phone_ok(recipient)
    return None if ok else {"ok": False, "external_id": None, "status": "failed", "error": "Blocked by pilot mode: this recipient is not on the test list"}


def status() -> dict:
    on = enabled()
    return {"enabled": on, "banner": os.getenv("PILOT_BANNER", "PILOT: synthetic records and test recipients only. Nothing here reaches real patients.") if on else "",
            "test_phones": len(_list("PILOT_ALLOWED_PHONES")) if on else 0, "test_emails": len(_list("PILOT_ALLOWED_EMAILS")) if on else 0}


def controlled():
    from app.core.config import get_settings
    return enabled() or get_settings().app_mode != "demo"


def ai_mode():
    # When PILOT_MODE is explicitly on, default to human review (mode 2).
    # Otherwise let the AI respond freely — the global kill switch (ai_enabled) is the safety net.
    if enabled():
        mode = os.getenv("PILOT_AI_MODE", "2")
        return mode if mode in {"1", "2", "3"} else "1"
    return os.getenv("PILOT_AI_MODE", "demo")


FAQ_QUESTIONS = {
    "what are your opening hours?": "hours_en",
    "quelles sont vos heures d'ouverture ?": "hours_fr",
    "where is the optical shop?": "optical_en",
    "o\u00f9 se trouve la boutique d'optique ?": "optical_fr",
    "how do i request an appointment?": "appointment_en",
    "comment prendre rendez-vous ?": "appointment_fr",
    "what services do you offer?": "services_en",
    "quels services proposez-vous ?": "services_fr",
}


def approved_faq(text):
    import json
    from hashlib import sha256
    raw = os.getenv("PILOT_FAQ_JSON", "")
    if not raw or sha256(raw.encode()).hexdigest() != os.getenv("PILOT_FAQ_SHA256"):
        return None
    key = FAQ_QUESTIONS.get(" ".join(text.casefold().split()))
    if not key:
        return None
    try:
        entries = json.loads(raw)
    except ValueError:
        return None
    answer = entries.get(key) if isinstance(entries, dict) else None
    if isinstance(answer, str) and 0 < len(answer.strip()) <= 500 and not any(c in answer for c in "{}<>"):
        return answer.strip()
