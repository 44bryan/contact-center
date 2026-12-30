"""Connection checks for the setup centre. Each one is safe: it reads or connects, and never sends a message to a patient or anyone else.

Credentials are read on the server and never returned. A result only says what worked, what did not, and in plain words why.
"""
from __future__ import annotations

import imaplib
import smtplib
import socket
import ssl
import time
from datetime import timedelta

import httpx
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import utcnow
from app.db.models import AIProviderConfig, Message
from app.services.common import get_setting, set_setting


def _step(name: str, ok: bool | None, detail: str = "") -> dict:
    return {"name": name, "ok": ok, "detail": detail}


def _explain(exc: Exception) -> str:
    if isinstance(exc, smtplib.SMTPAuthenticationError) and isinstance(exc.smtp_error, bytes) and exc.smtp_error.startswith(b"The "):
        return exc.smtp_error.decode(errors="replace")  # the e-mail web service's own explanation
    if isinstance(exc, smtplib.SMTPAuthenticationError) or isinstance(exc, imaplib.IMAP4.error) and "AUTH" in str(exc).upper():
        return "The server refused the user name or password"
    if isinstance(exc, socket.gaierror):
        return "The server name could not be found. Check the spelling and the network"
    if isinstance(exc, OSError) and exc.errno in (101, 113):  # network or host unreachable
        return ("The server cannot reach that mail address and port. Some hosts, such as Render's free plan, block mail ports. "
                "Set EMAIL_API_PROVIDER (brevo or resend) and EMAIL_API_KEY to send through the provider's web interface instead")
    if isinstance(exc, (ConnectionRefusedError,)):
        return "The server refused the connection. Check the port number and that the service is running"
    if isinstance(exc, (TimeoutError, socket.timeout)):
        return "The server did not answer in time. A firewall may be blocking the port"
    if isinstance(exc, ssl.SSLError):
        return "The secure connection failed. Check the security mode (STARTTLS or SSL) and the port"
    return str(exc)[:200]


def test_database(db: Session) -> list[dict]:
    t0 = time.monotonic()
    db.execute(text("SELECT 1"))
    dialect = db.get_bind().dialect.name
    out = [_step("Database answers", True, f"{(time.monotonic() - t0) * 1000:.1f} ms · {dialect}")]
    if dialect == "sqlite":
        mode = db.execute(text("PRAGMA journal_mode")).scalar()
        out.append(_step("Write-ahead log on", str(mode).lower() == "wal", f"journal mode {mode}"))
        out.append(_step("Suitable for several server processes", False, "SQLite allows one writer at a time. PostgreSQL is recommended for production."))
    return out


def test_worker(db: Session) -> list[dict]:
    hb = get_setting(db, "worker_heartbeat") or {}
    if not hb.get("at"):
        return [_step("Background worker has reported", False, "No heartbeat yet. Start the worker (python -m app.worker) or switch the in-process scheduler on.")]
    from datetime import datetime
    age = (utcnow() - datetime.fromisoformat(hb["at"])).total_seconds()
    out = [_step("Background worker is running", age < 300, f"last cycle {int(age)} seconds ago")]
    out.append(_step("All jobs ran", not hb.get("failed_jobs"), ", ".join(hb.get("failed_jobs") or []) or "no job failed in the last cycle"))
    return out


def test_ai(db: Session) -> list[dict]:
    from app.services import conversation as svc
    row = svc.default_provider_row(db)
    if row is None or row.kind == "mock":
        return [_step("A real provider is chosen", False, "The built-in mock is in use. Add a provider in Providers and make it the default.")]
    try:
        h = svc.provider_from_row(row).health()
    except Exception as exc:  # noqa: BLE001
        return [_step("Provider accepts the configuration", False, str(exc)[:200])]
    from app.services.ai_tasks import record_health
    record_health(row, bool(h.get("ok")), int(h.get("latency_ms") or 0), h.get("error", ""))
    return [_step(f"{row.name} answers a test word", bool(h.get("ok")), f"{h.get('model', '')} · {h.get('latency_ms', 0)} ms" if h.get("ok") else h.get("error", ""))]


