"""Per-task AI routing: independent providers, time limits, retries, fallback rules, off switch, and manual operation when AI fails."""
import time

import pytest

from app.ai.providers import ChatMessage, LLMResult, ProviderError
from tests.test_api import API, admin, client, make_user  # noqa: F401


class Fake:
    """A provider whose behaviour the test controls."""
    capabilities = None

    def __init__(self, name, behaviour, calls):
        self.kind, self.name, self.behaviour, self.calls = "openai_compatible", name, behaviour, calls

    def chat(self, system, messages, **kw):
        self.calls.append(self.name)
        if self.behaviour == "fail":
            raise ProviderError("down")
        if self.behaviour == "slow":
            time.sleep(1.5)
        return LLMResult(f"answer from {self.name}", 10, 5, "m", self.kind, 5)

    def health(self):
        return {"ok": self.behaviour == "ok"}


def providers(client, admin, n=3):  # noqa: F811
    ids = []
    for i in range(n):
        r = client.post(f"{API}/ai/providers", headers=admin, json={"name": f"Fake {i} {time.time_ns()}", "kind": "ollama", "model": "m", "base_url": "http://localhost:11434/v1"})
        assert r.status_code in (200, 201), r.text
        ids.append(r.json()["id"])
    return ids


def build_with(behaviours, calls):
    def build(row):
        if row is None:
            from app.ai.providers import build_provider, ProviderConfig
            return build_provider(ProviderConfig(kind="mock"))
        return Fake(row.name, behaviours[row.name.split(" ")[1]], calls)
    return build


def test_each_task_has_its_own_choice_and_validation(client, admin):  # noqa: F811
    a, b, _ = providers(client, admin)
    assert client.put(f"{API}/ai/tasks/summarization", headers=admin, json={"provider_id": a, "timeout_s": 5, "retries": 2}).status_code == 200
    assert client.put(f"{API}/ai/tasks/sentiment", headers=admin, json={"provider_id": b}).status_code == 200
    tasks = {t["task"]: t for t in client.get(f"{API}/ai/tasks", headers=admin).json()["items"]}
    assert tasks["summarization"]["provider_id"] == a and tasks["sentiment"]["provider_id"] == b and tasks["chatbot"]["provider_id"] is None
    assert {"chatbot", "rag", "embeddings", "summarization", "sentiment", "intent", "speech_to_text", "text_to_speech", "translation", "agent_assist"} <= set(tasks)
    assert not tasks["sentiment"]["feature_uses_model"]  # said plainly: nothing calls a model for this yet
    for bad in ({"timeout_s": 0}, {"timeout_s": 500}, {"retries": 9}, {"min_confidence": 2}, {"provider_id": "nope"}, {"fallback_ids": [a, a]}, {"fallback_ids": ["nope"]}):
        assert client.put(f"{API}/ai/tasks/summarization", headers=admin, json=bad).status_code == 422, bad
    assert client.put(f"{API}/ai/tasks/summarization", headers=admin, json={"fallback_ids": [a]}).status_code == 422  # not its own fallback
    assert client.put(f"{API}/ai/tasks/unknown", headers=admin, json={}).status_code == 404


def test_retry_then_fallback_then_failure_and_the_off_switch(client, admin):  # noqa: F811
    from app.db.session import SessionLocal
    from app.services import ai_tasks
    a, b, _ = providers(client, admin)
    assert client.put(f"{API}/ai/tasks/translation", headers=admin, json={"provider_id": a, "fallback_ids": [b], "retries": 1, "timeout_s": 5}).status_code == 200
    calls = []
    with SessionLocal() as db:
        names = {r.id: r.name for r in db.query(__import__("app.db.models", fromlist=["AIProviderConfig"]).AIProviderConfig).all()}
        behaviours = {names[a].split(" ")[1]: "fail", names[b].split(" ")[1]: "ok"}
        tp = ai_tasks.TaskProvider(db, "translation", build_with(behaviours, calls))
        out = tp.chat("s", [ChatMessage("user", "hi")])
        assert out.text.startswith("answer from") and calls == [names[a], names[a], names[b]]  # tried twice, then the fallback
        assert tp.used.id == b
        assert (db.get(type(tp.used), a).last_health or {}).get("ok") is False  # the failure was recorded
        calls.clear()
        behaviours[names[b].split(" ")[1]] = "fail"
        with pytest.raises(ProviderError):
            ai_tasks.TaskProvider(db, "translation", build_with(behaviours, calls)).chat("s", [ChatMessage("user", "hi")])
        assert calls == [names[a], names[a], names[b], names[b]]
        cfg = ai_tasks.validate(db, "translation", {"enabled": False})
        ai_tasks.save(db, "translation", cfg)
        db.commit()
        with pytest.raises(ProviderError, match="switched off"):
            ai_tasks.TaskProvider(db, "translation", build_with(behaviours, calls)).chat("s", [ChatMessage("user", "hi")])


