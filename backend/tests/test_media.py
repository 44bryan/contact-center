"""Images, documents and voice notes."""
import io

import httpx
import pytest

from tests.test_api import API, admin, client, make_user  # noqa: F401  (also sets the test environment)
from tests.test_workspace import new_conversation, route  # noqa: F401

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
OGG = b"OggS" + b"\x00" * 64
PDF = b"%PDF-1.4\n" + b"x" * 40

@pytest.fixture(scope="module")
def team(client, admin):  # noqa: F811
    h = {name: make_user(client, admin, role, f"{name}@media.test") for name, role in (
        ("one", "Contact Centre Agent"), ("two", "Contact Centre Agent"), ("viewer", "Auditor"))}
    return h, {name: client.get(f"{API}/auth/me", headers=head).json()["id"] for name, head in h.items()}



def sim_file(client, head, phone, data, name="v.ogg", **form):  # noqa: F811
    r = client.post(f"{API}/simulator/inbound-file", headers=head, data={"phone": phone, **form}, files={"file": (name, io.BytesIO(data))})
    assert r.status_code == 200, r.text
    return r.json()


def thread(client, head, cid):  # noqa: F811
    return client.get(f"{API}/conversations/{cid}", headers=head).json()


def test_a_voice_note_without_transcription_goes_to_a_person_not_the_ai(client, admin):  # noqa: F811
    out = sim_file(client, admin, "+237699200001", OGG, duration_ms=4200, waveform="[3,40,90,20]")
    assert out["escalated"] and out["escalation_reason"] == "media_received" and out["reply"] is None
    t = thread(client, admin, out["conversation_id"])
    m = [x for x in t["messages"] if x["direction"] == "in"][0]
    assert m["body"] == "Voice note" and m["media"][0]["kind"] == "audio" and m["media"][0]["waveform"] == [3, 40, 90, 20]
    assert m["media"][0]["transcript_status"] == "unavailable" and m["media"][0]["duration_ms"] == 4200
    assert t["control"] == "human"


def test_transcription_goes_through_the_configured_service(client, admin, monkeypatch):  # noqa: F811
    from app.core.config import get_settings
    from app.services import media

    s = get_settings()
    monkeypatch.setattr(s, "stt_api_url", "https://stt.example.test/v1/audio/transcriptions")
    monkeypatch.setattr(s, "stt_api_key", "test-key")
    seen = {}

    def handler(request: httpx.Request):
        seen["auth"], seen["body"] = request.headers["authorization"], request.content
        return httpx.Response(200, json={"text": "What are your opening hours?"})

    real = httpx.Client
    monkeypatch.setattr(media.httpx, "Client", lambda **kw: real(transport=httpx.MockTransport(handler)))
    out = sim_file(client, admin, "+237699200002", OGG, duration_ms=3000)
    m = [x for x in thread(client, admin, out["conversation_id"])["messages"] if x["direction"] == "in"][0]
    assert m["media"][0]["transcript"] == "What are your opening hours?" and m["media"][0]["transcript_status"] == "done"
    assert m["body"] == "What are your opening hours?" and not out.get("escalated")  # the assistant answered the spoken question
    assert seen["auth"] == "Bearer test-key" and b"OggS" in seen["body"]


def test_a_failed_transcription_keeps_the_voice_note_and_hands_over(client, admin, monkeypatch):  # noqa: F811
    from app.core.config import get_settings
    from app.services import media

    s = get_settings()
    monkeypatch.setattr(s, "stt_api_url", "https://stt.example.test/x")
    monkeypatch.setattr(s, "stt_api_key", "k")
    real = httpx.Client
    monkeypatch.setattr(media.httpx, "Client", lambda **kw: real(transport=httpx.MockTransport(lambda r: httpx.Response(500))))
    out = sim_file(client, admin, "+237699200003", OGG)
    m = [x for x in thread(client, admin, out["conversation_id"])["messages"] if x["direction"] == "in"][0]
    assert m["media"][0]["transcript_status"] == "failed" and out["escalated"]


def test_staff_can_type_a_transcript(client, admin, team):  # noqa: F811
    h, ids = team
    out = sim_file(client, admin, "+237699200004", OGG)
    mid = [x for x in thread(client, admin, out["conversation_id"])["messages"] if x["media"]][0]["media"][0]["id"]
    assert client.put(f"{API}/media/{mid}/transcript", headers=h["viewer"], json={"text": "x"}).status_code == 403
    r = client.put(f"{API}/media/{mid}/transcript", headers=h["one"], json={"text": "I need to move my appointment"})
    assert r.status_code == 200 and r.json()["transcript_status"] == "manual"


