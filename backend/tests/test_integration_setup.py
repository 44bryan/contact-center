"""The setup centre: honest status, safe tests, masked secrets, worker heartbeat, permissions."""
import json

from tests.test_api import API, admin, client, make_user  # noqa: F401


def test_status_lists_everything_and_never_returns_a_secret(client, admin):  # noqa: F811
    r = client.get(f"{API}/integrations/status", headers=admin)
    assert r.status_code == 200
    items = {i["key"]: i for i in r.json()["items"]}
    assert {"ai", "whatsapp", "email", "sms", "voice", "ehr", "backup", "worker", "database", "webhooks", "speech"} <= set(items)
    for it in items.values():
        assert {"health", "setup_steps", "last_test", "last_error", "can_test"} <= set(it)
    body = json.dumps(r.json())
    for secret in ("test-secret", "verify-me", "aGVsbG8taGVsbG8t"):  # the values the test server was started with
        assert secret not in body


def test_tests_are_safe_honest_and_remembered(client, admin):  # noqa: F811
    db = client.post(f"{API}/integrations/database/test", headers=admin).json()
    assert db["ok"] is not None and db["steps"][0]["name"] == "Database answers"
    em = client.post(f"{API}/integrations/email/test", headers=admin).json()
    assert em["ok"] is False and "SMTP_HOST" in json.dumps(em)  # not configured here: said so, nothing was attempted
    wa = client.post(f"{API}/integrations/whatsapp/test", headers=admin).json()
    assert wa["ok"] is False and any("Skipped" in s["detail"] for s in wa["steps"])  # no call to Meta without every value
    sms = client.post(f"{API}/integrations/sms/test", headers=admin).json()
    assert sms["ok"] is False and any(s["ok"] is None for s in sms["steps"])
    ai = client.post(f"{API}/integrations/ai/test", headers=admin).json()
    assert ai["ok"] is False and "mock" in json.dumps(ai).lower()
    items = {i["key"]: i for i in client.get(f"{API}/integrations/status", headers=admin).json()["items"]}
    assert items["email"]["health"] == "failing" and items["email"]["last_error"] and items["database"]["last_test"]["at"]
    assert client.post(f"{API}/integrations/unknown/test", headers=admin).status_code == 404


def test_the_worker_heartbeat_shows_up(client, admin):  # noqa: F811
    from app.db.session import SessionLocal
    from app.services.automation import run_all
    first = client.post(f"{API}/integrations/worker/test", headers=admin).json()
    assert first["ok"] is False  # nothing has run yet in this test server
    with SessionLocal() as db:
        run_all(db)
    second = client.post(f"{API}/integrations/worker/test", headers=admin).json()
    assert second["ok"] is True, second


def test_only_administrators_may_test(client, admin):  # noqa: F811
    agent = make_user(client, admin, "Contact Centre Agent", "agent@setup.test")
    assert client.get(f"{API}/integrations/status", headers=agent).status_code == 403
    assert client.post(f"{API}/integrations/database/test", headers=agent).status_code == 403
    assert "integration.test" in [a["action"] for a in client.get(f"{API}/audit?limit=200", headers=admin).json()["items"]]


def test_plain_smtp_is_refused_for_a_remote_server():
    import smtplib
    import pytest
    from types import SimpleNamespace
    from app.services.mail import open_smtp
    with pytest.raises((smtplib.SMTPException, OSError)):
        open_smtp(SimpleNamespace(smtp_security="none", smtp_host="mail.example.org", smtp_port=25), 1)


def test_speech_voice_and_backup_report_what_is_really_set(client, admin, monkeypatch):  # noqa: F811
    from app.core.config import get_settings
    s = get_settings()
    monkeypatch.setattr(s, "stt_api_url", "")
    monkeypatch.setattr(s, "stt_api_key", "")
    monkeypatch.setattr(s, "voice_provider", "")
    monkeypatch.setattr(s, "backup_key", "")
    items = {i["key"]: i for i in client.get(f"{API}/integrations/status", headers=admin).json()["items"]}
    assert items["speech"]["status"] == "not_configured" and "STT_PROVIDER" in " ".join(items["speech"]["missing"])
    assert items["voice"]["name"] == "Telephone calls" and items["voice"]["status"] != "live"
    for key in ("speech", "voice", "backup"):
        r = client.post(f"{API}/integrations/{key}/test", headers=admin)
        assert r.status_code == 200 and r.json()["steps"], key
    assert client.post(f"{API}/integrations/backup/test", headers=admin).json()["ok"] is False   # no key yet
    monkeypatch.setattr(s, "stt_api_url", "https://api.groq.com/openai/v1/audio/transcriptions")
    monkeypatch.setattr(s, "stt_api_key", "k")
    again = {i["key"]: i for i in client.get(f"{API}/integrations/status", headers=admin).json()["items"]}
    assert again["speech"]["status"] == "live"
