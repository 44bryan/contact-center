"""One-click provider setup: the address, type and key name are fixed; only the model is chosen; the key is never read back."""
import pytest

from tests.test_api import API, admin, client  # noqa: F401  (also sets the test environment)


@pytest.fixture(autouse=True)
def _restore_ai_settings():
    yield  # the test database is shared by the whole module run, so put the AI job settings and providers back
    from sqlalchemy import delete
    from app.db.models import AIProviderConfig
    from app.db.session import SessionLocal
    from app.services.common import set_setting
    with SessionLocal() as db:
        set_setting(db, "ai_tasks", {})
        db.execute(delete(AIProviderConfig).where(AIProviderConfig.name == "Groq"))
        db.commit()


def test_groq_quick_setup_assigns_tasks_and_never_returns_the_key(client, admin, monkeypatch):  # noqa: F811
    monkeypatch.setenv("GROQ_API_KEY", "gsk_secret_value_that_must_not_leak")
    r = client.post(f"{API}/ai/providers/quick/groq", headers=admin, json={"model": "llama-3.3-70b-versatile", "use_for": "newsletter"})
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["kind"] == "openai_compatible" and j["base_url"] == "https://api.groq.com/openai/v1" and j["secret_env"] == "GROQ_API_KEY"
    assert j["key_present"] is True and j["assigned"] == ["newsletter"]
    assert "gsk_secret_value_that_must_not_leak" not in r.text
    tasks = client.get(f"{API}/ai/tasks", headers=admin).json()["items"]
    assert next(t for t in tasks if t["task"] == "newsletter")["provider_id"] == j["id"]
    assert next(t for t in tasks if t["task"] == "chatbot")["provider_id"] != j["id"]
    # run again with every chat job: updates the same provider, no duplicate
    r2 = client.post(f"{API}/ai/providers/quick/groq", headers=admin, json={"model": "llama-3.1-8b-instant", "use_for": "all"})
    assert r2.status_code == 200 and r2.json()["id"] == j["id"] and "chatbot" in r2.json()["assigned"]
    names = [p["name"] for p in client.get(f"{API}/ai/providers", headers=admin).json()["items"]]
    assert names.count("Groq") == 1
    assert client.post(f"{API}/ai/providers/quick/nope", headers=admin, json={"model": "x1"}).status_code == 404
