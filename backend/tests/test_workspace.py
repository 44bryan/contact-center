"""Agent workspace: routing a conversation and the handover help."""
import pytest

from tests.test_api import API, admin, client, make_user  # noqa: F401  (also sets the test environment)


@pytest.fixture(scope="module")
def team(client, admin):  # noqa: F811
    h = {name: make_user(client, admin, role, f"{name}@ws.test") for name, role in (
        ("one", "Contact Centre Agent"), ("two", "Contact Centre Agent"), ("boss", "Contact Centre Supervisor"),
        ("viewer", "Auditor"))}
    ids = {name: client.get(f"{API}/auth/me", headers=head).json()["id"] for name, head in h.items()}
    return h, ids


def new_conversation(client, admin, phone, text="What are your opening hours?"):  # noqa: F811
    r = client.post(f"{API}/simulator/inbound", headers=admin, json={"phone": phone, "text": text})
    assert r.status_code == 200, r.text
    items = client.get(f"{API}/conversations", params={"q": phone}, headers=admin).json()["items"]
    return items[0]["id"]


def route(client, head, cid, **body):  # noqa: F811
    return client.post(f"{API}/conversations/{cid}/route", headers=head, json=body)


def test_assign_transfer_and_return_to_queue(client, admin, team):  # noqa: F811
    h, ids = team
    cid = new_conversation(client, admin, "+237699000001")
    r = route(client, h["one"], cid, user_id=ids["two"], priority="high")
    assert r.status_code == 200, r.text
    assert (r.json()["status"], r.json()["control"], r.json()["priority"], r.json()["assigned_user_id"]) == ("assigned", "human", "high", ids["two"])
    notes = client.get(f"{API}/notifications", headers=h["two"]).json()["items"]
    assert any(n["link"] == f"/inbox?id={cid}" for n in notes)
    # Someone else's conversation: an agent may not move it, a supervisor may.
    assert route(client, h["one"], cid, user_id=ids["one"]).status_code == 409
    assert route(client, h["boss"], cid, user_id=None).json()["status"] == "awaiting_human"
    thread = client.get(f"{API}/conversations/{cid}", headers=admin).json()
    assert any("returned the conversation to the queue" in m["body"] for m in thread["messages"])


def test_priority_alone_keeps_the_owner_and_bad_targets_are_refused(client, admin, team):  # noqa: F811
    h, ids = team
    cid = new_conversation(client, admin, "+237699000002")
    r = route(client, h["one"], cid, priority="urgent")
    assert r.json()["control"] == "ai" and r.json()["assigned_user_id"] is None
    assert route(client, h["one"], cid, user_id=ids["viewer"]).status_code == 422
    assert route(client, h["one"], cid, department_id="nope").status_code == 422
    assert route(client, h["viewer"], cid, priority="low").status_code == 403
    assert client.post(f"{API}/conversations/{cid}/resolve", headers=h["one"]).status_code == 200
    assert route(client, h["one"], cid, priority="low").status_code == 409


def test_assist_uses_only_the_record_and_published_documents(client, admin, team):  # noqa: F811
    h, _ = team
    cid = new_conversation(client, admin, "+237699000003")
    body = client.get(f"{API}/conversations/{cid}/assist", headers=h["one"]).json()
    assert body["summary"]["patient_messages"] == 1 and body["summary"]["recent"] == ["What are your opening hours?"]
    assert body["suggestions"] and all(s["source"] and s["text"] for s in body["suggestions"])
    assert client.get(f"{API}/conversations/{cid}/assist", headers=h["viewer"]).status_code == 403
    assignees = client.get(f"{API}/assignees", headers=h["one"]).json()["items"]
    assert assignees and all("email" not in a for a in assignees)
