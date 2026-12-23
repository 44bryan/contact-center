"""Bulk sending: who is written to, that nothing leaves in demo mode, retries, cancel and unsubscribe."""
from datetime import timedelta

import pytest

from tests.test_api import API, admin, client, make_user  # noqa: F401  (also sets the test environment)
from tests.approvals_helper import approve


@pytest.fixture(scope="module")
def people(client):  # noqa: F811
    from app.db.models import Contact
    from app.db.session import SessionLocal

    rows = {"yes": ("opted_in", "opted_in", "en"), "non": ("opted_in", "opted_in", "fr"),
            "no": ("opted_out", "opted_out", "en"), "ask": ("unknown", "unknown", "en")}
    with SessionLocal() as db:
        ids = {}
        for i, (key, (phone_ok, mail_ok, lang)) in enumerate(rows.items()):
            c = Contact(phone=f"+23769977{i:04d}", email=f"{key}@out.test", display_name=key, consent_status=phone_ok,
                        email_consent=mail_ok, preferred_language=lang, tags=["outbound-test"])
            db.add(c)
            db.flush()
            ids[key] = c.id
        db.commit()
    return ids


def send_due(item):
    """Make the scheduled time pass, then run the worker job."""
    from app.core.security import utcnow
    from app.db.models import Campaign, Newsletter
    from app.db.session import SessionLocal
    from app.services.outbound import run_outbound

    with SessionLocal() as db:
        row = db.get(Campaign, item) or db.get(Newsletter, item)
        from unittest.mock import patch
        with patch("app.services.outbound.utcnow", return_value=row.schedule_at + timedelta(seconds=1)):
            run_outbound(db)


def campaign(client, admin, channel="sms"):  # noqa: F811
    r = client.post(f"{API}/campaigns", headers=admin, json={
        "name": "Screening day", "channel": channel, "audience_filter": {"tag": "outbound-test"},
        "content": {"text": "Free screening on Friday.", "text_fr": "Dépistage gratuit vendredi."}})
    assert r.status_code == 201, r.text
    cid = r.json()["id"]
    approve(client, admin, "/campaigns", cid)
    r = client.post(f"{API}/campaigns/{cid}/schedule", headers=admin, json={"schedule_at": "2030-01-01T10:00:00Z"})
    assert r.status_code == 200, r.text
    return cid


def test_only_opted_in_people_and_nothing_is_called_sent_in_demo(client, admin, people):  # noqa: F811
    cid = campaign(client, admin)
    preview = client.get(f"{API}/campaigns/{cid}/delivery", headers=admin).json()
    assert preview["eligible"] == 2 and preview["excluded"] == {"opted_out": 1, "no_consent": 1} and not preview["live"]
    send_due(cid)
    send_due(cid)  # running the job again must not write to anyone twice
    body = client.get(f"{API}/campaigns/{cid}", headers=admin).json()
    assert body["status"] == "completed" and body["recipient_stats"] == {"simulated": 2}
    r = client.get(f"{API}/campaigns/{cid}/recipients", headers=admin).json()
    assert {x["contact_id"] for x in r["items"]} == {people["yes"], people["non"]}
    assert "+237" not in str(r)


def test_ambiguous_failure_is_not_replayed(client, admin, people, monkeypatch):
    from app.services import outbound
    from app.db.session import SessionLocal
    calls = []
    monkeypatch.setattr(outbound, "transmit", lambda *a: calls.append(1) or {"status": "failed", "error": "timeout"})
    cid = campaign(client, admin)
    send_due(cid)
    with SessionLocal() as db:
        outbound.run_outbound(db)
    assert len(calls) == 2
    assert client.get(f"{API}/campaigns/{cid}", headers=admin).json()["recipient_stats"] == {"unknown": 2}


def test_live_failures_are_retried_then_marked_failed(client, admin, people, monkeypatch):  # noqa: F811
    from app.core.security import utcnow
    from app.db.models import Delivery
    from app.db.session import SessionLocal
    from app.services import outbound

    calls = []
    monkeypatch.setattr(outbound, "transmit", lambda *a: calls.append(a[3]) or {"status": "failed", "error": "gateway down", "safe_to_retry": True})
    cid = campaign(client, admin)
    send_due(cid)
    for _ in range(3):
        with SessionLocal() as db:
            for row in db.query(Delivery).filter_by(target_id=cid, status="pending"):
                row.next_attempt_at = utcnow()
            db.commit()
        send_due_again = outbound.run_outbound
        with SessionLocal() as db:
            send_due_again(db)
    assert len(calls) == 6  # two people, three attempts each
    assert any("Dépistage" in b for b in calls) and all("STOP" in b for b in calls)
    body = client.get(f"{API}/campaigns/{cid}", headers=admin).json()
    assert body["status"] == "failed" and body["recipient_stats"] == {"failed": 2}
    monkeypatch.setattr(outbound, "transmit", lambda *a: {"status": "sent", "external_id": "x"})
    assert client.post(f"{API}/campaigns/{cid}/retry", headers=admin).json() == {"queued": 2}
    with SessionLocal() as db:
        outbound.run_outbound(db)
    assert client.get(f"{API}/campaigns/{cid}", headers=admin).json()["recipient_stats"] == {"sent": 2}


def test_unsubscribe_link_works_only_on_confirmation(client, admin, people, monkeypatch):  # noqa: F811
    from app.services import outbound

    mails = []
    monkeypatch.setattr(outbound, "transmit", lambda channel, contact, subject, body, *a: mails.append((contact.id, body)) or {"status": "simulated"})
    n = client.post(f"{API}/newsletters", headers=admin, json={
        "name": "News", "subject": "News", "text_content": "Hello", "audience_filter": {"tag": "outbound-test", "language": "en"}}).json()["id"]
    approve(client, admin, "/newsletters", n)
    assert client.post(f"{API}/newsletters/{n}/schedule", headers=admin, json={"schedule_at": "2030-01-01T10:00:00Z"}).status_code == 200
    send_due(n)
    assert [m[0] for m in mails] == [people["yes"]]
    assert client.get(f"{API}/newsletters/{n}", headers=admin).json()["status"] == "simulated"
    link = mails[0][1].split("Unsubscribe: ")[1].split("/api/v1", 1)[1]
    state = lambda: client.get(f"{API}/contacts/{people['yes']}/subscription", headers=admin).json()["email_consent"]  # noqa: E731
    assert client.get(f"/api/v1{link}").status_code == 200 and state() == "opted_in"
    assert client.post(f"/api/v1{link}").status_code == 200 and state() == "opted_out"
    token = link.split("token=")[1]
    assert client.get(f"{API}/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401
    session = admin["Authorization"].split()[1]
    assert "not valid" in client.post(f"{API}/public/unsubscribe?token={session}").text


def test_bad_filter_permissions_and_new_address_needs_new_consent(client, admin, people):  # noqa: F811
    assert client.post(f"{API}/campaigns", headers=admin, json={"name": "Typo", "audience_filter": {"langauge": "fr"}}).status_code == 422
    executive = make_user(client, admin, "Read-only Executive", "exec@out.test")
    assert client.get(f"{API}/campaigns", headers=executive).status_code == 403
    url = f"{API}/contacts/{people['non']}/subscription"
    assert client.put(url, headers=executive, json={"email_consent": "opted_in"}).status_code == 403
    r = client.put(url, headers=admin, json={"email": "changed@out.test"})
    assert r.json() == {"email": "changed@out.test", "email_consent": "unknown", "consent_status": "opted_in"}
