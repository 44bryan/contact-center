"""Live telephone calls through ANY provider that can call a web address.

The provider answers the call and does the speech recognition and the speaking. For each thing the caller says it sends
our server a web request and speaks what we answer. So no phone-system software is needed here, and a new provider is
one small class: how to check the request is genuine, how to read it, and how to write the answer.

Built in: Twilio (TwiML) and a plain JSON provider for anyone else. A real telephone NUMBER is needed to receive calls:
an alphanumeric sender name only works for sending text messages, never for calls.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
from dataclasses import dataclass
from typing import Protocol
from xml.sax.saxutils import escape


@dataclass
class CallEvent:
    call_id: str          # the provider's own id for this call
    caller: str           # who is calling, in international form
    speech: str = ""      # what the caller said (the provider's speech recognition)
    digits: str = ""      # keypad presses
    status: str = ""      # a call status report (completed, failed, ...) instead of a turn


@dataclass
class Reply:
    say: str
    language: str = "en"             # en | fr
    action: str = "listen"           # listen | hangup | transfer
    transfer_to: str = ""


class VoiceProvider(Protocol):
    name: str
    def verify(self, url: str, raw_body: bytes, form: dict, headers: dict, secret: str) -> bool: ...
    def parse(self, raw_body: bytes, form: dict) -> CallEvent: ...
    def render(self, reply: Reply, turn_url: str) -> tuple[str, str]: ...   # (body, content type)


def _locale(language: str) -> str:
    return "fr-FR" if language == "fr" else "en-US"


class TwilioVoice:
    """Twilio Programmable Voice: a webhook returns TwiML. The request is signed with the account's auth token."""
    name = "twilio"

    def verify(self, url, raw_body, form, headers, secret):
        if not secret:
            return False
        data = url + "".join(f"{k}{form[k]}" for k in sorted(form))
        mac = base64.b64encode(hmac.new(secret.encode(), data.encode(), hashlib.sha1).digest()).decode()
        return hmac.compare_digest(mac, headers.get("x-twilio-signature", ""))

    def parse(self, raw_body, form):
        return CallEvent(call_id=form.get("CallSid", ""), caller=form.get("From", ""), speech=form.get("SpeechResult", "").strip(),
                         digits=form.get("Digits", ""), status=form.get("CallStatus", ""))

    def render(self, reply, turn_url):
        loc, text = _locale(reply.language), escape(reply.say)
        if reply.action == "hangup":
            body = f'<Say language="{loc}">{text}</Say><Hangup/>'
        elif reply.action == "transfer" and reply.transfer_to:
            body = f'<Say language="{loc}">{text}</Say><Dial>{escape(reply.transfer_to)}</Dial>'
        else:
            body = (f'<Gather input="speech dtmf" language="{loc}" speechTimeout="auto" timeout="6" numDigits="1" action="{escape(turn_url)}" method="POST">'
                    f'<Say language="{loc}">{text}</Say></Gather><Redirect method="POST">{escape(turn_url)}</Redirect>')
        return f'<?xml version="1.0" encoding="UTF-8"?><Response>{body}</Response>', "application/xml"


class JsonVoice:
    """For any other provider or an in-house gateway. It posts {"call_id","from","speech","digits","status"} and signs the raw
    body with HMAC-SHA256 in the X-Signature header. The answer is {"say","language","action","transfer_to"}."""
    name = "json"

    def verify(self, url, raw_body, form, headers, secret):
        if not secret:
            return False
        mac = hmac.new(secret.encode(), raw_body, hashlib.sha256).hexdigest()
        return hmac.compare_digest(mac, headers.get("x-signature", "").removeprefix("sha256="))

    def parse(self, raw_body, form):
        d = json.loads(raw_body or b"{}")
        return CallEvent(call_id=str(d.get("call_id", ""))[:64], caller=str(d.get("from", ""))[:40], speech=str(d.get("speech", ""))[:1000].strip(),
                         digits=str(d.get("digits", ""))[:20], status=str(d.get("status", ""))[:20])

    def render(self, reply, turn_url):
        return json.dumps({"say": reply.say, "language": reply.language, "action": reply.action, "transfer_to": reply.transfer_to}), "application/json"


PROVIDERS: dict[str, VoiceProvider] = {"twilio": TwilioVoice(), "json": JsonVoice()}
