"""Attendance, no-shows and the waiting list."""
from datetime import timedelta

from tests.test_api import API, admin, client, make_user  # noqa: F401  (also sets the test environment)


def test_attendance_only_after_the_start_and_waiting_list_alerts_on_a_free_place(client, admin):  # noqa: F811
    from app.db.models import AppointmentSlot, Department, Notification
    from app.db.session import SessionLocal
    from app.services.common import local_now

    officer = make_user(client, admin, "Appointment Officer", "officer@att.test")
    viewer = make_user(client, admin, "Read-only Executive", "exec@att.test")
    with SessionLocal() as db:
        dep = db.query(Department).first().id
        slot = AppointmentSlot(department_id=dep, specialist="Dr Test", start_at=local_now() + timedelta(days=40), capacity=1)
        db.add(slot)
        db.commit()
        slot_id = slot.id
    r = client.post(f"{API}/appointments", headers=officer, json={
        "slot_id": slot_id, "patient_name": "Test Patient", "phone": "+237655100001", "idempotency_key": "attendance-1"})
    assert r.status_code == 200, r.text
    ref = r.json()["ref"]
    mark = lambda status, h=officer: client.post(f"{API}/appointments/{ref}/attendance", headers=h, json={"status": status})  # noqa: E731
    assert mark("no_show").status_code == 409 and mark("no_show", viewer).status_code == 403

    entry = {"department_id": dep, "patient_name": "Waiting Person", "phone": "+237655100002"}
    r = client.post(f"{API}/waiting-list", headers=officer, json=entry)
    assert r.status_code == 201, r.text
    assert client.post(f"{API}/waiting-list", headers=officer, json=entry).status_code == 409
    assert client.get(f"{API}/waiting-list", headers=viewer).status_code == 403

    with SessionLocal() as db:
        db.get(AppointmentSlot, slot_id).start_at = local_now() - timedelta(hours=1)
        db.commit()
    before = client.get(f"{API}/appointments/attendance-summary", headers=officer).json()["no_show"]
    assert mark("no_show").json()["status"] == "no_show"
    after = client.get(f"{API}/appointments/attendance-summary", headers=officer).json()
    assert after["no_show"] == before + 1 and after["no_show_percent"] is not None

    with SessionLocal() as db:
        db.get(AppointmentSlot, slot_id).start_at = local_now() + timedelta(days=41)
        db.commit()
    other = client.post(f"{API}/appointments", headers=officer, json={
        "slot_id": slot_id, "patient_name": "Second", "phone": "+237655100003", "idempotency_key": "attendance-2"})
    if other.status_code == 409:  # the no-show still holds the only place
        with SessionLocal() as db:
            db.get(AppointmentSlot, slot_id).capacity = 2
            db.commit()
        other = client.post(f"{API}/appointments", headers=officer, json={
            "slot_id": slot_id, "patient_name": "Second", "phone": "+237655100003", "idempotency_key": "attendance-3"})
    assert client.post(f"{API}/appointments/{other.json()['ref']}/cancel", headers=officer).status_code == 200
    with SessionLocal() as db:
        assert db.query(Notification).filter_by(kind="waiting_list").count() >= 1
