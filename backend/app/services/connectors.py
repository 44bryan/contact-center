"""What each outside service needs, and whether it is ready.

Only the NAMES of settings are reported, never their values. "ready" means that everything is configured. It does not
mean that a live call has succeeded: do that test on purpose, with a test number or mailbox.
"""
from __future__ import annotations

import importlib.util
import os

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import AIProviderConfig

SDK = {"anthropic": "anthropic", "openai": "openai", "openai_compatible": "openai", "azure_openai": "openai", "bedrock": "boto3", "gemini": "google.genai"}


def _installed(module: str) -> bool:
    try:
        return importlib.util.find_spec(module) is not None
    except (ImportError, ValueError):
        return False


def _item(key: str, name: str, needs: list[str], built: bool, simulated: bool, *, optional: list[str] = (), remaining: list[str] = (),
          missing: list[str] | None = None, live: bool = False) -> dict:
    needs_out = [{"name": n, "set": bool(os.getenv(n))} for n in needs]
    gaps = [n["name"] for n in needs_out if not n["set"]] if missing is None else missing
    status = "not_built" if not built else "live" if live and not gaps else "ready" if not gaps else "simulated" if simulated else "not_configured"
    return {"key": key, "name": name, "status": status, "needs": needs_out, "optional": list(optional), "missing": gaps, "remaining": list(remaining)}


def wa_templates_remaining(db: Session) -> list[str]:
    """Template notes for the WhatsApp card: the account ID that templates need, and any template Meta has paused or removed."""
    from app.services import whatsapp_templates as wat
    notes = []
    if not os.getenv("WHATSAPP_WABA_ID"):
        notes.append("WHATSAPP_WABA_ID is needed to send templates to Meta and read their status.")
    flagged = wat.availability(db)["flagged"]
    if flagged:
        notes.append("WARNING: " + ", ".join(f"{f['name']} ({f['language']}) is {f['flag']}" for f in flagged[:5]) + ". Messages using them are blocked.")
    return notes


def connector_status(db: Session) -> list[dict]:
    s = get_settings()
    row = db.scalar(select(AIProviderConfig).where(AIProviderConfig.is_default.is_(True)))
    mock = row is None or row.kind == "mock"
    module, secret = SDK.get(row.kind if row else "", ""), row.secret_env if row else ""
    ai_missing = ["A real provider, chosen in Providers"] if mock else [
        x for x in (secret if secret and not os.getenv(secret) else "", f"Python package: {module}" if module and not _installed(module) else "",
                    "Model name" if not row.model else "") if x]
    wa = ["WHATSAPP_ACCESS_TOKEN", "WHATSAPP_PHONE_NUMBER_ID", "WHATSAPP_APP_SECRET", "WHATSAPP_VERIFY_TOKEN", "WHATSAPP_GRAPH_VERSION"]
    return [
        _item("ai", "AI provider", [secret] if secret else [], True, True, missing=ai_missing,
              remaining=["Test with real questions in English and French before patients use it."]),
        _item("whatsapp", "WhatsApp Business", wa, True, True, optional=["WHATSAPP_LIVE_ENABLED", "WHATSAPP_WABA_ID"], live=s.whatsapp_live_enabled,
              remaining=["A public HTTPS address for the webhook.", *wa_templates_remaining(db)]),
        _item("email", "Email", ["EMAIL_API_PROVIDER", "EMAIL_API_KEY", "SMTP_FROM"] if os.getenv("EMAIL_API_PROVIDER") else ["SMTP_HOST", "SMTP_FROM", "SMTP_USER", "SMTP_PASSWORD"], True, False, optional=["SMTP_PORT"],
              live=s.outbound_bulk_enabled and s.app_mode != "demo",
              remaining=["Sending stays simulated until OUTBOUND_BULK_ENABLED is true.", *([] if len(s.email_webhook_secret) >= 16 else ["Set EMAIL_WEBHOOK_SECRET and add the webhook in Brevo to track bounces and deliveries."])]),
        _item("sms", "SMS gateway", ["SMS_API_URL", "SMS_API_TOKEN"], True, True, optional=["SMS_FIELD_TO", "SMS_FIELD_TEXT", "SMS_SENDER_ID"],
              live=s.app_mode != "demo", remaining=["Check the message format in the provider's documentation."]),
        _item("voice", "Telephone calls", ["VOICE_PROVIDER", "VOICE_SECRET"], True, True, optional=["VOICE_TRANSFER_NUMBER", "PUBLIC_BASE_URL"], live=bool(s.voice_provider and s.voice_secret),
              remaining=["A real phone number from the provider, pointed at the webhook address.", "Make a test call before patients use it."]),
        _item("webchat", "Website chat", [], True, False, live=True, remaining=["Add the website's address to CORS_ORIGINS."]),
        _item("ehr", "Patient records (EHR)", [], s.ehr_connector == "mock_ehr", True, missing=["A real records connector"],
              remaining=["Only a development stand-in exists. The supplier's technical documents are needed."]),
        _item("backup", "Backup", ["BACKUP_KEY"], True, False, optional=["BACKUP_DIR"], live=True, remaining=["Keep a copy of the key outside the server."]),
    ]
