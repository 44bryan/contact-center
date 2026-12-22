"""Patient records (edit, duplicates, merge) and follow-up tasks."""
from datetime import timedelta

import pytest
from sqlalchemy import select

from tests.test_api import API, admin, client, make_user  # noqa: F401  (also sets the test environment)
from tests.test_workspace import new_conversation, route  # noqa: F401

ADMIN_PW = "Test-Admin-2026"


@pytest.fixture(scope="module")
def staff(client, admin):  # noqa: F811
    h = {n: make_user(client, admin, role, f"{n}@pt.test") for n, role in (
        ("agent", "Contact Centre Agent"), ("agent2", "Contact Centre Agent"), ("boss", "Contact Centre Supervisor"),
        ("viewer", "Auditor"), ("exec", "Read-only Executive"))}
    return h, {n: client.get(f"{API}/auth/me", headers=head).json()["id"] for n, head in h.items()}


def new_contact(client, head, **kw):  # noqa: F811
    body = {"display_name": "Test Patient", **kw}
    r = client.post(f"{API}/contacts", headers=head, json=body)
    assert r.status_code == 201, r.text
    return r.json()


def test_create_and_edit_a_patient_with_permissions(client, admin, staff):  # noqa: F811
    h, _ = staff
    assert client.post(f"{API}/contacts", headers=h["viewer"], json={"display_name": "No Way"}).status_code == 403
    c = new_contact(client, h["agent"], display_name="Amina Nkeng", phone="+237677100001", email="Amina@Example.test", tags=["Insurance", "insurance", " vip "])
    assert c["tags"] == ["insurance", "vip"] and c["email"] == "amina@example.test"
    assert client.post(f"{API}/contacts", headers=h["agent"], json={"display_name": "Same Number", "phone": "+237677100001"}).status_code == 409
    r = client.patch(f"{API}/contacts/{c['id']}", headers=h["agent"], json={"preferred_language": "fr", "preferred_channel": "sms", "notes": "Prefers afternoons"})
    assert r.status_code == 200 and r.json()["preferred_language"] == "fr" and r.json()["preferred_channel"] == "sms"
    assert client.patch(f"{API}/contacts/{c['id']}", headers=h["agent"], json={"phone": "12"}).status_code == 422
    assert client.patch(f"{API}/contacts/{c['id']}", headers=h["viewer"], json={"notes": "x"}).status_code == 403


def test_consent_changes_are_kept_with_who_and_where(client, admin, staff):  # noqa: F811
    h, _ = staff
    c = new_contact(client, h["agent"], display_name="Consent Person", phone="+237677100002")
    client.patch(f"{API}/contacts/{c['id']}", headers=h["agent"], json={"consent_status": "opted_in", "consent_note": "Told us at the front desk"})
    client.patch(f"{API}/contacts/{c['id']}", headers=h["agent"], json={"consent_status": "opted_out"})
    p = client.get(f"{API}/contacts/{c['id']}/profile", headers=h["agent"]).json()
    assert [x["changes"]["consent_status"]["to"] for x in p["consent_history"]] == ["opted_out", "opted_in"]
    assert p["consent_history"][1]["changes"]["consent_status"]["source"] == "Told us at the front desk"
    assert "phone" not in str(p["changes"])  # the log names fields; it does not copy personal values


def test_duplicates_are_found_and_nothing_merges_by_itself(client, admin, staff):  # noqa: F811
    h, _ = staff
    a = new_contact(client, h["agent"], display_name="Yvonne Mbarga", phone="+237677100010", email="yv@example.test")
    b = new_contact(client, h["agent"], display_name="Mbarga Yvonne", phone="+237677100011")
    c = new_contact(client, h["agent"], display_name="Someone Else", phone="+237677 10 0 010".replace(" ", "")[:0] or "+23706771000109", email="yv@example.test")
    assert client.get(f"{API}/contacts/duplicates", headers=h["agent"]).status_code == 403  # merging is for supervisors
    groups = client.get(f"{API}/contacts/duplicates", headers=h["boss"]).json()["groups"]
    ids = [{x["id"] for x in g["contacts"]} for g in groups]
    assert {a["id"], b["id"]} in ids  # same name, different order
    assert {a["id"], c["id"]} in ids  # same email address
    assert all(g["reason"] for g in groups)
    one = client.get(f"{API}/contacts/{a['id']}/duplicates", headers=h["agent"]).json()["groups"]
    assert one and all(a["id"] in {x["id"] for x in g["contacts"]} for g in one)


