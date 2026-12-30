"""Live calls through a provider: signature checks, a full call, hand-over, repeated requests, pilot limit."""
import base64
import hashlib
import hmac
import json

import pytest

from tests.test_api import API, admin, client  # noqa: F401

SECRET = "voice-test-secret"


@pytest.fixture()
def voice(monkeypatch):
    from app.core.config import get_settings
    s = get_settings()
    monkeypatch.setattr(s, "voice_provider", "twilio")
    monkeypatch.setattr(s, "voice_secret", SECRET)
    monkeypatch.setattr(s, "public_base_url", "https://example.test")
    monkeypatch.setattr(s, "voice_transfer_number", "")
    return s


def twilio_post(client, form):
    url = "https://example.test/api/v1/voice/twilio"
    sig = base64.b64encode(hmac.new(SECRET.encode(), (url + "".join(f"{k}{form[k]}" for k in sorted(form))).encode(), hashlib.sha1).digest()).decode()
    return client.post(f"{API}/voice/twilio", data=form, headers={"X-Twilio-Signature": sig})


def test_a_call_is_refused_without_a_valid_signature_or_when_not_connected(client, voice, monkeypatch):  # noqa: F811
    assert client.post(f"{API}/voice/twilio", data={"CallSid": "CA1", "From": "+237677000001"}).status_code == 401
    assert client.post(f"{API}/voice/twilio", data={"CallSid": "CA1", "From": "+237677000001"}, headers={"X-Twilio-Signature": "bad"}).status_code == 401
    monkeypatch.setattr(voice, "voice_provider", "")
    assert twilio_post(client, {"CallSid": "CA1", "From": "+237677000001"}).status_code == 503


def test_a_whole_call_greets_answers_and_is_recorded(client, admin, voice):  # noqa: F811
    first = twilio_post(client, {"CallSid": "CAfull1", "From": "+237677000002", "CallStatus": "ringing"})
    assert first.status_code == 200 and "automated assistant" in first.text and "<Gather" in first.text
    turn = twilio_post(client, {"CallSid": "CAfull1", "From": "+237677000002", "CallStatus": "in-progress", "SpeechResult": "What are your opening hours?"})
    assert turn.status_code == 200 and "<Say" in turn.text and "<Gather" in turn.text
    again = twilio_post(client, {"CallSid": "CAfull1", "From": "+237677000002", "CallStatus": "in-progress", "SpeechResult": "What are your opening hours?"})
    assert again.status_code == 200
    done = twilio_post(client, {"CallSid": "CAfull1", "From": "+237677000002", "CallStatus": "completed"})
    assert done.status_code == 204
    calls = client.get(f"{API}/calls", headers=admin).json()
    mine = [c for c in calls["items"] if c["phone"] == "+237677000002"]
    assert mine and mine[0]["is_simulated"] is False and mine[0]["status"] == "completed" and mine[0]["turns"] >= 1
    assert calls["live_voice"] is True


def test_silence_ends_the_call_politely_and_a_person_request_hands_over(client, voice):  # noqa: F811
    twilio_post(client, {"CallSid": "CAsil", "From": "+237677000003"})
    for _ in range(2):
        assert "did not hear" in twilio_post(client, {"CallSid": "CAsil", "From": "+237677000003", "CallStatus": "in-progress"}).text
    last = twilio_post(client, {"CallSid": "CAsil", "From": "+237677000003", "CallStatus": "in-progress"})
    assert "<Hangup/>" in last.text
    twilio_post(client, {"CallSid": "CAhuman", "From": "+237677000004"})
    r = twilio_post(client, {"CallSid": "CAhuman", "From": "+237677000004", "CallStatus": "in-progress", "SpeechResult": "I want to speak to a person please"})
    assert "<Hangup/>" in r.text and "call you back" in r.text


def test_hand_over_dials_the_configured_number(client, voice, monkeypatch):  # noqa: F811
    monkeypatch.setattr(voice, "voice_transfer_number", "+237679993789")
    twilio_post(client, {"CallSid": "CAdial", "From": "+237677000005"})
    r = twilio_post(client, {"CallSid": "CAdial", "From": "+237677000005", "CallStatus": "in-progress", "SpeechResult": "I want to speak to a person please"})
    assert "<Dial>+237679993789</Dial>" in r.text


def test_pilot_mode_keeps_unlisted_callers_out(client, voice, monkeypatch):  # noqa: F811
    monkeypatch.setenv("PILOT_MODE", "1")
    monkeypatch.setenv("PILOT_ALLOWED_PHONES", "+237677999999")
    r = twilio_post(client, {"CallSid": "CApilot", "From": "+237677000006"})
    assert "not available" in r.text and "<Hangup/>" in r.text


def test_the_json_provider_uses_an_hmac_body_signature(client, voice, monkeypatch):  # noqa: F811
    monkeypatch.setattr(voice, "voice_provider", "json")
    body = json.dumps({"call_id": "J1", "from": "+237677000007"}).encode()
    sig = hmac.new(SECRET.encode(), body, hashlib.sha256).hexdigest()
    ok = client.post(f"{API}/voice/json", content=body, headers={"X-Signature": sig, "Content-Type": "application/json"})
    assert ok.status_code == 200 and ok.json()["action"] == "listen" and "automated assistant" in ok.json()["say"]
    assert client.post(f"{API}/voice/json", content=body, headers={"X-Signature": "00", "Content-Type": "application/json"}).status_code == 401
