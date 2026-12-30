"""Sending through an e-mail company's web interface when the SMTP ports are blocked."""
import smtplib
from email.message import EmailMessage
from types import SimpleNamespace

import pytest

from app.services import mail


def message():
    m = EmailMessage()
    m["From"], m["To"], m["Subject"] = "MICEI <info@micei.org>", "patient@example.com", "Your appointment"
    m.set_content("Plain text")
    m.add_alternative("<p>Rich text</p>", subtype="html")
    m.add_attachment(b"%PDF-1.4", maintype="application", subtype="pdf", filename="map.pdf")
    return m


def fake(monkeypatch, status=201, text="{}"):
    sent = {}

    def post(url, json=None, headers=None, timeout=None):
        sent.update(url=url, json=json, headers=headers)
        return SimpleNamespace(status_code=status, text=text)
    monkeypatch.setattr("httpx.post", post)
    return sent


def test_brevo_message_has_sender_recipient_html_and_attachment(monkeypatch):
    sent = fake(monkeypatch)
    mail.ApiMailSession("brevo", "k", 5).send_message(message(), to_addrs=["patient@example.com", "hidden@example.com"])
    j = sent["json"]
    assert sent["url"].endswith("/v3/smtp/email") and sent["headers"] == {"api-key": "k"}
    assert j["sender"] == {"email": "info@micei.org", "name": "MICEI"} and j["to"] == [{"email": "patient@example.com"}]
    assert j["htmlContent"] == "<p>Rich text</p>\n" and j["attachment"][0]["name"] == "map.pdf" and j["bcc"] == [{"email": "hidden@example.com"}]


def test_resend_message_shape(monkeypatch):
    sent = fake(monkeypatch)
    mail.ApiMailSession("resend", "k", 5).send_message(message(), to_addrs=["patient@example.com"])
    j = sent["json"]
    assert sent["headers"] == {"Authorization": "Bearer k"} and j["from"] == "MICEI <info@micei.org>" and j["to"] == ["patient@example.com"] and "bcc" not in j


def test_a_refusal_is_reported_not_hidden(monkeypatch):
    fake(monkeypatch, status=422, text="sender not verified")
    with pytest.raises(smtplib.SMTPException, match="422"):
        mail.ApiMailSession("brevo", "k", 5).send_message(message(), to_addrs=["patient@example.com"])


def test_the_key_check_and_open_smtp_choice(monkeypatch):
    monkeypatch.setattr("httpx.get", lambda url, headers=None, timeout=None: SimpleNamespace(status_code=401, text="bad", raise_for_status=lambda: None))
    with pytest.raises(smtplib.SMTPAuthenticationError):
        mail.ApiMailSession("brevo", "k", 5).ehlo()
    monkeypatch.setattr(mail.get_settings(), "email_api_key", "k")
    assert isinstance(mail.open_smtp(SimpleNamespace(smtp_host="api:brevo"), 5), mail.ApiMailSession)
    with pytest.raises(smtplib.SMTPException):
        mail.ApiMailSession("nobody", "k", 5)


def test_a_rejected_key_is_explained_in_the_connection_test(monkeypatch):
    from app.services.diagnostics import _explain
    monkeypatch.setattr("httpx.get", lambda url, headers=None, timeout=None: SimpleNamespace(status_code=401, text='{"message":"Key not found"}', raise_for_status=lambda: None))
    try:
        mail.ApiMailSession("brevo", "k", 5).ehlo()
    except smtplib.SMTPAuthenticationError as exc:
        text = _explain(exc)
    assert "Key not found" in text and "xkeysib" in text and "Authorised IPs" in text


def test_a_refusal_from_the_web_service_is_recorded_in_words_not_as_unknown(monkeypatch):
    import httpx
    from app.core.config import get_settings
    s = get_settings()
    monkeypatch.setattr(s, "smtp_host", "api:brevo")
    monkeypatch.setattr(s, "smtp_from", "info@micei.org")
    monkeypatch.setattr(s, "email_api_key", "k")
    monkeypatch.setattr(httpx, "post", lambda *a, **k: SimpleNamespace(status_code=400, text='{"message":"Sender is not valid"}'))
    msg = mail.Mime()
    msg["From"], msg["To"], msg["Subject"] = "info@micei.org", "x@example.org", "Hi"
    msg.set_content("hello")
    out = mail.smtp_send(msg, ["x@example.org"])
    assert out["status"] == "failed" and "Sender is not valid" in out["error"] and "400" in out["error"]
