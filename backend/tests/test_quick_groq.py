from tests.test_api import API, admin, client  # noqa: F401


def test_one_click_groq_can_become_the_default_for_everything(client, admin):  # noqa: F811
    r = client.post(f"{API}/ai/providers/quick/groq", headers=admin, json={"model": "openai/gpt-oss-120b", "use_for": "all", "make_default": True})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["is_default"] is True and body["assigned"]
    again = client.post(f"{API}/ai/providers/quick/groq", headers=admin, json={"model": "openai/gpt-oss-20b", "use_for": "all", "make_default": True})
    assert again.status_code == 200, again.text
    rows = client.get(f"{API}/ai/providers", headers=admin).json()
    items = rows if isinstance(rows, list) else rows.get("items", rows)
    assert sum(1 for p in items if p["is_default"]) == 1
