"""A general price question lists the approved prices; it no longer hands the patient to staff."""
from tests.test_api import API, admin, client  # noqa: F401


def test_general_price_question_gets_the_price_list(client, admin):  # noqa: F811
    r = client.post(f"{API}/ai/playground", headers=admin, json={"text": "What are your prices?", "session": "pl1"}).json()
    assert r["intent"] == "price" and not r["escalated"], r
    assert "FCFA" in r["reply"] or "assessment" in r["reply"].lower(), r


def test_advanced_ai_agent_exists_and_can_be_switched_off(client, admin):  # noqa: F811
    agents = client.get(f"{API}/ai/agents", headers=admin).json()["items"]
    adv = [a for a in agents if a["name"] == "Advanced AI Agent"]
    assert len(adv) == 1 and adv[0]["is_active"] and adv[0]["system_instructions"] and "get_consultation_price" in adv[0]["tools"]
    r = client.post(f"{API}/ai/playground", headers=admin, json={"text": "tell me about your hospital", "session": "adv1"}).json()
    assert "agent:advanced" in (r.get("steps") or []) or r.get("agent") == "advanced", r
    off = client.patch(f"{API}/ai/agents/{adv[0]['id']}", headers=admin, json={"is_active": False})
    assert off.status_code == 200
    r2 = client.post(f"{API}/ai/playground", headers=admin, json={"text": "tell me about your hospital", "session": "adv2"}).json()
    assert r2.get("agent") != "advanced"
    client.patch(f"{API}/ai/agents/{adv[0]['id']}", headers=admin, json={"is_active": True})