def test_email(db: Session) -> list[dict]:
    s = get_settings()
    out = []
    if not s.smtp_host:
        out.append(_step("Outgoing mail server is set", False, "SMTP_HOST is empty"))
    else:
        t0 = time.monotonic()
        try:
            from app.services.mail import open_smtp
            with open_smtp(s, 8) as smtp:
                smtp.ehlo()
                out.append(_step("Connected and encrypted", True, (f"through the {s.smtp_host[4:].title()} web service (HTTPS), not SMTP" if s.smtp_host.startswith("api:") else f"{s.smtp_host}:{s.smtp_port} · {s.smtp_security}")))
                if s.smtp_user:
                    smtp.login(s.smtp_user, s.smtp_password)
                    out.append(_step("Signed in", True, "the user name and password were accepted"))
                else:
                    out.append(_step("Signed in", None, "no SMTP_USER set; the server accepts mail without signing in"))
                out.append(_step("Sender address is set", bool(s.smtp_from), s.smtp_from or "SMTP_FROM is empty"))
            out.append(_step("Round trip", True, f"{(time.monotonic() - t0) * 1000:.0f} ms. Nothing was sent."))
        except Exception as exc:  # noqa: BLE001
            out.append(_step("Outgoing mail server works", False, _explain(exc)))
    if not s.imap_host:
        out.append(_step("Incoming mailbox is set", None, "IMAP_HOST is empty. Incoming email is off."))
    else:
        try:
            conn = imaplib.IMAP4_SSL(s.imap_host, s.imap_port, timeout=8)
            conn.login(s.imap_user, s.imap_password)
            status, _ = conn.select("INBOX", readonly=True)  # read-only: nothing is marked as read
            conn.logout()
            out.append(_step("Incoming mailbox opens", status == "OK", f"{s.imap_host}:{s.imap_port}, opened read-only"))
        except Exception as exc:  # noqa: BLE001
            out.append(_step("Incoming mailbox opens", False, _explain(exc)))
    return out


def test_whatsapp(db: Session) -> list[dict]:
    s = get_settings()
    need = {"WHATSAPP_ACCESS_TOKEN": s.whatsapp_access_token, "WHATSAPP_PHONE_NUMBER_ID": s.whatsapp_phone_number_id, "WHATSAPP_APP_SECRET": s.whatsapp_app_secret,
            "WHATSAPP_VERIFY_TOKEN": s.whatsapp_verify_token, "WHATSAPP_GRAPH_VERSION": s.whatsapp_graph_version}
    out = [_step(f"{k} is set", bool(v), "" if v else "missing") for k, v in need.items()]
    if not all(need.values()):
        return out + [_step("Reach the Meta Graph API", None, "Skipped until every value above is set")]
    try:  # read-only: asks Meta about the number. No message is sent.
        r = httpx.get(f"https://graph.facebook.com/{s.whatsapp_graph_version}/{s.whatsapp_phone_number_id}", params={"fields": "display_phone_number,verified_name,quality_rating"},
                      headers={"Authorization": f"Bearer {s.whatsapp_access_token}"}, timeout=8)
        ok = r.status_code == 200
        out.append(_step("Meta accepts the token for this number", ok, "answered" if ok else f"Meta answered {r.status_code}: {r.json().get('error', {}).get('message', '')[:160]}"))
    except Exception as exc:  # noqa: BLE001
        out.append(_step("Reach the Meta Graph API", False, _explain(exc)))
    out.append(_step("WHATSAPP_WABA_ID is set (needed only for message templates)", bool(s.whatsapp_waba_id), "set" if s.whatsapp_waba_id else "missing: templates cannot be sent to Meta or synced"))
    out.append(_step("Sending to patients", s.whatsapp_live_enabled, "Live sending is switched on" if s.whatsapp_live_enabled else "Live sending is OFF (WHATSAPP_LIVE_ENABLED). Messages are simulated."))
    return out


def test_sms(db: Session) -> list[dict]:
    s = get_settings()
    return [_step("SMS_API_URL is set", bool(s.sms_api_url), s.sms_api_url and "set" or "missing"), _step("SMS_API_TOKEN is set", bool(s.sms_api_token), ""),
            _step("Test connection", None, "No safe test exists for a generic SMS gateway, because a test would send a text. Test with one authorised number in the provider's own console.")]


