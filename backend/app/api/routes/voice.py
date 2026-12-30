"""Live telephone calls. The provider (Twilio or any provider that can call a web address) answers the call and does the speech
recognition and speaking; this server decides what to say, using the SAME assistant, safety limits and hand-over rules as chat."""
from __future__ import annotations

import hashlib
import logging

from fastapi import APIRouter, HTTPException, Request, Response
from sqlalchemy import select

from app.channels.telephony import PROVIDERS, CallEvent, Reply
from app.channels.voice import dtmf_to_text, to_speech
from app.core import pilot
from app.core.automation import SlidingWindowLimiter
from app.core.config import get_settings
from app.core.security import utcnow
from app.db.models import CallRecord, Contact, Conversation, VoiceSession
from app.db.session import SessionLocal
from app.services import conversation as svc

log = logging.getLogger("micei.voice")
public_router = APIRouter()
MAX_TURNS = 14
MAX_SILENCES = 2
_limiter = SlidingWindowLimiter(60, 60)  # one caller number: at most 60 requests a minute

GREETING = {"en": "Welcome to the Magrabi I C O Cameroon Eye Institute. You are speaking with an automated assistant. How can I help you? Pour le français, dites français.",
            "fr": "Bienvenue à l'Institut ophtalmologique Magrabi I C O Cameroun. Vous parlez avec un assistant automatique. Comment puis-je vous aider ?"}
SILENCE = {"en": "Sorry, I did not hear you. Please tell me how I can help.", "fr": "Désolé, je ne vous ai pas entendu. Dites-moi comment je peux vous aider."}
GOODBYE_SILENT = {"en": "I could not hear you. Please call again, or write to us on WhatsApp. Goodbye.", "fr": "Je ne vous ai pas entendu. Rappelez-nous ou écrivez-nous sur WhatsApp. Au revoir."}
HANDOVER = {"en": "I am passing you to our team.", "fr": "Je vous passe à notre équipe."}
CALLBACK = {"en": "Our team has your request and will call you back. Thank you. Goodbye.", "fr": "Notre équipe a bien votre demande et vous rappellera. Merci. Au revoir."}
LONG_CALL = {"en": "Thank you for calling. For anything else, please write to us on WhatsApp or call again. Goodbye.", "fr": "Merci de votre appel. Pour toute autre demande, écrivez-nous sur WhatsApp ou rappelez. Au revoir."}
NOT_OPEN = {"en": "This line is not available right now. Goodbye.", "fr": "Cette ligne n'est pas disponible pour le moment. Au revoir."}


def _lang(conv: Conversation | None, said: str = "") -> str:
    if said.strip().lower() in ("français", "francais", "french"):
        return "fr"
    return "fr" if conv is not None and conv.language == "fr" else "en"


def _turn_url(provider: str) -> str:
    return get_settings().public_base_url.rstrip("/") + f"/api/v1/voice/{provider}"


def _answer(provider, reply: Reply):
    body, kind = provider.render(reply, _turn_url(provider.name))
    return Response(content=body, media_type=kind)


