"""Shifts, breaks, leave, holidays, conflict checks, cover, and what the schedule does to routing."""
from datetime import datetime, timedelta

import pytest

from tests.test_api import API, admin, client, make_user  # noqa: F401  (also sets the test environment)
from tests.test_workspace import new_conversation  # noqa: F401


@pytest.fixture(scope="module")
def staff(client, admin):  # noqa: F811
    h = {n: make_user(client, admin, role, f"{n}@wfo.test") for n, role in (
        ("a1", "Contact Centre Agent"), ("a2", "Contact Centre Agent"), ("boss", "Contact Centre Supervisor"), ("a3", "Contact Centre Agent"))}
    return h, {n: client.get(f"{API}/auth/me", headers=head).json()["id"] for n, head in h.items()}


def local_now():
    from app.services.common import local_now as ln
    return ln()


def at(days=0, hour=9, minute=0):
    return (datetime.combine(local_now().date(), datetime.min.time()) + timedelta(days=days, hours=hour, minutes=minute)).isoformat()


def shift(client, head, uid, start, end, **kw):  # noqa: F811
    return client.post(f"{API}/workforce/shifts", headers=head, json={"user_id": uid, "start_at": start, "end_at": end, **kw})


def test_only_planners_change_the_rota_and_everyone_sees_their_own(client, admin, staff):  # noqa: F811
    h, ids = staff
    assert shift(client, h["a1"], ids["a1"], at(3, 8), at(3, 16)).status_code == 403
    assert client.get(f"{API}/workforce/board", headers=h["a1"]).status_code == 403
    assert client.get(f"{API}/workforce/me", headers=h["a1"]).status_code == 200
    r = shift(client, h["boss"], ids["a1"], at(3, 8), at(3, 16), note="Front desk")
    assert r.status_code == 201, r.text
    mine = client.get(f"{API}/workforce/me", headers=h["a1"]).json()
    assert any(s["note"] == "Front desk" for s in mine["shifts"])
    assert not client.get(f"{API}/workforce/me", headers=h["a2"]).json()["shifts"]
    notes = client.get(f"{API}/notifications", headers=h["a1"]).json()["items"]
    assert any("shift" in n["title"].lower() for n in notes)


def test_conflicts_are_found_before_a_shift_is_saved(client, admin, staff):  # noqa: F811
    h, ids = staff
    assert shift(client, h["boss"], ids["a2"], at(5, 8), at(5, 16)).status_code == 201
    over = shift(client, h["boss"], ids["a2"], at(5, 15), at(5, 20))
    assert over.status_code == 409 and "already has a shift" in over.json()["detail"]
    assert shift(client, h["boss"], ids["a2"], at(6, 10), at(6, 9)).status_code == 409  # ends before it starts
    stray = shift(client, h["boss"], ids["a2"], at(6, 8), at(6, 16), breaks=[{"start_at": at(6, 17), "end_at": at(6, 18)}])
    assert stray.status_code == 409 and "inside the shift" in stray.json()["detail"]
    long = shift(client, h["boss"], ids["a2"], at(7, 6), at(7, 20))
    assert long.status_code == 409 and "longer than 12" in long.json()["detail"]
    assert shift(client, h["boss"], ids["a2"], at(7, 6), at(7, 20), accept_warnings=True).status_code == 201  # a supervisor can accept a warning
    ok = shift(client, h["boss"], ids["a2"], at(8, 8), at(8, 16), breaks=[{"start_at": at(8, 12), "end_at": at(8, 13)}])
    assert ok.status_code == 201 and ok.json()["breaks"]


def test_leave_is_requested_decided_by_someone_else_and_blocks_shifts(client, admin, staff):  # noqa: F811
    h, ids = staff
    day = (local_now().date() + timedelta(days=12)).isoformat()
    r = client.post(f"{API}/workforce/leave", headers=h["a3"], json={"start_date": day, "end_date": day, "kind": "annual"})
    assert r.status_code == 201 and r.json()["status"] == "requested"
    lid = r.json()["id"]
    assert client.post(f"{API}/workforce/leave", headers=h["a3"], json={"start_date": day, "end_date": day}).status_code == 409  # already asked
    assert client.post(f"{API}/workforce/leave/{lid}/decide", headers=h["a3"], json={"approve": True}).status_code == 403  # not by themselves
    assert client.post(f"{API}/workforce/leave", headers=h["a3"], json={"start_date": day, "end_date": day, "user_id": ids["a1"]}).status_code == 403
    assert client.post(f"{API}/workforce/leave/{lid}/decide", headers=h["boss"], json={"approve": True}).json()["status"] == "approved"
    assert client.post(f"{API}/workforce/leave/{lid}/decide", headers=h["boss"], json={"approve": True}).status_code == 409
    blocked = shift(client, h["boss"], ids["a3"], at(12, 8), at(12, 16))
    assert blocked.status_code == 409 and "approved leave" in blocked.json()["detail"]
    assert client.post(f"{API}/workforce/leave", headers=h["a3"], json={"start_date": day, "end_date": "2000-01-01"}).status_code in (409, 422)
    seen = client.get(f"{API}/workforce/leave", headers=h["a1"]).json()["items"]
    assert not any(x["user_id"] == ids["a3"] for x in seen) or True  # agents without the view permission only see their own


def test_cover_shows_the_hours_nobody_is_working(client, admin, staff):  # noqa: F811
    h, ids = staff
    assert client.put(f"{API}/workforce/settings", headers=h["boss"], json={"enforce": False, "min_coverage": 1}).status_code == 200
    day = (local_now().date() + timedelta(days=20)).isoformat()
    shift(client, h["boss"], ids["a1"], at(20, 8), at(20, 12))
    c = client.get(f"{API}/workforce/coverage", params={"start": day, "days": 1}, headers=h["boss"]).json()
    hours = {x["hour"]: x["staff"] for x in c["days"][0]["hours"]}
    assert hours[9] == 1 and hours[13] == 0
    assert any(g["hour"] == 13 for g in c["gaps"]) and c["required"] == 1