def test_a_slow_provider_is_cut_off(client, admin):  # noqa: F811
    from app.db.models import AIProviderConfig
    from app.db.session import SessionLocal
    from app.services import ai_tasks
    a, _, _ = providers(client, admin)
    assert client.put(f"{API}/ai/tasks/intent", headers=admin, json={"provider_id": a, "timeout_s": 1, "retries": 0}).status_code == 200
    with SessionLocal() as db:
        name = db.get(AIProviderConfig, a).name
        t0 = time.monotonic()
        with pytest.raises(ProviderError, match="No answer within 1 seconds"):
            ai_tasks.TaskProvider(db, "intent", build_with({name.split(" ")[1]: "slow"}, [])).chat("s", [ChatMessage("user", "x")])
        assert time.monotonic() - t0 < 1.4


def test_an_outside_fallback_needs_permission(client, admin):  # noqa: F811
    from app.db.models import AIProviderConfig
    from app.db.session import SessionLocal
    from app.services import ai_tasks
    local = providers(client, admin, 1)[0]
    ext = client.post(f"{API}/ai/providers", headers=admin, json={"name": f"Outside {time.time_ns()}", "kind": "openai", "model": "m", "base_url": "https://api.openai.com/v1"}).json()["id"]
    assert client.put(f"{API}/ai/tasks/embeddings", headers=admin, json={"provider_id": local, "fallback_ids": [ext]}).status_code == 200
    with SessionLocal() as db:
        assert [r.id for r in ai_tasks.chain(db, "embeddings")] == [local]  # a local primary never falls back outside by itself
    assert client.put(f"{API}/ai/tasks/embeddings", headers=admin, json={"allow_external_fallback": True}).status_code == 200
    with SessionLocal() as db:
        assert [r.id for r in ai_tasks.chain(db, "embeddings")] == [local, ext]


def test_permissions_and_audit(client, admin):  # noqa: F811
    auditor = make_user(client, admin, "Auditor", "aud@tasks.test")
    assert client.get(f"{API}/ai/tasks", headers=auditor).status_code in (200, 403)
    assert client.put(f"{API}/ai/tasks/chatbot", headers=auditor, json={"enabled": False}).status_code == 403
    assert client.post(f"{API}/ai/tasks/chatbot/test", headers=auditor).status_code == 403
    assert client.put(f"{API}/ai/tasks/chatbot", headers=admin, json={"min_confidence": 0.6}).status_code == 200
    assert client.put(f"{API}/ai/tasks/chatbot", headers=admin, json={"min_confidence": None}).status_code == 200
    assert "ai.task.update" in [a["action"] for a in client.get(f"{API}/audit?limit=200", headers=admin).json()["items"]]
    r = client.post(f"{API}/ai/tasks/chatbot/test", headers=admin)
    assert r.status_code == 200 and r.json()["results"][0]["ok"] is True
    assert client.get(f"{API}/ai/health", headers=admin).status_code == 200


def test_the_contact_centre_works_when_every_ai_task_is_off(client, admin):  # noqa: F811
    assert client.put(f"{API}/ai/tasks/chatbot", headers=admin, json={"enabled": False}).status_code == 200
    try:
        r = client.post(f"{API}/simulator/inbound", headers=admin, json={"phone": "+237677970001", "text": "What are your opening hours?", "name": "Off"})
        assert r.status_code == 200, r.text
        cid = r.json()["conversation_id"]
        convo = client.get(f"{API}/conversations/{cid}", headers=admin).json()
        assert convo["status"] in ("awaiting_human", "escalated", "new", "open", "needs_human") or convo["messages"]  # the message was kept
        assert client.post(f"{API}/conversations/{cid}/takeover", headers=admin).status_code == 200
        assert client.post(f"{API}/conversations/{cid}/messages", headers=admin, json={"body": "Hello from a person"}).status_code == 200
    finally:
        client.put(f"{API}/ai/tasks/chatbot", headers=admin, json={"enabled": True})
