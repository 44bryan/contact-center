"""Cost reporting: estimates and typed-in invoices stay apart, nothing is invented, budget alerts fire once, permissions hold."""
from tests.test_api import API, admin, client, make_user  # noqa: F401  (sets the test environment first)


def test_usage_comes_from_recorded_calls_only(client, admin):  # noqa: F811
    from app.db.models import AIUsageRecord
    from app.db.session import SessionLocal
    with SessionLocal() as db:
        for i, lat in enumerate((100, 200, 300, 400, 5000)):
            db.add(AIUsageRecord(provider="ollama", model="llama-x", input_tokens=100, output_tokens=50, latency_ms=lat, est_cost_usd=0.01, task="chatbot"))
        db.add(AIUsageRecord(provider="ollama", model="llama-x", input_tokens=10, output_tokens=5, latency_ms=50, est_cost_usd=0.0, task="summarization"))
        db.add(AIUsageRecord(provider="ollama", model="llama-x", input_tokens=999, output_tokens=999, latency_ms=1, est_cost_usd=9.0, task="chatbot", is_test=True))  # playground
        db.commit()
    u = client.get(f"{API}/costs/usage?days=7", headers=admin).json()
    row = next(r for r in u["by_provider_model"] if r["model"] == "llama-x")
    assert row["requests"] == 6 and row["input_tokens"] == 510 and abs(row["est_cost_usd"] - 0.05) < 1e-9  # test traffic is left out
    assert row["latency_p95_ms"] == 5000 and u["is_estimate"] is True
    assert {t["task"] for t in u["by_task"]} >= {"chatbot", "summarization"}
    assert len(u["requests_per_day"]) == 8 and sum(d["requests"] for d in u["requests_per_day"]) == u["requests"]


def test_billed_and_estimated_amounts_are_kept_apart(client, admin):  # noqa: F811
    from datetime import date
    p = date.today().strftime("%Y-%m")
    base = {"category": "whatsapp", "period": p, "amount": 12.5, "currency": "USD"}
    assert client.post(f"{API}/costs/entries", headers=admin, json={**base, "kind": "billed"}).status_code == 422  # a bill needs a reference
    assert client.post(f"{API}/costs/entries", headers=admin, json={**base, "kind": "billed", "reference": "INV-1001"}).status_code == 201
    assert client.post(f"{API}/costs/entries", headers=admin, json={**base, "category": "infrastructure", "kind": "estimate", "amount": 6000, "currency": "XAF", "reference": "server share"}).status_code == 201
    for bad in ({"amount": -1}, {"amount": 0}, {"period": "2026-13"}, {"category": "nonsense"}):
        assert client.post(f"{API}/costs/entries", headers=admin, json={**base, "kind": "estimate", **bad}).status_code == 422
    m = client.get(f"{API}/costs/monthly?months=3", headers=admin).json()
    this = next(x for x in m["months"] if x["period"] == p)
    assert this["billed_usd"] >= 12.5 and this["by_category"]["whatsapp"]["billed_usd"] >= 12.5
    assert this["by_category"]["infrastructure"]["estimated_usd"] > 0 and this["by_category"]["infrastructure"]["billed_usd"] == 0
    other = [x for x in m["months"] if x["period"] != p]
    assert all(x["billed_usd"] == 0 and x["estimated_usd"] == 0 for x in other)  # an empty month stays empty
    assert "calculation" in m["note"] or "calculated" in m["note"]
    eid = client.get(f"{API}/costs/entries?period={p}", headers=admin).json()["items"][0]["id"]
    assert client.delete(f"{API}/costs/entries/{eid}", headers=admin).status_code == 200
    actions = [a["action"] for a in client.get(f"{API}/audit?limit=200", headers=admin).json()["items"]]
    assert "costs.entry.add" in actions and "costs.entry.delete" in actions


def test_only_finance_or_settings_may_type_in_costs(client, admin):  # noqa: F811
    exec_ = make_user(client, admin, "Read-only Executive", "exec@costs.test")
    assert client.get(f"{API}/costs/usage", headers=exec_).status_code == 200
    assert client.post(f"{API}/costs/entries", headers=exec_, json={"category": "email", "period": "2026-01", "kind": "estimate", "amount": 1}).status_code == 403
    fin = make_user(client, admin, "Finance Manager", "fin@costs.test")
    assert client.post(f"{API}/costs/entries", headers=fin, json={"category": "email", "period": "2026-01", "kind": "estimate", "amount": 1}).status_code == 201
    agent = make_user(client, admin, "Contact Centre Agent", "agent@costs.test")
    assert client.get(f"{API}/costs/usage", headers=agent).status_code == 403


def test_the_budget_alert_is_sent_once_a_month(client, admin):  # noqa: F811
    from app.db.models import AIUsageRecord, Notification
    from app.db.session import SessionLocal
    from app.services.ai_control import run_budget_alert
    client.put(f"{API}/costs/budget", headers=admin, json={"monthly_budget_usd": 1.0, "budget_alert_percent": 50})
    with SessionLocal() as db:
        db.add(AIUsageRecord(provider="x", model="y", est_cost_usd=0.9, task="chatbot"))
        db.commit()
        assert run_budget_alert(db)["budget_alerts"] >= 1
        assert run_budget_alert(db)["budget_alerts"] == 0  # not again this month
        assert db.query(Notification).filter(Notification.kind == "budget_warning").count() >= 1
    client.put(f"{API}/costs/budget", headers=admin, json={"monthly_budget_usd": 0, "budget_alert_percent": 80})