def test_merge_keeps_every_record_and_the_stricter_consent(client, admin, staff):  # noqa: F811
    h, ids = staff
    keep = new_contact(client, h["agent"], display_name="Keep Me", phone="+237677100020")
    drop = new_contact(client, h["agent"], display_name="Keep Me", phone="+237677100021", email="dropped@example.test", tags=["vip"])
    client.patch(f"{API}/contacts/{drop['id']}", headers=h["agent"], json={"consent_status": "opted_out"})
    client.patch(f"{API}/contacts/{keep['id']}", headers=h["agent"], json={"consent_status": "opted_in"})
    t = client.post(f"{API}/tasks", headers=h["agent"], json={"title": "Call back", "contact_id": drop["id"]}).json()
    body = {"keep_id": keep["id"], "merge_id": drop["id"], "acting_password": "Agent-Pass-2026", "confirm": True}
    assert client.post(f"{API}/contacts/merge", headers=h["agent"], json=body).status_code == 403  # an agent may not
    assert client.post(f"{API}/contacts/merge", headers=h["boss"], json={**body, "confirm": False}).status_code == 422
    assert client.post(f"{API}/contacts/merge", headers=h["boss"], json={**body, "acting_password": "wrong"}).status_code == 403
    assert client.post(f"{API}/contacts/merge", headers=h["boss"], json={**body, "merge_id": keep["id"]}).status_code == 422
    r = client.post(f"{API}/contacts/merge", headers=h["boss"], json=body)
    assert r.status_code == 200, r.text
    kept = r.json()["kept"]
    assert kept["consent_status"] == "opted_out" and kept["tags"] == ["vip"] and kept["email"] == "dropped@example.test"
    assert r.json()["moved"].get("follow_up_tasks.contact_id") == 1
    assert client.get(f"{API}/tasks/{t['id']}", headers=h["agent"]).json()["contact_id"] == keep["id"]
    p = client.get(f"{API}/contacts/{drop['id']}/profile", headers=h["agent"]).json()  # the old id still opens the survivor
    assert p["id"] == keep["id"] and "+237677100021" in p["also_known_as"] and p["merged_records"] == 1
    listed = [x["id"] for x in client.get(f"{API}/contacts", params={"limit": 200}, headers=h["agent"]).json()["items"]]
    assert keep["id"] in listed and drop["id"] not in listed
    assert client.patch(f"{API}/contacts/{drop['id']}", headers=h["agent"], json={"notes": "x"}).status_code == 409
    assert client.post(f"{API}/contacts/merge", headers=h["boss"], json={**body, "keep_id": drop["id"], "merge_id": keep["id"]}).status_code == 409


def test_a_message_from_a_merged_number_reaches_the_survivor_and_history_moves(client, admin, staff):  # noqa: F811
    h, _ = staff
    keep = new_contact(client, h["agent"], display_name="Survivor", phone="+237677100030")
    drop = new_contact(client, h["agent"], display_name="Survivor", phone="+237677100031")
    cid = new_conversation(client, admin, "+237677100039", "Hello from a demonstration number")
    demo = client.get(f"{API}/conversations/{cid}", headers=admin).json()["contact"]["id"]
    refused = client.post(f"{API}/contacts/merge", headers=h["boss"], json={"keep_id": keep["id"], "merge_id": demo, "acting_password": "Agent-Pass-2026", "confirm": True})
    assert refused.status_code == 409  # a demonstration record is never mixed with a real one
    ok = client.post(f"{API}/contacts/merge", headers=h["boss"], json={"keep_id": keep["id"], "merge_id": drop["id"], "acting_password": "Agent-Pass-2026", "confirm": True})
    assert ok.status_code == 200
    from app.db.models import Contact
    from app.db.session import SessionLocal
    from app.services import conversation as conv

    with SessionLocal() as db:
        found = conv.get_or_create_contact(db, "+237677100031", "", False)
        assert found.id == keep["id"]


def test_merge_is_audited(client, admin, staff):  # noqa: F811
    from app.db.models import AuditLog
    from app.db.session import SessionLocal

    h, _ = staff
    a, b = new_contact(client, h["agent"], display_name="Audit One", phone="+237677100040"), new_contact(client, h["agent"], display_name="Audit One", phone="+237677100041")
    client.post(f"{API}/contacts/merge", headers=h["boss"], json={"keep_id": a["id"], "merge_id": b["id"], "acting_password": "Agent-Pass-2026", "confirm": True})
    with SessionLocal() as db:
        row = db.scalar(select(AuditLog).where(AuditLog.action == "contact.merge", AuditLog.entity_id == a["id"]))
        assert row and row.detail["merged"] == b["id"] and "moved" in row.detail
        assert "+237677100041" not in str(row.detail)


