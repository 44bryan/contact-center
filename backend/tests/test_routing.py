"""Automatic assignment of waiting conversations and the supervisor's workload view."""
import pytest

from tests.test_api import API, admin, client, make_user  # noqa: F401  (also sets the test environment)


def ask_for_person(client, admin, phone):  # noqa: F811
    r = client.post(f"{API}/simulator/inbound", headers=admin, json={"phone": phone, "text": "agent"})
    assert r.status_code == 200, r.text
    return client.get(f"{API}/conversations", params={"q": phone}, headers=admin).json()["items"][0]


def test_routing_is_off_by_default_then_picks_the_least_busy_available_agent(client, admin):  # noqa: F811
    from app.db.models import Notification, User
    from app.db.session import SessionLocal

    one = make_user(client, admin, "Contact Centre Agent", "one@route.test")
    two = make_user(client, admin, "Contact Centre Agent", "two@route.test")
    boss = make_user(client, admin, "Contact Centre Supervisor", "boss@route.test")
    ids = [client.get(f"{API}/auth/me", headers=h).json()["id"] for h in (one, two)]
    assert ask_for_person(client, admin, "+237688000001")["assigned_user_id"] is None

    with SessionLocal() as db:  # only the two agents made here are available
        before = {u.id: u.availability for u in db.query(User)}
        for u in db.query(User):
            u.availability = "available" if u.id in ids else "offline"
        db.commit()
    try:
        url = f"{API}/settings/routing"
        assert client.put(url, headers=admin, json={"value": {"auto_assign": True, "max_open_per_agent": 0}}).status_code == 422
        assert client.put(url, headers=boss, json={"value": {"auto_assign": True, "max_open_per_agent": 1}}).status_code == 403
        assert client.put(url, headers=admin, json={"value": {"auto_assign": True, "max_open_per_agent": 1}}).status_code == 200
        first, second, third = (ask_for_person(client, admin, f"+23768800000{i}") for i in (2, 3, 4))
        assert {first["assigned_user_id"], second["assigned_user_id"]} == set(ids)
        assert third["assigned_user_id"] is None  # both are at the limit
        with SessionLocal() as db:
            told = {n.user_id for n in db.query(Notification).filter_by(entity_id=first["id"])}
        assert first["assigned_user_id"] in told

        view = client.get(f"{API}/supervision/workload", headers=boss).json()
        assert {p["open"] for p in view["items"] if p["id"] in ids} == {1} and view["unassigned_waiting"] >= 1
        assert client.get(f"{API}/supervision/workload", headers=one).status_code == 403
    finally:
        client.put(f"{API}/settings/routing", headers=admin, json={"value": {"auto_assign": False, "max_open_per_agent": 8}})
        with SessionLocal() as db:
            for u in db.query(User):
                u.availability = before.get(u.id, u.availability)
            db.commit()


@pytest.mark.parametrize("text", ["agent", "Agent", "AGENT!", "agent please", "human", "humain", "conseiller",
                                  "un agent svp", "I want an agent", "je veux un conseiller"])
def test_the_word_patients_are_told_to_write_reaches_a_person(text):
    from app.ai.intent import classify_intent

    assert classify_intent(text) == "human"


@pytest.mark.parametrize("text", ["What is the travel agent address for visiting patients?", "Is the human eye open to infection?"])
def test_ordinary_questions_containing_those_words_do_not(text):
    from app.ai.intent import classify_intent

    assert classify_intent(text) != "human"


def test_language_skill_priority_hours_and_reassignment(client, admin):  # noqa: F811
    from datetime import timedelta

    from app.core.security import utcnow
    from app.db.models import Contact, Conversation, User
    from app.db.session import SessionLocal
    from app.services import routing
    from app.services.common import set_setting

    one = make_user(client, admin, "Contact Centre Agent", "skill1@route.test")
    two = make_user(client, admin, "Contact Centre Agent", "skill2@route.test")
    ids = [client.get(f"{API}/auth/me", headers=h).json()["id"] for h in (one, two)]
    assert client.patch(f"{API}/users/{ids[0]}", headers=admin, json={"languages": ["en"]}).json()["languages"] == ["en"]
    r = client.patch(f"{API}/users/{ids[1]}", headers=admin, json={"languages": ["fr"], "skills": [" Appointment ", "appointment"]})
    assert r.json()["skills"] == ["appointment"]
    hours = {"enabled": True, "days": [0], "start": "08:00", "end": "17:00"}
    assert client.put(f"{API}/settings/opening_hours", headers=admin, json={"value": {**hours, "end": "07:00"}}).status_code == 422

    with SessionLocal() as db:
        before = {u.id: u.availability for u in db.query(User)}
        for u in db.query(User):
            u.availability = "available" if u.id in ids else "offline"
        set_setting(db, "routing", {"auto_assign": True, "max_open_per_agent": 100, "reassign_minutes": 10})
        contact = Contact(phone="+237633000020", display_name="Skill Patient")
        db.add(contact)
        db.flush()
        conv = Conversation(contact_id=contact.id, channel="webchat", status="awaiting_human", language="fr",
                            last_intent="appointment", priority="normal")
        db.add(conv)
        db.commit()
        try:
            monday = utcnow().replace(year=2026, month=12, day=21, hour=9)
            set_setting(db, "opening_hours", hours)
            db.commit()
            assert routing.is_open(db, monday) and not routing.is_open(db, monday.replace(hour=17))
            assert not routing.is_open(db, monday + timedelta(days=1))
            set_setting(db, "opening_hours", {**hours, "days": []})  # closed all week
            assert routing.auto_assign(db, conv) is None
            assert routing.auto_assign(db, conv, "urgent") == ids[1]  # urgent is handed out even when closed
            set_setting(db, "opening_hours", {**hours, "enabled": False})
            db.commit()
            routing.reassign_unanswered(db)
            assert conv.assigned_user_id == ids[1]  # still within the ten minutes
            conv.assigned_at = utcnow() - timedelta(minutes=11)
            db.commit()
            assert routing.reassign_unanswered(db) >= 1 and conv.assigned_user_id == ids[0]
        finally:
            set_setting(db, "routing", {"auto_assign": False, "max_open_per_agent": 8, "reassign_minutes": 0})
            set_setting(db, "opening_hours", {**hours, "enabled": False})
            conv.status = "resolved"
            for u in db.query(User):
                u.availability = before.get(u.id, u.availability)
            db.commit()


def test_closed_hospital_tells_the_patient_once(client, admin):  # noqa: F811
    from app.db.models import Message
    from app.db.session import SessionLocal
    from app.services.common import set_setting
    from app.services.conversation import handle_inbound

    with SessionLocal() as db:
        set_setting(db, "opening_hours", {"enabled": True, "days": [], "start": "08:00", "end": "17:00"})
        db.commit()
        try:
            first = handle_inbound(db, channel="webchat", sender="+237633000021", text="I want to speak to a human agent")
            assert first["escalated"]
            said = db.query(Message).filter(Message.conversation_id == first["conversation_id"]).all()
            assert sum(1 for m in said if (m.meta or {}).get("reason") == "out_of_hours") == 1
        finally:
            set_setting(db, "opening_hours", {"enabled": False, "days": [0], "start": "08:00", "end": "17:00"})
            db.commit()