def _handle_turn(db, provider, ev: CallEvent) -> Reply:
    s = get_settings()
    session = db.scalar(select(VoiceSession).where(VoiceSession.call_sid == ev.call_id))
    if session is None:
        contact = db.scalar(select(Contact).where(Contact.phone == ev.caller))
        call = CallRecord(phone=ev.caller[:40], contact_id=contact.id if contact else None, is_simulated=False)
        db.add(call)
        db.flush()
        session = VoiceSession(provider=provider.name, call_sid=ev.call_id, call_id=call.id)
        db.add(session)
        db.flush()
        if not pilot.phone_ok(ev.caller):  # pilot mode: only the test list may use the line
            call.status, call.disposition, call.ended_at = "completed", "blocked_by_pilot", utcnow()
            session.last_action, session.last_reply = "hangup", NOT_OPEN["en"]
            db.commit()
            return Reply(NOT_OPEN["en"], "en", "hangup")
        session.last_reply = GREETING["en"]
        db.commit()
        return Reply(GREETING["en"], "en", "listen")
    call = db.get(CallRecord, session.call_id)
    heard = ev.speech or dtmf_to_text(ev.digits)
    if call.ended_at is not None:
        return Reply(NOT_OPEN["en"], "en", "hangup")
    if not heard:  # silence or no recognised words
        session.silences += 1
        conv = db.get(Conversation, call.conversation_id) if call.conversation_id else None
        lang = _lang(conv)
        if session.silences > MAX_SILENCES:
            call.status, call.disposition, call.ended_at = "completed", "no_speech", utcnow()
            db.commit()
            return Reply(GOODBYE_SILENT[lang], lang, "hangup")
        db.commit()
        return Reply(SILENCE[lang], lang, "listen")
    key = hashlib.sha256(heard.encode()).hexdigest()[:32] + str(call.turns)
    if key == session.last_key:  # the provider repeated the same request: say the same thing again, do not ask the assistant twice
        return Reply(session.last_reply, session.last_language, session.last_action)
    session.silences = 0
    if heard.strip().lower() in ("français", "francais", "french") and call.turns == 0:
        session.last_key, session.last_reply, session.last_language, session.last_action = key, GREETING["fr"], "fr", "listen"
        db.commit()
        return Reply(GREETING["fr"], "fr", "listen")
    res = svc.handle_inbound(db, channel="voice", sender=ev.caller, text=heard, synthetic=False)
    call = db.get(CallRecord, session.call_id)
    session = db.scalar(select(VoiceSession).where(VoiceSession.call_sid == ev.call_id))
    call.turns += 1
    call.conversation_id = res.get("conversation_id") or call.conversation_id
    conv = db.get(Conversation, call.conversation_id) if call.conversation_id else None
    if conv is not None and not call.contact_id:
        call.contact_id = conv.contact_id
    lang = _lang(conv, heard)
    spoken = to_speech(res["reply"]) if res.get("reply") else ""
    action, transfer_to = "listen", ""
    if conv is not None and conv.control == "human":
        call.status, call.disposition, call.ended_at = "transferred", res.get("escalation_reason") or "transferred_to_human", utcnow()
        if s.voice_transfer_number:
            action, transfer_to = "transfer", s.voice_transfer_number
            spoken = (spoken + " " if spoken else "") + HANDOVER[lang]
        else:
            action = "hangup"
            spoken = (spoken + " " if spoken else "") + CALLBACK[lang]
    elif call.turns >= MAX_TURNS:
        call.status, call.disposition, call.ended_at = "completed", "handled_by_ai", utcnow()
        action, spoken = "hangup", (spoken + " " if spoken else "") + LONG_CALL[lang]
    if not spoken:
        spoken = SILENCE[lang]
    session.last_key, session.last_reply, session.last_language, session.last_action = key, spoken, lang, action
    db.commit()
    return Reply(spoken, lang, action, transfer_to)


@public_router.post("/voice/{provider_name}")
async def voice_turn(provider_name: str, request: Request):
    s = get_settings()
    provider = PROVIDERS.get(provider_name)
    if provider is None or s.voice_provider != provider_name or not s.voice_secret:
        raise HTTPException(503, "Telephone calls are not connected on this server")
    if int(request.headers.get("content-length") or 0) > 100_000:
        raise HTTPException(413, "Request too large")
    raw = await request.body()
    form = dict((await request.form()).items()) if "form" in (request.headers.get("content-type") or "") else {}
    url = _turn_url(provider_name) + (("?" + request.url.query) if request.url.query else "")
    if not provider.verify(url, raw, form, {k.lower(): v for k, v in request.headers.items()}, s.voice_secret):
        raise HTTPException(401, "Invalid signature")
    try:
        ev = provider.parse(raw, form)
    except ValueError:
        raise HTTPException(400, "Invalid request") from None
    if not ev.call_id or not ev.caller:
        raise HTTPException(400, "Missing call details")
    if not _limiter.allow(ev.caller):
        return _answer(provider, Reply(NOT_OPEN["en"], "en", "hangup"))
    db = SessionLocal()
    try:
        if ev.status in ("completed", "failed", "busy", "no-answer", "canceled"):
            sess = db.scalar(select(VoiceSession).where(VoiceSession.call_sid == ev.call_id))
            call = db.get(CallRecord, sess.call_id) if sess else None
            if call is not None and call.ended_at is None:
                call.ended_at = utcnow()
                if call.status == "in_progress":
                    call.status, call.disposition = "completed", call.disposition or ("handled_by_ai" if call.turns else "hung_up")
                conv = db.get(Conversation, call.conversation_id) if call.conversation_id else None
                if conv is not None and conv.control == "ai":
                    conv.status = "closed"
                db.commit()
            return Response(content="", status_code=204)
        reply = _handle_turn(db, provider, ev)
    except Exception:  # noqa: BLE001 - never leave a caller in silence
        db.rollback()
        log.exception("voice turn failed")
        reply = Reply("Sorry, something went wrong. Please call again or write to us on WhatsApp. Goodbye.", "en", "hangup")
    finally:
        db.close()
    return _answer(provider, reply)