def test_segments_are_counted_from_real_records(client, admin, staff):  # noqa: F811
    h, _ = staff
    new_contact(client, h["agent"], display_name="Segment One", phone="+237677100050", preferred_language="fr", tags=["glaucoma-clinic"])
    s = client.get(f"{API}/segments", headers=h["agent"]).json()
    by = {x["key"]: x["count"] for x in s["items"]}
    assert by["all"] >= 1 and by["french"] >= 1
    assert any(t["tag"] == "glaucoma-clinic" for t in s["tags"])
    r = client.get(f"{API}/contacts", params={"tag": "glaucoma-clinic"}, headers=h["agent"]).json()["items"]
    assert [x["display_name"] for x in r] == ["Segment One"]
    fr = client.get(f"{API}/contacts", params={"segment": "french", "limit": 100}, headers=h["agent"]).json()["items"]
    assert fr and all(x["preferred_language"] == "fr" for x in fr)


# ---------------------------------------------------------------- tasks
def test_task_lifecycle_and_permissions(client, admin, staff):  # noqa: F811
    h, ids = staff
    due = "2031-01-05T09:00:00"
    r = client.post(f"{API}/tasks", headers=h["agent"], json={"title": "Call about glasses", "kind": "optical_order", "due_at": due, "priority": "high"})
    assert r.status_code == 201, r.text
    t = r.json()
    assert t["assigned_user_id"] == ids["agent"] and t["status"] == "open"
    assert client.post(f"{API}/tasks", headers=h["viewer"], json={"title": "No"}).status_code == 403
    assert client.get(f"{API}/tasks", headers=h["exec"]).status_code == 403
    assert client.post(f"{API}/tasks", headers=h["agent"], json={"title": "For another", "assigned_user_id": ids["agent2"]}).status_code == 403
    assert client.post(f"{API}/tasks/{t['id']}/complete", headers=h["agent2"], json={}).status_code == 403  # not theirs
    assert client.patch(f"{API}/tasks/{t['id']}", headers=h["agent"], json={"priority": "urgent"}).json()["priority"] == "urgent"
    done = client.post(f"{API}/tasks/{t['id']}/complete", headers=h["agent"], json={"outcome": "Glasses ready, patient told"})
    assert done.status_code == 200 and done.json()["status"] == "done" and done.json()["next_id"] is None
    assert client.post(f"{API}/tasks/{t['id']}/complete", headers=h["agent"], json={}).status_code == 409
    assert [x["what"].split(":")[0] for x in done.json()["history"]] == ["Created", "Changed priority", "Completed"]
    assert t["id"] in [x["id"] for x in client.get(f"{API}/tasks", params={"view": "done"}, headers=h["agent"]).json()["items"]]


def test_supervisor_assigns_and_agent_cannot_take_from_others(client, admin, staff):  # noqa: F811
    h, ids = staff
    t = client.post(f"{API}/tasks", headers=h["boss"], json={"title": "Chase insurer", "assigned_user_id": ids["agent"]}).json()
    assert any(n["link"] == f"/tasks?id={t['id']}" for n in client.get(f"{API}/notifications", headers=h["agent"]).json()["items"])
    assert client.post(f"{API}/tasks/{t['id']}/reassign", headers=h["agent2"], json={"user_id": ids["agent2"]}).status_code == 403
    moved = client.post(f"{API}/tasks/{t['id']}/reassign", headers=h["boss"], json={"user_id": ids["agent2"]})
    assert moved.status_code == 200 and moved.json()["assigned_user_id"] == ids["agent2"]
    assert client.post(f"{API}/tasks/{t['id']}/reassign", headers=h["boss"], json={"user_id": ids["exec"]}).status_code == 422
    freed = client.post(f"{API}/tasks/{t['id']}/reassign", headers=h["boss"], json={"user_id": None}).json()
    assert freed["assigned_user_id"] is None
    assert client.post(f"{API}/tasks/{t['id']}/reassign", headers=h["agent"], json={"user_id": ids["agent"]}).status_code == 200  # an agent may take an unassigned one


def test_recurring_tasks_start_the_next_round_and_stop_at_the_end_date(client, admin, staff):  # noqa: F811
    h, _ = staff
    t = client.post(f"{API}/tasks", headers=h["agent"], json={"title": "Weekly check", "due_at": "2031-03-01T08:00:00", "recurrence": "weekly",
                                                             "remind_minutes_before": 30, "recur_until": "2031-03-10T00:00:00"}).json()
    assert client.post(f"{API}/tasks", headers=h["agent"], json={"title": "Bad", "recurrence": "daily"}).status_code == 422  # needs a date
    first = client.post(f"{API}/tasks/{t['id']}/complete", headers=h["agent"], json={}).json()
    nxt = client.get(f"{API}/tasks/{first['next_id']}", headers=h["agent"]).json()
    assert nxt["due_at"].startswith("2031-03-08T08:00") and nxt["remind_at"].startswith("2031-03-08T07:30") and nxt["status"] == "open"
    last = client.post(f"{API}/tasks/{nxt['id']}/complete", headers=h["agent"], json={}).json()
    assert last["next_id"] is None  # the next round would fall after the end date