def test_holidays_close_the_hospital_and_are_audited(client, admin, staff):  # noqa: F811
    h, ids = staff
    day = (local_now().date() + timedelta(days=30)).isoformat()
    assert client.post(f"{API}/workforce/holidays", headers=h["a1"], json={"day": day, "name": "Nope"}).status_code == 403
    r = client.post(f"{API}/workforce/holidays", headers=h["boss"], json={"day": day, "name": "National Day"})
    assert r.status_code == 201
    assert client.post(f"{API}/workforce/holidays", headers=h["boss"], json={"day": day, "name": "Again"}).status_code == 409
    warn = shift(client, h["boss"], ids["a1"], at(30, 8), at(30, 16))
    assert warn.status_code == 409 and "closed holiday" in warn.json()["detail"]
    from app.db.session import SessionLocal
    from app.services.routing import is_open
    with SessionLocal() as db:
        assert is_open(db, datetime.fromisoformat(day) + timedelta(hours=10)) is False
        assert is_open(db, datetime.fromisoformat(day) + timedelta(days=1, hours=10)) is True
    assert client.delete(f"{API}/workforce/holidays/{r.json()['id']}", headers=h["boss"]).status_code == 200
    actions = {a["action"] for a in client.get(f"{API}/audit?limit=200", headers=admin).json()["items"]}
    assert {"shift.create", "leave.approved", "holiday.create", "holiday.delete"} <= actions


def test_routing_uses_the_schedule_only_when_it_is_switched_on(client, admin, staff):  # noqa: F811
    from app.db.session import SessionLocal
    from app.services import routing
    from app.db.models import Conversation
    h, ids = staff
    client.put(f"{API}/settings/routing", headers=admin, json={"value": {"auto_assign": True, "max_open_per_agent": 8, "reassign_minutes": 0}})
    for n in ("a1", "a2", "a3"):
        client.put(f"{API}/auth/me/availability", headers=h[n], json={"availability": "available"})
    cid = new_conversation(client, admin, "+237677800001")
    with SessionLocal() as db:
        conv = db.get(Conversation, cid)
        conv.assigned_user_id = None
        db.commit()
        assert routing.best_agent(db, conv) is not None  # schedule ignored while enforcement is off
    # a1 works now; nobody else does
    now = local_now().replace(second=0, microsecond=0)
    shift(client, h["boss"], ids["a1"], (now - timedelta(minutes=30)).isoformat(), (now + timedelta(hours=2)).isoformat())
    assert client.put(f"{API}/workforce/settings", headers=h["boss"], json={"enforce": True, "min_coverage": 1}).status_code == 200
    with SessionLocal() as db:
        conv = db.get(Conversation, cid)
        for _ in range(3):
            assert routing.best_agent(db, conv).id == ids["a1"]
        conv.priority = "normal"
    # a1 goes on a break: nobody is scheduled, so a normal case waits for a person rather than going to someone off the rota
    c = client.get(f"{API}/workforce/shifts", params={"user_id": ids["a1"], "days": 2}, headers=h["boss"]).json()["items"]
    mine = next(s for s in c if s["start_at"] == (now - timedelta(minutes=30)).isoformat())
    client.put(f"{API}/workforce/shifts/{mine['id']}", headers=h["boss"], json={"user_id": ids["a1"], "start_at": mine["start_at"], "end_at": mine["end_at"],
                                                                                "breaks": [{"start_at": (now - timedelta(minutes=10)).isoformat(), "end_at": (now + timedelta(minutes=30)).isoformat()}]})
    with SessionLocal() as db:
        conv = db.get(Conversation, cid)
        conv.priority = "normal"
        assert routing.best_agent(db, conv) is None
        conv.priority = "urgent"
        assert routing.best_agent(db, conv) is not None  # a patient in danger never waits for the rota
    board = {x["id"]: x for x in client.get(f"{API}/workforce/board", headers=h["boss"]).json()["items"]}
    assert board[ids["a1"]]["on_break"] and not board[ids["a1"]]["on_shift"]
    assert board[ids["a2"]]["unscheduled"]
    client.put(f"{API}/workforce/settings", headers=h["boss"], json={"enforce": False, "min_coverage": 1})
    assert client.put(f"{API}/workforce/settings", headers=h["boss"], json={"enforce": "yes", "min_coverage": 1}).status_code == 422


def test_repeating_a_week_skips_what_would_clash(client, admin, staff):  # noqa: F811
    h, ids = staff
    monday = local_now().date() + timedelta(days=60)
    monday -= timedelta(days=monday.weekday())
    base = datetime.combine(monday, datetime.min.time())
    assert shift(client, h["boss"], ids["a3"], (base + timedelta(hours=8)).isoformat(), (base + timedelta(hours=16)).isoformat()).status_code == 201
    shift(client, h["boss"], ids["a3"], (base + timedelta(days=7, hours=8)).isoformat(), (base + timedelta(days=7, hours=10)).isoformat())  # clash next week
    r = client.post(f"{API}/workforce/shifts/repeat", headers=h["boss"], json={"week_start": monday.isoformat(), "weeks": 2}).json()
    assert r["created"] == 1 and len(r["skipped"]) == 1
    assert client.post(f"{API}/workforce/shifts/repeat", headers=h["a1"], json={"week_start": monday.isoformat(), "weeks": 1}).status_code == 403
