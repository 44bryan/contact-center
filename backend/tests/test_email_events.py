import base64
from types import SimpleNamespace

from app.core.config import get_settings
from app.db.models import Contact, Delivery, EmailSuppression, Newsletter
from app.db.session import SessionLocal
from tests.test_api import API, client  # noqa: F401

SECRET = "a-long-enough-test-secret"
AUTH = {"Authorization": f"Bearer {SECRET}"}


def _sent_newsletter(message_id: str, email: str):
    with SessionLocal() as db:
        n = Newsletter(name="Reports test", subject="Hi", status="sent", sent_count=1)
        c = Contact(display_name="Pat", email=email)
        db.add_all([n, c])
        db.flush()
        db.add(Delivery(kind="newsletter", target_id=n.id, contact_id=c.id, channel="email", status="sent", external_id=message_id))
        db.commit()
        return n.id


def test_reports_are_off_without_a_secret_and_refused_with_a_wrong_one(client, monkeypatch):  # noqa: F811
    monkeypatch.setattr(get_settings(), "email_webhook_secret", "")
    assert client.post(f"{API}/public/email-events", json={"event": "delivered"}, headers=AUTH).status_code == 404
    monkeypatch.setattr(get_settings(), "email_webhook_secret", SECRET)
    assert client.post(f"{API}/public/email-events", json={"event": "delivered"}).status_code == 401
    assert client.post(f"{API}/public/email-events", json={"event": "delivered"}, headers={"Authorization": "Bearer nope"}).status_code == 401
    basic = base64.b64encode(f"brevo:{SECRET}".encode()).decode()
    assert client.post(f"{API}/public/email-events", json={"event": "delivered"}, headers={"Authorization": f"Basic {basic}"}).status_code == 200


def test_a_hard_bounce_marks_the_delivery_and_stops_further_mail(client, monkeypatch):  # noqa: F811
    monkeypatch.setattr(get_settings(), "email_webhook_secret", SECRET)
    nid = _sent_newsletter("<bounce-1@relay>", "gone@example.org")
    report = {"event": "hard_bounce", "email": "gone@example.org", "message-id": "<bounce-1@relay>"}
    for _ in range(2):  # reports may repeat
        assert client.post(f"{API}/public/email-events", json=report, headers=AUTH).status_code == 200
    with SessionLocal() as db:
        n = db.get(Newsletter, nid)
        assert (n.sent_count, n.bounced_count) == (0, 1)
        assert db.query(EmailSuppression).filter_by(email="gone@example.org", reason="bounced").count() == 1


def test_a_late_failure_does_not_undo_a_delivery(client, monkeypatch):  # noqa: F811
    monkeypatch.setattr(get_settings(), "email_webhook_secret", SECRET)
    nid = _sent_newsletter("<ok-1@relay>", "here@example.org")
    for event in ("delivered", "blocked"):
        client.post(f"{API}/public/email-events", json={"event": event, "email": "here@example.org", "message-id": "<ok-1@relay>"}, headers=AUTH)
    with SessionLocal() as db:
        row = db.query(Delivery).filter_by(target_id=nid).one()
        assert (row.status, row.receipt) == ("sent", "delivered")


def test_the_web_mail_service_id_is_kept(monkeypatch):
    import httpx
    from app.services import mail
    from email.message import EmailMessage
    monkeypatch.setattr(httpx, "post", lambda *a, **k: SimpleNamespace(status_code=201, text="", json=lambda: {"messageId": "<id-9@relay>"}))
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = "a@example.org", "b@example.org", "x"
    msg.set_content("y")
    session = mail.ApiMailSession("brevo", "k", 5)
    session.send_message(msg)
    assert session.last_id == "<id-9@relay>"
