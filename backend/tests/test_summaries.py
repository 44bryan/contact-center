"""Saved conversation summaries: made at handover and closing, versioned, editable, audited, permissioned."""
from tests.test_api import API, admin, client, make_user  # noqa: F401


def say(client, admin, phone, text):  # noqa: F811
    r = client.post(f"{API}/simulator/inbound", headers=admin, json={"phone": phone, "text": text, "name": "Summary Test"})
    assert r.status_code == 200, r.text
    return r.json()["conversation_id"]


def summary(client, head, cid, **p):  # noqa: F811
    r = client.get(f"{API}/conversations/{cid}/summary", params=p, headers=head)
    assert r.status_code == 200, r.text
    return r.json()


def test_a_handover_makes_a_summary_with_every_part(client, admin):  # noqa: F811
    cid = say(client, admin, "+237677960001", "Can I speak to a person please? My number is +237677960001")
    s = summary(client, admin, cid)["current"]
    assert s and s["trigger"] == "handover" and s["version"] == 1 and s["generated_by"] == "rules"
    assert set(s["sections"]) == {"reason_for_contact", "main_enquiries", "information_provided", "pending_requests", "actions_completed", "escalation_reason", "recommended_follow_up"}
    assert "+237677960001" not in str(s["sections"]) and "[phone]" in str(s["sections"])  # numbers are masked
    assert s["sections"]["escalation_reason"] != "None"
    assert "not verified" in s["notice"]
    assert s["created_at"] and s["updated_at"]


def test_resolving_adds_a_closing_version_and_never_twice(client, admin):  # noqa: F811
    cid = say(client, admin, "+237677960002", "I need to speak to a human")
    client.post(f"{API}/conversations/{cid}/takeover", headers=admin)
    client.post(f"{API}/conversations/{cid}/messages", headers=admin, json={"body": "Hello, how can I help?"})
    client.post(f"{API}/conversations/{cid}/resolve", headers=admin)
    data = summary(client, admin, cid, include_history=True)
    assert data["current"]["trigger"] == "closing" and data["versions"] >= 2
    assert any("resolved" in x.lower() for x in data["current"]["sections"]["actions_completed"])
    assert any(h["trigger"] == "handover" for h in data["history"])


def test_staff_edit_makes_a_new_version_and_keeps_the_old(client, admin):  # noqa: F811
    cid = say(client, admin, "+237677960003", "Talk to a person")
    before = summary(client, admin, cid)["current"]
    sections = dict(before["sections"], reason_for_contact="Wants to move an appointment")
    r = client.put(f"{API}/conversations/{cid}/summary", headers=admin, json={"sections": sections, "narrative": "Checked by phone."})
    assert r.status_code == 200 and r.json()["generated_by"] == "staff" and r.json()["version"] == before["version"] + 1
    data = summary(client, admin, cid, include_history=True)
    assert data["current"]["sections"]["reason_for_contact"] == "Wants to move an appointment"
    assert any(h["version"] == before["version"] for h in data["history"])
    bad = client.put(f"{API}/conversations/{cid}/summary", headers=admin, json={"sections": dict(sections, main_enquiries="not a list")})
    assert bad.status_code == 422
    regen = client.post(f"{API}/conversations/{cid}/summary/regenerate", headers=admin)
    assert regen.status_code == 200 and regen.json()["trigger"] == "regenerated" and regen.json()["version"] == before["version"] + 2
    actions = [a["action"] for a in client.get(f"{API}/audit?limit=200", headers=admin).json()["items"]]
    assert "summary.edit" in actions and "summary.regenerate" in actions


def test_permissions_are_enforced_by_the_api(client, admin):  # noqa: F811
    cid = say(client, admin, "+237677960004", "Talk to a person")
    auditor = make_user(client, admin, "Auditor", "aud@summary.test")
    assert client.get(f"{API}/conversations/{cid}/summary", headers=auditor).status_code == 200  # may read
    assert client.put(f"{API}/conversations/{cid}/summary", headers=auditor, json={"sections": {}}).status_code == 403
    assert client.post(f"{API}/conversations/{cid}/summary/regenerate", headers=auditor).status_code == 403
    nobody = make_user(client, admin, "Knowledge Base Manager", "kb@summary.test")
    assert client.get(f"{API}/conversations/{cid}/summary", headers=nobody).status_code == 403
    assert client.get(f"{API}/conversations/nope/summary", headers=admin).status_code == 404


def test_playground_conversations_get_no_automatic_summary(client, admin):  # noqa: F811
    r = client.post(f"{API}/ai/playground", headers=admin, json={"message": "Talk to a person please"})
    if r.status_code == 200 and r.json().get("conversation_id"):
        assert summary(client, admin, r.json()["conversation_id"])["current"] is None