def test_voice(db: Session) -> list[dict]:
    s = get_settings()
    base = s.public_base_url.rstrip("/")
    steps = [_step("A telephone provider is chosen", bool(s.voice_provider), "VOICE_PROVIDER=" + s.voice_provider if s.voice_provider else "VOICE_PROVIDER is empty (twilio or json)"),
             _step("The shared secret is set", bool(s.voice_secret), "VOICE_SECRET (or TWILIO_AUTH_TOKEN)" if s.voice_secret else "VOICE_SECRET is empty. Calls are refused without it"),
             _step("The public address is https", base.startswith("https://"), base if base.startswith("https://") else "PUBLIC_BASE_URL must be the public https address, or the signature check fails"),
             _step("Webhook address for the provider", None, f"{base}/api/v1/voice/{s.voice_provider or 'twilio'}"),
             _step("A person can take over", None, "VOICE_TRANSFER_NUMBER is set" if s.voice_transfer_number else "Not set: callers who need a person are promised a callback")]
    return steps + [_step("Live test", None, "Call the number from a test phone. Nothing is placed from here.")]


def test_speech(db: Session) -> list[dict]:
    from app.core import pilot
    from app.services import media
    s = get_settings()
    steps = [_step("Speech service is set", media.transcription_configured(), s.stt_api_url if media.transcription_configured() else "Set STT_PROVIDER=groq (uses GROQ_API_KEY), or STT_API_URL and STT_API_KEY"),
             _step("AI is allowed to read voice notes", pilot.ai_mode() == "demo", "ok" if pilot.ai_mode() == "demo" else "PILOT_AI_MODE is set. Remove it to allow transcription")]
    if media.transcription_configured():
        try:
            import httpx
            r = httpx.get(s.stt_api_url.rsplit("/audio/", 1)[0] + "/models", headers={"Authorization": f"Bearer {s.stt_api_key}"}, timeout=8)
            steps.append(_step("The service accepts the key", r.status_code == 200, f"answer {r.status_code}" if r.status_code != 200 else "no audio was sent"))
        except Exception as exc:  # noqa: BLE001
            steps.append(_step("The service accepts the key", False, _explain(exc)))
    steps.append(_step("Spoken replies", None, "Phone calls are spoken by the telephone provider. WhatsApp voice-note replies are not built"))
    return steps


def test_backup(db: Session) -> list[dict]:
    import os
    s = get_settings()
    ok_dir = True
    try:
        os.makedirs(s.backup_dir, exist_ok=True)
        probe = os.path.join(s.backup_dir, ".probe")
        open(probe, "w").close()
        os.remove(probe)
    except OSError:
        ok_dir = False
    return [_step("BACKUP_KEY is set", bool(s.backup_key), "set" if s.backup_key else "Press Make a key on the Backups page, then add it as BACKUP_KEY"),
            _step("The backup folder can be written", ok_dir, s.backup_dir),
            _step("Files survive a restart", None, "On Render's free plan they do not. Download important backups")]


def test_ehr(db: Session) -> list[dict]:
    s = get_settings()
    return [_step("Records connector", s.ehr_connector == "mock_ehr" and None or False, f"EHR_CONNECTOR={s.ehr_connector}. Only a development stand-in exists. See docs/EHR_INTEGRATION_REQUIREMENTS.md.")]


def test_webhooks(db: Session) -> list[dict]:
    s = get_settings()
    since = utcnow() - timedelta(days=7)
    from app.db.models import WebhookEvent
    n = db.scalar(select(func.count()).select_from(WebhookEvent).where(WebhookEvent.received_at >= since)) or 0
    return [_step("Verify token is set", bool(s.whatsapp_verify_token), ""), _step("Signature secret is set", bool(s.whatsapp_app_secret), "Every incoming webhook is checked against it"),
            _step("Webhooks received in the last 7 days", None, f"{n} recorded")]


TESTS = {"ai": test_ai, "database": test_database, "worker": test_worker, "email": test_email, "whatsapp": test_whatsapp, "sms": test_sms, "voice": test_voice, "speech": test_speech, "backup": test_backup, "ehr": test_ehr, "webhooks": test_webhooks}


def run(db: Session, key: str) -> dict:
    steps = TESTS[key](db)
    ok = None if all(s["ok"] is None for s in steps) else all(s["ok"] is not False for s in steps)
    result = {"ok": ok, "steps": steps, "tested_at": utcnow().isoformat()}
    saved = dict(get_setting(db, "integration_tests") or {})
    prior = saved.get(key) or {}
    saved[key] = {**result, "last_ok_at": result["tested_at"] if ok else prior.get("last_ok_at"), "last_error": None if ok else next((f"{s['name']}: {s['detail']}" for s in steps if s["ok"] is False), prior.get("last_error"))}
    set_setting(db, "integration_tests", saved)
    return saved[key]