def test_links_to_conversations_and_patients_and_filters(client, admin, staff):  # noqa: F811
    h, ids = staff
    cid = new_conversation(client, admin, "+237677100060")
    contact = client.get(f"{API}/conversations/{cid}", headers=admin).json()["contact"]["id"]
    t = client.post(f"{API}/tasks", headers=h["agent"], json={"title": "Linked", "conversation_id": cid}).json()
    assert t["contact_id"] == contact and t["conversation_id"] == cid
    assert client.post(f"{API}/tasks", headers=h["agent"], json={"title": "Bad link", "conversation_id": "nope"}).status_code == 404
    on_thread = client.get(f"{API}/tasks", params={"conversation_id": cid}, headers=h["agent"]).json()
    assert [x["id"] for x in on_thread["items"]] == [t["id"]] and on_thread["items"][0]["contact_name"] is not None
    on_patient = client.get(f"{API}/contacts/{contact}/profile", headers=h["agent"]).json()["tasks"]
    assert [x["id"] for x in on_patient] == [t["id"]]
    assert client.get(f"{API}/tasks", params={"kind": "callback"}, headers=h["agent"]).json()["total"] == 0
    assert client.get(f"{API}/tasks", params={"view": "bogus"}, headers=h["agent"]).status_code == 422


def test_reminders_overdue_escalation_and_missed_appointments(client, admin, staff):  # noqa: F811
    from app.db.models import Appointment, AppointmentSlot, Contact, FollowUpTask
    from app.db.session import SessionLocal
    from app.core.security import utcnow
    from app.services.tasks import run_tasks

    h, ids = staff
    now = utcnow()
    late = client.post(f"{API}/tasks", headers=h["agent"], json={"title": "Very late", "due_at": (now - timedelta(days=3)).isoformat(),
                                                               "remind_minutes_before": 60}).json()
    soon = client.post(f"{API}/tasks", headers=h["agent"], json={"title": "Reminder due", "due_at": (now + timedelta(minutes=20)).isoformat(),
                                                               "remind_minutes_before": 30}).json()
    with SessionLocal() as db:
        c = Contact(display_name="Missed Visit", phone="+237677100070")
        db.add(c)
        db.flush()
        slot = db.scalar(select(AppointmentSlot).limit(1))
        if slot is None:
            pytest.skip("no appointment slots in the test database")
        a = Appointment(ref="APT-MISS1", slot_id=slot.id, contact_id=c.id, patient_name="Missed Visit", idempotency_key="miss-1", status="no_show")
        db.add(a)
        db.commit()
        first, again = run_tasks(db), run_tasks(db)
    assert first["reminders"] >= 2 and first["escalated"] >= 1 and first["created"] >= 1
    assert again == {"reminders": 0, "escalated": 0, "created": 0}  # nothing repeats
    boss_notes = client.get(f"{API}/notifications", headers=h["boss"]).json()["items"]
    assert any(n["title"] == "A follow-up is overdue" and n["link"] == f"/tasks?id={late['id']}" for n in boss_notes)
    assert any(n["title"] == "Follow-up reminder" and n["link"] == f"/tasks?id={soon['id']}" for n in client.get(f"{API}/notifications", headers=h["agent"]).json()["items"])
    assert client.get(f"{API}/tasks/{late['id']}", headers=h["agent"]).json()["escalated"] is True
    with SessionLocal() as db:
        assert db.scalar(select(FollowUpTask).where(FollowUpTask.kind == "missed_appointment", FollowUpTask.appointment_id == a.id))
    s = client.get(f"{API}/tasks/summary", headers=h["boss"]).json()
    assert s["overdue"] >= 1 and s["escalated"] >= 1 and "by_person" in s
    assert "by_person" not in client.get(f"{API}/tasks/summary", headers=h["agent"]).json()


def test_calendar_groups_by_day(client, admin, staff):  # noqa: F811
    h, _ = staff
    client.post(f"{API}/tasks", headers=h["agent"], json={"title": "Day one", "due_at": "2032-05-04T09:00:00"})
    client.post(f"{API}/tasks", headers=h["agent"], json={"title": "Day one b", "due_at": "2032-05-04T15:00:00"})
    client.post(f"{API}/tasks", headers=h["agent"], json={"title": "Day two", "due_at": "2032-05-06T09:00:00"})
    days = client.get(f"{API}/tasks/calendar", params={"start": "2032-05-01T00:00:00", "days": 14}, headers=h["agent"]).json()["days"]
    assert [(d["date"], len(d["tasks"])) for d in days] == [("2032-05-04", 2), ("2032-05-06", 1)]