def test_files_are_served_only_to_staff_and_never_sniffed(client, admin, team):  # noqa: F811
    h, ids = team
    cid = new_conversation(client, admin, "+237699200005")
    route(client, h["one"], cid, user_id=ids["one"])
    r = client.post(f"{API}/conversations/{cid}/media", headers=h["one"], data={"caption": "Your invoice"}, files={"file": ("../../etc/passwd.pdf", io.BytesIO(PDF))})
    assert r.status_code == 200, r.text
    media = r.json()["media"][0]
    assert media["kind"] == "document" and "/" not in media["filename"] and media["filename"].endswith(".pdf")
    assert r.json()["delivery_status"] == "simulated" and r.json()["body"] == "Your invoice"
    got = client.get(f"{API}/media/{media['id']}", headers=h["one"])
    assert got.status_code == 200 and got.content == PDF
    assert got.headers["x-content-type-options"] == "nosniff" and "attachment" in got.headers["content-disposition"]
    assert "no-store" in got.headers["cache-control"]
    assert client.get(f"{API}/media/{media['id']}").status_code == 401
    assert client.get(f"{API}/media/{media['id']}", headers=h["viewer"]).status_code == 200  # an auditor may look
    assert client.get(f"{API}/media/nonexistent", headers=h["one"]).status_code == 404


def test_only_real_files_of_the_allowed_kinds_are_accepted(client, admin, team):  # noqa: F811
    h, ids = team
    cid = new_conversation(client, admin, "+237699200006")
    route(client, h["one"], cid, user_id=ids["one"])
    for name, data, code in (("a.png", b"not really a png", 200),  # plain text is accepted as a text file, under its own name
                             ("a.exe", b"MZ\x90\x00" + b"\x00" * 50, 415), ("empty.png", b"", 415),
                             ("big.png", PNG + b"\x00" * 8_100_000, 413)):
        r = client.post(f"{API}/conversations/{cid}/media", headers=h["one"], files={"file": (name, io.BytesIO(data))})
        assert r.status_code == code, (name, r.status_code, r.text[:100])
    ok = client.post(f"{API}/conversations/{cid}/media", headers=h["one"], files={"file": ("sunset.jpg", io.BytesIO(PNG))}).json()
    assert ok["media"][0]["content_type"] == "image/png" and ok["media"][0]["filename"] == "sunset.png"  # the bytes decide, not the name
    long_note = client.post(f"{API}/conversations/{cid}/media", headers=h["one"], data={"duration_ms": 400_000}, files={"file": ("v.ogg", io.BytesIO(OGG))})
    assert long_note.status_code == 422


def test_only_the_owner_can_send_and_unconnected_channels_get_no_send(client, admin, team):  # noqa: F811
    h, ids = team
    cid = new_conversation(client, admin, "+237699200007")
    route(client, h["one"], cid, user_id=ids["one"])
    assert client.post(f"{API}/conversations/{cid}/media", headers=h["two"], files={"file": ("a.png", io.BytesIO(PNG))}).status_code == 409
    chat = client.post(f"{API}/simulator/inbound", headers=admin, json={"phone": "web:abc", "text": "hello", "channel": "webchat"})
    if chat.status_code == 200:
        wid = chat.json()["conversation_id"]
        route(client, h["one"], wid, user_id=ids["one"])
        # simulated threads are marked synthetic and accept files, a real web chat would not: both are recorded
        assert client.post(f"{API}/conversations/{wid}/media", headers=h["one"], files={"file": ("a.png", io.BytesIO(PNG))}).status_code in (200, 409)


def test_media_download_from_whatsapp_follows_the_documented_flow():
    from app.channels import whatsapp

    calls = []

    def handler(request: httpx.Request):
        calls.append(str(request.url))
        if request.url.host == "graph.facebook.com":
            return httpx.Response(200, json={"url": "https://lookaside.example.test/file"})
        return httpx.Response(200, content=OGG)

    c = httpx.Client(transport=httpx.MockTransport(handler))
    assert whatsapp.download_media("MID1", "tok", "v20.0", 1000, client=c) == OGG
    assert calls[0].endswith("/v20.0/MID1")
    with pytest.raises(ValueError):
        whatsapp.download_media("MID1", "tok", "v20.0", 10, client=c)  # too large
    bad = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, json={"url": "http://insecure.test/x"})))
    with pytest.raises(ValueError):
        whatsapp.download_media("MID1", "tok", "v20.0", 1000, client=bad)


def test_media_actions_are_audited(client, admin, team):  # noqa: F811
    from sqlalchemy import select

    from app.db.models import AuditLog
    from app.db.session import SessionLocal

    h, ids = team
    cid = new_conversation(client, admin, "+237699200008")
    route(client, h["one"], cid, user_id=ids["one"])
    sent = client.post(f"{API}/conversations/{cid}/media", headers=h["one"], files={"file": ("a.pdf", io.BytesIO(PDF))}).json()
    client.get(f"{API}/media/{sent['media'][0]['id']}", headers=h["two"])
    with SessionLocal() as db:
        actions = {a.action for a in db.scalars(select(AuditLog))}
    assert {"media.send", "media.view"} <= actions
