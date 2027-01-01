"""Voice channel framework and outbound e-mail / SMS adapters.

VOICE STATUS: the speech interfaces, text-to-speech formatting and a SIMULATED call environment are
implemented and use the same orchestrator as WhatsApp. The live Issabel/Asterisk media bridge is
NOT implemented: the installed Asterisk version must be checked first to choose between ARI
External Media, AudioSocket or AGI (see docs/VOICE.md). Nothing here places or answers real calls.
"""
from __future__ import annotations

import re
import smtplib
import ssl
from email.message import EmailMessage
from typing import Protocol


class SpeechToText(Protocol):
    name: str
    def transcribe(self, audio: bytes, language_hint: str | None = None) -> str: ...


class TextToSpeech(Protocol):
    name: str
    def synthesize(self, text: str, language: str) -> bytes: ...


class MockSpeechToText:
    """Simulator: the 'audio' is the UTF-8 text the tester typed."""
    name = "mock-stt"

    def transcribe(self, audio: bytes, language_hint: str | None = None) -> str:
        return audio.decode("utf-8", errors="replace")


class MockTextToSpeech:
    """Simulator: returns the text that WOULD be spoken, as bytes. No audio is produced."""
    name = "mock-tts"

    def synthesize(self, text: str, language: str) -> bytes:
        return to_speech(text).encode()


def to_speech(text: str) -> str:
    """Rewrite a chat reply so it sounds natural when read aloud (no bullets, symbols or layout)."""
    t = text.replace("•", "").replace("«", "").replace("»", "").replace('"', "")
    t = re.sub(r"\s*—\s*", ", ", t)
    t = re.sub(r"(?m)^\s*(\d{1,2})\.\s+", r"Option \1: ", t)          # numbered choices
    t = re.sub(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b", r"\1/\2", t)        # drop the year when speaking dates
    t = re.sub(r"\((?:write|écrivez)[^)]*\)", "", t)                    # chat-only hints
    t = re.sub(r"\s*\n+\s*", ". ", t)
    t = re.sub(r"\.\s*\.", ".", t)
    t = re.sub(r":\s*\.", ":", t)
    return re.sub(r"\s{2,}", " ", t).strip()


def dtmf_to_text(digits: str) -> str:
    """Keypad input is passed to the orchestrator as the digits themselves (menu choices, one-time codes)."""
    return re.sub(r"[^0-9]", "", digits or "")


# ---------------------------------------------------------------- outbound e-mail and SMS
class SmtpEmailSender:
    """Plain SMTP with STARTTLS. Configure SMTP_HOST / SMTP_PORT / SMTP_USER / SMTP_PASSWORD / SMTP_FROM."""

    def __init__(self, host: str, port: int, user: str, password: str, sender: str):
        if not (host and sender):
            raise ValueError("SMTP host and sender address are required")
        self.host, self.port, self.user, self.password, self.sender = host, port, user, password, sender

    def send(self, to: str, subject: str, body: str, attachment: tuple[str, bytes, str] | None = None, html: str | None = None) -> dict:
        from app.core import pilot
        if (stop := pilot.blocked("email", to)):
            return stop
        msg = EmailMessage()
        msg["From"], msg["To"], msg["Subject"] = self.sender, to, subject
        msg.set_content(body)
        if html:
            msg.add_alternative(html, subtype="html")
        if attachment:
            name, data, mime = attachment
            maintype, _, subtype = mime.partition("/")
            msg.add_attachment(data, maintype=maintype, subtype=subtype or "octet-stream", filename=name)
        try:
            from types import SimpleNamespace

            from app.core.config import get_settings
            from app.services.mail import open_smtp  # one place decides starttls, ssl or (local only) none
            with open_smtp(SimpleNamespace(smtp_host=self.host, smtp_port=self.port, smtp_security=get_settings().smtp_security), 20) as smtp:
                if self.user:
                    smtp.login(self.user, self.password)
                smtp.send_message(msg)
            return {"ok": True, "status": "sent", "external_id": getattr(smtp, "last_id", "") or None}
        except (smtplib.SMTPException, OSError) as exc:
            return {"ok": False, "status": "unknown", "error": "SMTP outcome unknown"}


class HttpSmsSender:
    """Generic HTTP SMS gateway adapter.

    SMS providers differ, so nothing is hard-coded: set SMS_API_URL, SMS_API_TOKEN (sent as a Bearer
    token) and, if your provider uses other field names, SMS_FIELD_TO / SMS_FIELD_TEXT / SMS_SENDER_ID.
    Check your provider's API documentation and adjust this class if it needs a different shape.
    """

    def __init__(self, url: str, token: str, field_to: str = "to", field_text: str = "text", sender_id: str = ""):
        if not url:
            raise ValueError("SMS API URL is required")
        self.url, self.token, self.field_to, self.field_text, self.sender_id = url, token, field_to, field_text, sender_id

    def send_text(self, to: str, body: str) -> dict:
        import httpx

        from app.core import pilot
        if (stop := pilot.blocked("phone", to)):
            return stop
        payload = {self.field_to: to, self.field_text: body}
        if self.sender_id:
            payload["from"] = self.sender_id
        try:
            resp = httpx.post(self.url, json=payload, timeout=15,
                              headers={"Authorization": f"Bearer {self.token}"} if self.token else {})
        except httpx.HTTPError as exc:
            return {"ok": False, "external_id": None, "status": "unknown", "error": "SMS outcome unknown"}
        if resp.status_code >= 500 or resp.status_code == 408:
            return {"ok": False, "status": "unknown", "error": "SMS outcome unknown"}
        if resp.status_code >= 400:
            return {"ok": False, "external_id": None, "status": "failed", "error": resp.text[:200]}
        return {"ok": True, "external_id": None, "status": "sent"}
