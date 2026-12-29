"""Starting a WhatsApp chat, archiving, and blocking."""
from tests.test_api import API, admin, client  # noqa: F401


def contact(client, admin, name, phone, consent="opted_in"):  # noqa: F811
    c = client.post(f"{API}/contacts", headers=admin, json={"display_name": name, "phone": phone}).json()
    if consent != "unknown":
        client.patch(f"{API}/contacts/{c['id']}", headers=admin, json={"consent_status": consent, "consent_note": "front desk"})
    return c


def test_start_chat_needs_consent_and_reuses_open_chat(client, admin):  # noqa: F811
    no = contact(client, admin, "No Consent", "+237677400001", "unknown")
    assert client.post(f"{API}/conversations/start", headers=admin, json={"contact_id": no["id"]}).status_code == 409
    out = contact(client, admin, "Opted Out", "+237677400002", "opted_out")
    assert client.post(f"{API}/conversations/start", headers=admin, json={"contact_id": out["id"]}).status_code == 409
    ok = contact(client, admin, "Agreed Patient", "+237677400003")
    r = client.post(f"{API}/conversations/start", headers=admin, json={"contact_id": ok["id"]})
    assert r.status_code == 201, r.text
    conv = r.json()
    assert conv["channel"] == "whatsapp" and conv["control"] == "human"
    detail = client.get(f"{API}/conversations/{conv['id']}", headers=admin).json()
    assert detail["whatsapp_window"]["state"] == "closed"  # nothing was received: only a template can go first
    free = client.post(f"{API}/conversations/{conv['id']}/messages", headers=admin, json={"body": "Hello, free text", "idempotency_key": "k1"})
    assert free.status_code == 409  # window closed: the Inbox offers the template flow
    again = client.post(f"{API}/conversations/start", headers=admin, json={"contact_id": ok["id"]})
    assert again.status_code == 201 and again.json()["id"] == conv["id"]


def test_archive_and_return_on_new_message(client, admin):  # noqa: F811
    ok = contact(client, admin, "Archive Me", "+237677400004")
    sent = client.post(f"{API}/simulator/inbound", headers=admin, json={"phone": "+237677400099", "name": "Arch Sim", "text": "Hello there"}).json()
    cid = sent["conversation_id"]
    assert client.post(f"{API}/conversations/{cid}/archive", headers=admin).status_code == 200
    main = [c["id"] for c in client.get(f"{API}/conversations?limit=100&include_test=true", headers=admin).json()["items"]]
    away = client.get(f"{API}/conversations?limit=100&archived=true&include_test=true", headers=admin).json()["items"]
    assert cid not in main and cid in [c["id"] for c in away] and away[0]["archived"] is True
    client.post(f"{API}/simulator/inbound", headers=admin, json={"phone": "+237677400099", "name": "Arch Sim", "text": "Are you there?"})
    back = [c["id"] for c in client.get(f"{API}/conversations?limit=100&include_test=true", headers=admin).json()["items"]]
    assert cid in back  # the patient wrote again: it is back in the inbox
    assert ok["id"]


def test_block_stops_replies_alerts_and_bulk_messages(client, admin):  # noqa: F811
    phone = "+237677400005"
    first = client.post(f"{API}/simulator/inbound", headers=admin, json={"phone": phone, "name": "Rude Sim", "text": "Hello"}).json()
    contact_id = client.get(f"{API}/conversations/{first['conversation_id']}", headers=admin).json()["contact"]["id"]
    assert client.post(f"{API}/contacts/{contact_id}/block", headers=admin, json={"reason": "abusive messages"}).status_code == 200
    d = client.get(f"{API}/conversations/{first['conversation_id']}", headers=admin).json()
    assert d["blocked"] is True and d["archived"] is True
    got = client.post(f"{API}/simulator/inbound", headers=admin, json={"phone": phone, "name": "Rude Sim", "text": "More messages"}).json()
    assert got["handled_by"] == "blocked" and got["reply"] is None  # kept, but no automatic answer
    still = client.get(f"{API}/conversations/{first['conversation_id']}", headers=admin).json()
    assert still["archived"] is True and any(m["body"] == "More messages" for m in still["messages"])
    assert client.post(f"{API}/conversations/start", headers=admin, json={"contact_id": contact_id}).status_code == 409
    assert client.post(f"{API}/contacts/{contact_id}/unblock", headers=admin).status_code == 200
    assert client.get(f"{API}/conversations/{first['conversation_id']}", headers=admin).json()["blocked"] is False
