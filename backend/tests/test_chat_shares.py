"""Pinned chats, starred messages, and sharing a location, contact, poll or event."""
from tests.test_api import API, admin, client  # noqa: F401


def _chat(client, admin, phone, name):  # noqa: F811
    r = client.post(f"{API}/simulator/inbound", headers=admin, json={"phone": phone, "name": name, "text": "Hello"}).json()
    cid = r["conversation_id"]
    client.post(f"{API}/conversations/{cid}/takeover", headers=admin)
    return cid


def test_pin_and_star(client, admin):  # noqa: F811
    cid = _chat(client, admin, "+237677600001", "Pin Sim")
    assert client.post(f"{API}/conversations/{cid}/pin", headers=admin).json() == {"pinned": True}
    items = client.get(f"{API}/conversations?limit=100&include_test=true", headers=admin).json()["items"]
    assert items[0]["id"] == cid and items[0]["pinned"] is True  # pinned first
    assert [c["id"] for c in client.get(f"{API}/conversations?pinned=true&include_test=true", headers=admin).json()["items"]] == [cid]
    detail = client.get(f"{API}/conversations/{cid}", headers=admin).json()
    mid = detail["messages"][0]["id"]
    assert client.post(f"{API}/messages/{mid}/star", headers=admin).json() == {"starred": True}
    assert client.get(f"{API}/conversations/{cid}", headers=admin).json()["messages"][0]["starred"] is True
    assert mid in [m["id"] for m in client.get(f"{API}/messages/starred", headers=admin).json()["items"]]
    client.post(f"{API}/messages/{mid}/unstar", headers=admin)
    client.post(f"{API}/conversations/{cid}/unpin", headers=admin)
    assert client.get(f"{API}/messages/starred", headers=admin).json()["items"] == []
    assert client.get(f"{API}/conversations?pinned=true&include_test=true", headers=admin).json()["items"] == []


def test_shares_and_poll_answers(client, admin):  # noqa: F811
    cid = _chat(client, admin, "+237677600002", "Share Sim")
    share = lambda kind, data: client.post(f"{API}/conversations/{cid}/share", headers=admin, json={"kind": kind, "data": data, "idempotency_key": f"s-{kind}"})
    loc = share("location", {"lat": 3.848, "lng": 11.502, "name": "MICEI, Yaounde"})
    assert loc.status_code == 200 and "google.com/maps?q=3.848000,11.502000" in loc.json()["body"] and loc.json()["meta"]["share"]["kind"] == "location"
    assert share("location", {"lat": 200, "lng": 0}).status_code == 422
    assert "+237677600003" in share("contact", {"name": "Front desk", "phone": "677600003"}).json()["body"]
    assert share("contact", {"name": "", "phone": "x"}).status_code == 422
    ev = share("event", {"title": "Free eye screening", "start": "Sat 14 March, 09:00", "place": "MICEI"})
    assert ev.status_code == 200 and "Free eye screening" in ev.json()["body"]
    assert share("poll", {"question": "Q?", "options": ["only one"]}).status_code == 422
    poll = share("poll", {"question": "Best day for screening?", "options": ["Monday", "Saturday"]})
    assert poll.status_code == 200 and "1. Monday" in poll.json()["body"]
    client.post(f"{API}/simulator/inbound", headers=admin, json={"phone": "+237677600002", "name": "Share Sim", "text": "2"})
    msgs = client.get(f"{API}/conversations/{cid}", headers=admin).json()["messages"]
    votes = [m["meta"]["share"]["votes"] for m in msgs if (m["meta"].get("share") or {}).get("kind") == "poll"][0]
    assert list(votes.values()) == [2]


def test_location_and_contact_go_as_real_whatsapp_messages():
    """A map pin and a contact card are sent with WhatsApp's own message types; anything else stays text."""
    import json
    from unittest import mock
    from app.channels.whatsapp import WhatsAppCloudSender
    s = WhatsAppCloudSender("t", "123", "v20.0")
    sent = []
    with mock.patch.object(WhatsAppCloudSender, "_post", lambda self, p: sent.append(p) or {"ok": True, "status": "sent", "external_id": "x"}):
        s.send_native("+237677000000", {"kind": "location", "lat": 3.85, "lng": 11.5, "name": "Hospital", "address": "Yaoundé"}, "txt")
        s.send_native("+237677000000", {"kind": "contact", "name": "Reception", "phone": "+237677000001"}, "txt")
        s.send_native("+237677000000", {"kind": "poll"}, "poll text")
    assert sent[0]["type"] == "location" and sent[0]["location"]["latitude"] == 3.85
    assert sent[1]["type"] == "contacts" and sent[1]["contacts"][0]["phones"][0]["phone"] == "+237677000001"
    assert sent[2]["type"] == "text"


def test_start_fresh_closes_and_the_next_message_opens_a_new_conversation(client, admin):  # noqa: F811
    first = client.post(f"{API}/simulator/inbound", headers=admin, json={"phone": "+237677855501", "name": "Fresh Sim", "text": "Hello"}).json()
    old = first["conversation_id"]
    r = client.post(f"{API}/conversations/{old}/fresh", headers=admin, json={})
    assert r.status_code == 200 and r.json() == {"closed": True}
    assert client.get(f"{API}/conversations/{old}", headers=admin).json()["status"] == "closed"
    from app.db.models import Conversation
    from app.db.session import SessionLocal
    with SessionLocal() as db:  # PostgreSQL enforces column lengths that SQLite ignores: the value must fit String(10)
        assert db.get(Conversation, old).resolved_by == "human"
    again = client.post(f"{API}/simulator/inbound", headers=admin, json={"phone": "+237677855501", "name": "Fresh Sim", "text": "Hello again"}).json()
    assert again["conversation_id"] != old  # a new conversation: no earlier messages for the AI
    assert client.post(f"{API}/conversations/{old}/fresh", headers={}, json={}).status_code == 401
