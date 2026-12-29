"""A general price question lists the approved prices; it no longer hands the patient to staff."""
from tests.test_api import API, admin, client  # noqa: F401


def test_general_price_question_gets_the_price_list(client, admin):  # noqa: F811
    r = client.post(f"{API}/ai/playground", headers=admin, json={"text": "What are your prices?", "session": "pl1"}).json()
    assert r["intent"] == "price" and not r["escalated"], r
    assert "FCFA" in r["reply"] or "assessment" in r["reply"].lower(), r
