"""Defects found by the security review of 21 December 2026."""
import pytest
from sqlalchemy import select
from sqlalchemy.dialects import postgresql

from tests.test_api import API, admin, client, make_user  # noqa: F401  (also sets the test environment)


def test_row_lock_does_not_include_the_outer_joined_contact():
    from app.db.models import Conversation

    sql = str(select(Conversation).with_for_update(of=Conversation).compile(dialect=postgresql.dialect()))
    assert "LEFT OUTER JOIN" in sql and sql.rstrip().endswith("FOR UPDATE OF conversations")


def test_first_administrator_must_be_set_outside_demo(monkeypatch):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session

    from app.core.config import get_settings
    from app.db.models import Base, User
    from app.services import seed

    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    base = get_settings()
    for email, password in (("", ""), ("admin@micei.local", "ChangeMe-Demo-2026"), ("a@b.cd", "short")):
        bad = base.model_copy(update={"app_mode": "production", "seed_admin_email": email, "seed_admin_password": password}) \
            if hasattr(base, "model_copy") else None
        if bad is None:
            import dataclasses
            bad = dataclasses.replace(base, app_mode="production", seed_admin_email=email, seed_admin_password=password)
        monkeypatch.setattr(seed, "get_settings", lambda bad=bad: bad)
        with Session(engine) as db:
            with pytest.raises(RuntimeError, match="SEED_ADMIN"):
                seed.seed_reference(db)
            db.rollback()
            assert db.scalar(select(User)) is None


def test_provider_settings_cannot_reach_server_secrets(client, admin):  # noqa: F811
    good = {"name": "Safe", "kind": "openai", "model": "m", "secret_env": "OPENAI_API_KEY", "base_url": "https://api.openai.com/v1"}
    for bad in ({"secret_env": "JWT_SECRET"}, {"secret_env": "BACKUP_KEY"}, {"base_url": "https://attacker.example/v1"},
                {"base_url": "http://api.openai.com/v1"}, {"base_url": "file:///etc/passwd"}):
        assert client.post(f"{API}/ai/providers", headers=admin, json={**good, **bad}).status_code == 422, bad


def test_user_administrators_cannot_give_themselves_more(client, admin):  # noqa: F811
    it = make_user(client, admin, "IT Administrator", "it.esc@stab.test")
    me = client.get(f"{API}/auth/me", headers=it).json()["id"]
    wide = client.post(f"{API}/roles", headers=it, json={"name": "Wide", "permissions": ["conversations.reply", "pricing.approve"]})
    assert wide.status_code == 403
    roles = {r["name"]: r["id"] for r in client.get(f"{API}/roles", headers=admin).json()["items"]}
    assert client.patch(f"{API}/users/{me}", headers=it, json={"role_id": roles["Contact Centre Manager"]}).status_code == 403


def test_every_role_can_read_its_own_notifications(client, admin):  # noqa: F811
    officer = make_user(client, admin, "Appointment Officer", "officer.n@stab.test")
    assert client.get(f"{API}/notifications", headers=officer).status_code == 200
    assert client.post(f"{API}/notifications/read-all", headers=officer).status_code == 200


def test_only_failed_sign_ins_are_rate_limited(client, admin):  # noqa: F811
    from app.api.routes.auth_users import _login_limiter

    make_user(client, admin, "Contact Centre Agent", "shift@stab.test")
    _login_limiter._events.clear()
    body = {"email": "shift@stab.test", "password": "Passw0rd-Test-9"}
    client.patch(f"{API}/users/{[u for u in client.get(f'{API}/users', headers=admin).json()['items'] if u['email'] == body['email']][0]['id']}",
                 headers=admin, json={"password": body["password"]})
    assert {client.post(f"{API}/auth/login", json=body).status_code for _ in range(14)} == {200}
    wrong = [client.post(f"{API}/auth/login", json={"email": "nobody@stab.test", "password": "nope"}).status_code for _ in range(14)]
    assert 429 in wrong
    _login_limiter._events.clear()


