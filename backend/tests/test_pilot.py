"""Controlled pilot mode: only the test list can ever be written to, and everyone can see the system is a pilot."""
from types import SimpleNamespace

from tests.test_api import API, admin, client  # noqa: F401


def test_off_by_default_and_banner_hidden(client, admin, monkeypatch):  # noqa: F811
    monkeypatch.delenv("PILOT_MODE", raising=False)
    assert client.get(f"{API}/auth/me", headers=admin).json()["pilot"] == {"enabled": False, "banner": "", "test_phones": 0, "test_emails": 0}


def test_banner_and_counts_when_on(client, admin, monkeypatch):  # noqa: F811
    monkeypatch.setenv("PILOT_MODE", "true")
    monkeypatch.setenv("PILOT_ALLOWED_PHONES", "+237 600 000 001")
    monkeypatch.setenv("PILOT_ALLOWED_EMAILS", "Tester@Example.test")
    p = client.get(f"{API}/auth/me", headers=admin).json()["pilot"]
    assert p["enabled"] and "PILOT" in p["banner"] and p["test_phones"] == 1 and p["test_emails"] == 1


def test_only_listed_recipients_pass(monkeypatch):
    from app.core import pilot
    monkeypatch.setenv("PILOT_MODE", "1")
    monkeypatch.setenv("PILOT_ALLOWED_PHONES", "+237600000001")
    monkeypatch.setenv("PILOT_ALLOWED_EMAILS", "tester@example.test")
    assert pilot.phone_ok("+237 600-000-001") and not pilot.phone_ok("+237677000000") and not pilot.phone_ok("")
    assert pilot.email_ok("TESTER@example.test") and not pilot.email_ok("patient@example.test")
    assert pilot.blocked("phone", "+237677000000")["error"].startswith("Blocked by pilot mode")
    monkeypatch.delenv("PILOT_MODE")
    assert pilot.phone_ok("+237677000000") and pilot.blocked("email", "anyone@x.test") is None


def test_the_provider_senders_refuse_before_any_network_call(monkeypatch):
    from app.channels.voice import HttpSmsSender, SmtpEmailSender
    from app.channels.whatsapp import WhatsAppCloudSender
    monkeypatch.setenv("PILOT_MODE", "true")
    monkeypatch.setenv("PILOT_ALLOWED_PHONES", "")
    monkeypatch.setenv("PILOT_ALLOWED_EMAILS", "")
    import httpx

    def boom(*a, **k):
        raise AssertionError("a network call was attempted")
    monkeypatch.setattr(httpx, "post", boom)
    monkeypatch.setattr("smtplib.SMTP", boom)
    assert WhatsAppCloudSender("t", "1", "v20.0").send_text("+237677000000", "hi")["status"] == "failed"
    assert WhatsAppCloudSender("t", "1", "v20.0").send_template("+237677000000", "x", "en")["status"] == "failed"
    assert HttpSmsSender("https://sms.example.test/send", "t").send_text("+237677000000", "hi")["status"] == "failed"
    assert SmtpEmailSender("smtp.example.test", 587, "u", "p", "from@x.test").send("someone@example.test", "s", "b")["status"] == "failed"


def test_bulk_send_goes_to_the_test_list_only(monkeypatch):
    from app.services import outbound
    monkeypatch.setattr(outbound, "live_allowed", lambda: True)
    monkeypatch.setenv("PILOT_MODE", "true")
    monkeypatch.setenv("PILOT_ALLOWED_PHONES", "+237600000001")
    monkeypatch.setenv("PILOT_ALLOWED_EMAILS", "")
    stranger = SimpleNamespace(is_synthetic=False, phone="+237677000000", email="p@x.test")
    r = outbound.transmit("sms", stranger, "", "hello", "campaign", SimpleNamespace(id="x"))
    assert r["status"] == "simulated" and "pilot" in r["error"]
    r = outbound.transmit("email", stranger, "s", "hello", "campaign", SimpleNamespace(id="x"))
    assert r["status"] == "simulated"


def test_sms_bulk_path_uses_a_real_method():
    from app.channels.voice import HttpSmsSender
    assert hasattr(HttpSmsSender, "send_text") and not hasattr(HttpSmsSender, "send")  # the bulk path once called a method that does not exist
