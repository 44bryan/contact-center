"""Staff email: templates, signature, who can be written to, and who can read what was written."""
from tests.test_api import API, admin, client, make_user  # noqa: F401  (also sets the test environment)


def test_compose_sign_and_read_back(client, admin):  # noqa: F811
    from app.db.models import Contact
    from app.db.session import SessionLocal

    one = make_user(client, admin, "Contact Centre Agent", "one@mail.test")
    two = make_user(client, admin, "Contact Centre Agent", "two@mail.test")
    boss = make_user(client, admin, "Contact Centre Supervisor", "boss@mail.test")
    executive = make_user(client, admin, "Read-only Executive", "exec@mail.test")
    with SessionLocal() as db:
        ok = Contact(phone="+237633000001", display_name="Mail Patient", email="p@mail.test")
        refused = Contact(phone="+237633000002", display_name="Mail Refused", email="r@mail.test", email_consent="opted_out")
        db.add_all([ok, refused])
        db.commit()
        ok_id, refused_id = ok.id, refused.id

    template = {"name": "Visit", "subject": "Your visit", "body": "Dear {name},"}
    assert client.post(f"{API}/email/templates", headers=one, json=template).status_code == 403
    assert client.post(f"{API}/email/templates", headers=admin, json=template).status_code == 201
    assert client.post(f"{API}/email/templates", headers=admin, json=template).status_code == 409
    assert client.post(f"{API}/email/templates", headers=admin, json={**template, "name": "X2", "subject": "a\r\nBcc: x@y.z"}).status_code == 422
    assert [t["name"] for t in client.get(f"{API}/email/templates", headers=one).json()["items"]] == ["Visit"]

    found = client.get(f"{API}/email/recipients", headers=one, params={"q": "Mail"}).json()["items"]
    assert [x["id"] for x in found] == [ok_id]
    assert client.get(f"{API}/email/recipients", headers=executive).status_code == 403

    client.put(f"{API}/email/signature", headers=one, json={"body": "Reception"})
    msg = {"contact_id": ok_id, "subject": "Your visit", "body": "See you Friday.", "idempotency_key": "compose-0001"}
    r = client.post(f"{API}/email/messages", headers=one, json=msg)
    assert r.status_code == 201, r.text
    assert r.json()["status"] == "simulated" and r.json()["body"].endswith("-- \nReception")
    assert client.post(f"{API}/email/messages", headers=one, json=msg).json()["id"] == r.json()["id"]
    assert client.post(f"{API}/email/messages", headers=two, json=msg).status_code == 409
    assert client.post(f"{API}/email/messages", headers=one, json={**msg, "contact_id": refused_id, "idempotency_key": "compose-0002"}).status_code == 409

    count = lambda h: client.get(f"{API}/email/messages", headers=h).json()["total"]  # noqa: E731
    assert (count(one), count(two), count(boss)) == (1, 0, 1)


def test_typed_address_for_someone_who_is_not_a_patient(client, admin):  # noqa: F811
    from sqlalchemy import select
    from app.db.models import EmailMessage, EmailSuppression
    from app.db.session import SessionLocal
    r = client.post(f"{API}/email/drafts", headers=admin, json={"to": "Someone.Outside@Example.org", "cc": ["boss@example.org"], "subject": "Hello", "body": "Test"})
    assert r.status_code in (200, 201), r.text
    sent = client.post(f"{API}/email/drafts/{r.json()['id']}/send", headers=admin, json={})
    assert sent.status_code == 200 and sent.json()["address"] == "someone.outside@example.org" and sent.json()["status"] == "simulated", sent.text
    assert client.post(f"{API}/email/drafts", headers=admin, json={"to": "not-an-address", "subject": "x", "body": "y"}).status_code == 422
    with SessionLocal() as db:  # an address that asked to stop is refused, as To and as copy
        db.add(EmailSuppression(email="blocked-typed@example.org", reason="manual", source="test"))
        db.commit()
    assert client.post(f"{API}/email/drafts", headers=admin, json={"to": "blocked-typed@example.org", "subject": "x", "body": "y"}).status_code == 409
    assert client.post(f"{API}/email/drafts", headers=admin, json={"to": "ok@example.org", "bcc": ["blocked-typed@example.org"], "subject": "x", "body": "y"}).status_code == 409
    with SessionLocal() as db:  # leave the shared test database as it was
        from sqlalchemy import delete
        db.execute(delete(EmailSuppression).where(EmailSuppression.email == "blocked-typed@example.org"))
        db.commit()


def test_an_address_typed_after_the_first_autosave_still_reaches_the_draft(client, admin):  # noqa: F811
    """The compose screen saves a draft before the address is chosen; the next save carries the draft's own thread id and the typed address."""
    first = client.post(f"{API}/email/drafts", headers=admin, json={"subject": "Hello", "body": "Test"})
    assert first.status_code == 201 and first.json()["address"] == ""
    again = client.put(f"{API}/email/drafts/{first.json()['id']}", headers=admin,
                       json={"thread_id": first.json()["thread_id"], "to": "Typed.Later@Example.org", "subject": "Hello", "body": "Test"})
    assert again.status_code == 200 and again.json()["address"] == "typed.later@example.org"
    sent = client.post(f"{API}/email/drafts/{first.json()['id']}/send", headers=admin, json={})
    assert sent.status_code == 200 and sent.json()["address"] == "typed.later@example.org"


def test_the_email_page_says_truthfully_whether_sending_is_live(client, admin, monkeypatch):  # noqa: F811
    from app.core.config import get_settings
    s = get_settings()
    monkeypatch.setattr(s, "app_mode", "sandbox")
    monkeypatch.setattr(s, "outbound_bulk_enabled", False)
    monkeypatch.setattr(s, "smtp_host", "api:brevo")
    monkeypatch.setattr(s, "smtp_from", "info@micei.org")
    off = client.get(f"{API}/email/delivery", headers=admin).json()
    assert off["sending_live"] is False and off["why_not"] == ["OUTBOUND_BULK_ENABLED is not true on the server"]
    monkeypatch.setattr(s, "outbound_bulk_enabled", True)
    on = client.get(f"{API}/email/delivery", headers=admin).json()
    assert on["sending_live"] is True and on["via"] == "brevo" and on["why_not"] == [] and on["incoming_live"] is False