def test_names_are_masked_and_the_playground_writes_nothing(client, admin):  # noqa: F811
    from app.ai.guardrails import mask_names
    from app.db.models import Appointment, AppointmentSlot, Ticket
    from app.db.session import SessionLocal
    from app.services.ehr import hospital_backend

    assert mask_names("Booked for Amina Ngo. Hello amina.", ("Amina Ngo",)) == "Booked for [patient]. Hello [patient]."
    with SessionLocal() as db:
        before = (db.query(Appointment).count(), db.query(Ticket).count())
        slot = db.scalar(select(AppointmentSlot))
        booked = slot.booked_count
        backend = hospital_backend(db, True, preview=True)
        assert backend.book_appointment(slot.id, "x", "n", "k")["ref"] == "TEST-NOT-BOOKED"
        backend.create_complaint("x", "y", "z")
        db.refresh(slot)
        assert (db.query(Appointment).count(), db.query(Ticket).count()) == before and slot.booked_count == booked


def test_each_person_keeps_a_theme_and_the_hospital_can_set_a_default(client, admin):  # noqa: F811
    agent = make_user(client, admin, "Contact Centre Agent", "theme@stab.test")
    assert client.put(f"{API}/auth/me/appearance", headers=agent, json={"theme": "ocean", "color_mode": "dark"}).status_code == 200
    me = client.get(f"{API}/auth/me", headers=agent).json()
    assert (me["theme"], me["color_mode"]) == ("ocean", "dark")
    assert client.get(f"{API}/auth/me", headers=admin).json()["theme"] != "ocean"
    assert client.put(f"{API}/auth/me/appearance", headers=agent, json={"theme": "neon"}).status_code == 422
    assert client.put(f"{API}/settings/default_theme", headers=agent, json={"value": "emerald"}).status_code == 403
    assert client.put(f"{API}/settings/default_theme", headers=admin, json={"value": "emerald"}).status_code == 200
    assert client.get(f"{API}/auth/me", headers=agent).json()["default_theme"] == "emerald"
    client.put(f"{API}/settings/default_theme", headers=admin, json={"value": ""})


def test_receipts_reach_the_broadcast_figures(client, admin):  # noqa: F811
    from app.db.models import Contact, Delivery, WhatsAppBroadcast
    from app.db.session import SessionLocal
    from app.services.outbound import apply_receipt

    with SessionLocal() as db:
        contact = db.scalar(select(Contact))
        item = WhatsAppBroadcast(name="Receipts", status="sent")
        db.add(item)
        db.flush()
        db.add(Delivery(kind="broadcast", target_id=item.id, contact_id=contact.id, channel="whatsapp",
                        status="sent", external_id="wamid.receipt"))
        db.flush()
        for status in ("delivered", "read", "delivered", "failed"):  # repeated and out of order
            apply_receipt(db, "wamid.receipt", status)
        assert (item.delivered_count, item.read_count, item.failed_count, item.sent_count) == (1, 1, 0, 1)
        db.rollback()


def test_wall_display_and_briefing_show_counts_only(client, admin):  # noqa: F811
    import json

    wall = client.get(f"{API}/wallboard", headers=admin)
    assert wall.status_code == 200
    data = wall.json()
    assert {"waiting", "longest_wait_min", "agents_available", "received_by_hour", "alerts"} <= set(data)
    assert len(data["received_by_hour"]) == 24
    text = json.dumps(data)
    assert "+237" not in text and "display_name" not in text and "body" not in text
    assert client.get(f"{API}/briefing", headers=admin).json()["new_conversations"] >= 0
    officer = make_user(client, admin, "Appointment Officer", "officer.w@stab.test")
    assert client.get(f"{API}/wallboard", headers=officer).status_code == 403


def test_morning_briefing_is_sent_once_a_day_and_only_when_open(client, admin):  # noqa: F811
    from app.db.models import Notification
    from app.db.session import SessionLocal
    from app.services.briefing import run_briefing
    from app.services.common import get_setting, set_setting

    with SessionLocal() as db:
        was = get_setting(db, "opening_hours")
        try:
            set_setting(db, "opening_hours", {"enabled": True, "days": [0, 1, 2, 3, 4, 5, 6], "start": "00:00", "end": "24:00"})
            set_setting(db, "briefing_day", "")
            db.commit()
            before = db.query(Notification).filter_by(kind="briefing").count()
            assert run_briefing(db)["sent"] > 0
            assert run_briefing(db)["sent"] == 0
            assert db.query(Notification).filter_by(kind="briefing").count() > before
        finally:
            set_setting(db, "opening_hours", was)
            db.commit()
