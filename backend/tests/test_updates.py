"""Automatic sending of queued updates: off by default, consent, sending hours, once only, no surgery details in the message."""
from datetime import datetime

from sqlalchemy import select

from tests.test_api import API, admin, client  # noqa: F401


def test_auto_updates(client, admin, monkeypatch):  # noqa: F811
    from app.db.models import Contact, Message, UpdateNotice
    from app.db.session import SessionLocal
    from app.services import updates, whatsapp_templates as wat
    monkeypatch.setattr(wat, "blocked_reason", lambda *a, **k: None)  # the template check has its own tests
    with SessionLocal() as db:
        yes = Contact(display_name="Auto Yes", phone="+237677811001", consent_status="opted_in", is_synthetic=True)
        no = Contact(display_name="Auto No", phone="+237677811002", consent_status="unknown", is_synthetic=True)
        db.add_all([yes, no]); db.flush()
        a = UpdateNotice(kind="surgery", entity_id="x1", contact_id=yes.id, patient_name="Auto Yes", text_en="Hello. Date: 12/01/2027. Reply STATUS", text_fr="")
        b = UpdateNotice(kind="surgery", entity_id="x2", contact_id=no.id, patient_name="Auto No", text_en="t", text_fr="")
        db.add_all([a, b]); db.commit()
        ids = (a.id, b.id, yes.id)
        monkeypatch.setattr(updates, "local_now", lambda: datetime(2027, 1, 5, 10, 0))
        assert updates.run_updates(db)["enabled"] is False  # off by default
        assert db.get(UpdateNotice, ids[0]).status == "pending"
    assert client.put(f"{API}/updates/auto", headers=admin, json={"enabled": True, "start_hour": 8, "end_hour": 19}).json()["enabled"] is True
    with SessionLocal() as db:
        monkeypatch.setattr(updates, "local_now", lambda: datetime(2027, 1, 5, 22, 0))
        assert updates.run_updates(db)["sent"] == 0  # outside sending hours
        monkeypatch.setattr(updates, "local_now", lambda: datetime(2027, 1, 5, 10, 0))
        r = updates.run_updates(db)
        assert r["sent"] == 1 and r["waiting"] >= 1
        assert db.get(UpdateNotice, ids[0]).status == "simulated"  # not live: never shown as really delivered
        assert db.get(UpdateNotice, ids[1]).status == "pending"  # no consent: stays for staff
        body = db.scalars(select(Message.body).where(Message.meta["kind"].as_string() == "update_surgery")).all()
        assert body and all("12/01/2027" not in x and "STATUS" in x for x in body)
        assert updates.run_updates(db)["sent"] == 0  # once only
        for n in db.scalars(select(UpdateNotice).where(UpdateNotice.id.in_(ids[:2]))):
            db.delete(n)
        db.commit()
    client.put(f"{API}/updates/auto", headers=admin, json={"enabled": False, "start_hour": 8, "end_hour": 19})
