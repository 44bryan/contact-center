"""Quality evaluations, reply targets, alerts, connector status, the migration, and a check of every read endpoint."""
import os
import sqlite3
import subprocess
import sys
from datetime import datetime, timedelta

import pytest

from tests.test_api import API, admin, client, fresh_login_limit, make_user, say  # noqa: F401 - shared fixtures

from app.core.security import DEFAULT_ROLES, utcnow
from app.db.models import AppSetting, AuditLog, AutomationRun, Conversation, Escalation, Message, Notification, SLAPolicy, User
from app.db.session import SessionLocal
from app.main import app
from app.services import sla
from app.services.common import set_setting

FULL = {d: 4 for d in ("professionalism", "accuracy", "communication", "empathy", "timeliness", "privacy", "escalation", "resolution", "language")}


@pytest.fixture(scope="module")
def staff(client, admin):
    """One signed-in person for every role."""
    from app.api.routes.auth_users import _login_limiter
    out = {}
    for i, role in enumerate(DEFAULT_ROLES):
        _login_limiter._events.clear()
        head = make_user(client, admin, role, f"role{i}@qa.test")
        out[role] = {"head": head, "id": client.get(f"{API}/auth/me", headers=head).json()["id"]}
    return out


# ---------------------------------------------------------------- permissions
CAN = {  # role: (read, create, review, approve, export)
    "Super Administrator": (1, 1, 1, 1, 1), "Contact Centre Manager": (1, 1, 1, 1, 1), "Contact Centre Supervisor": (1, 1, 1, 0, 1),
    "Quality Assurance Officer": (1, 1, 1, 0, 1), "Auditor": (1, 0, 0, 0, 0), "IT Administrator": (1, 0, 0, 0, 0),
    "AI Administrator": (1, 0, 0, 0, 0), "Contact Centre Agent": (1, 0, 0, 0, 0),
}


@pytest.mark.parametrize("role", list(DEFAULT_ROLES))
def test_quality_permissions_for_every_role(client, admin, staff, role):
    read, create, review, approve, export = CAN.get(role, (0, 0, 0, 0, 0))
    h, agent = staff[role]["head"], client.get(f"{API}/auth/me", headers=admin).json()["id"]
    ok = lambda r: r.status_code not in (401, 403)  # noqa: E731
    assert ok(client.get(f"{API}/qa/scorecards", headers=h)) == bool(read)
    assert ok(client.get(f"{API}/qa/summary", headers=h)) == bool(read)
    assert ok(client.get(f"{API}/qa/export", headers=h)) == bool(export)
    assert ok(client.post(f"{API}/qa/scorecards", headers=h, json={"agent_id": agent, "scores": FULL})) == bool(create)
    assert ok(client.put(f"{API}/qa/scorecards/none", headers=h, json={"scores": FULL})) == bool(create)
    assert ok(client.post(f"{API}/qa/scorecards/none/submit", headers=h)) == bool(create)
    assert ok(client.delete(f"{API}/qa/scorecards/none", headers=h)) == bool(create and role != "Contact Centre Supervisor")
    assert ok(client.post(f"{API}/qa/scorecards/none/review", headers=h)) == bool(review)
    assert ok(client.post(f"{API}/qa/scorecards/none/return", headers=h, json={"reason": "Check"})) == bool(review)
    assert ok(client.post(f"{API}/qa/scorecards/none/approve", headers=h)) == bool(approve)


def test_quality_lifecycle_needs_three_steps_and_different_people(client, admin, staff):
    qa, sup, man, agent = (staff[r] for r in ("Quality Assurance Officer", "Contact Centre Supervisor", "Contact Centre Manager", "Contact Centre Agent"))
    url = f"{API}/qa/scorecards"
    draft = client.post(url, headers=qa["head"], json={"agent_id": agent["id"], "scores": {"empathy": 3}, "status": "draft"}).json()
    one = f"{url}/{draft['id']}"
    assert client.post(f"{one}/submit", headers=qa["head"]).status_code == 422  # not every area is scored
    assert client.put(one, headers=qa["head"], json={"scores": FULL, "coaching_notes": "=1+1"}).json()["overall_score"] == 36
    assert client.put(one, headers=sup["head"], json={"scores": FULL}).status_code == 403  # not the author
    assert client.post(f"{one}/submit", headers=qa["head"]).json()["status"] == "submitted"
    assert client.get(one, headers=agent["head"]).status_code == 404  # not finished yet
    assert client.post(f"{one}/review", headers=qa["head"]).status_code == 409  # own work
    assert client.post(f"{one}/approve", headers=man["head"]).status_code == 409  # not reviewed yet
    assert client.post(f"{one}/return", headers=sup["head"], json={"reason": "Add advice"}).json()["status"] == "draft"
    assert client.post(f"{one}/submit", headers=qa["head"]).status_code == 200
    assert client.post(f"{one}/review", headers=sup["head"]).json()["reviewed_by"] == sup["id"]
    assert client.post(f"{one}/approve", headers=man["head"]).json()["approved_by"] == man["id"]
    assert client.put(one, headers=qa["head"], json={"scores": FULL}).status_code == 409
    assert client.delete(one, headers=man["head"]).status_code == 409
    # the agent reads their own result, is told about it, and cannot change it
    assert client.get(one, headers=agent["head"]).status_code == 200
    assert [x["agent_id"] for x in client.get(url, headers=agent["head"]).json()["items"]] == [agent["id"]]
    assert client.put(one, headers=agent["head"], json={"scores": FULL}).status_code == 403
    assert any(n["kind"] == "quality" and n["link"] == f"/qa?id={draft['id']}" for n in client.get(f"{API}/notifications", headers=agent["head"]).json()["items"])
    # every step is recorded, and a formula in the advice is not exported as one
    actions = {a["action"] for a in client.get(f"{API}/audit?action=qa&limit=200", headers=admin).json()["items"]}
    assert {"qa.create", "qa.update", "qa.submit", "qa.review", "qa.return", "qa.approve"} <= actions
    assert "'=1+1" in client.get(f"{API}/qa/export", headers=man["head"]).text


def test_quality_values_are_checked(client, admin, staff):
    h, url, agent = staff["Contact Centre Manager"]["head"], f"{API}/qa/scorecards", staff["Contact Centre Agent"]["id"]
    assert client.post(url, headers=h, json={"agent_id": agent, "scores": {**FULL, "empathy": 999}}).status_code == 422
    assert client.post(url, headers=h, json={"agent_id": agent, "scores": {**FULL, "kindness": 5}}).status_code == 422
    assert client.post(url, headers=h, json={"agent_id": "nobody", "scores": FULL}).status_code == 404
    assert client.post(url, headers=h, json={"agent_id": agent, "scores": FULL, "conversation_id": "none"}).status_code == 404
    assert client.post(url, headers=h, json={"agent_id": staff["Contact Centre Manager"]["id"], "scores": FULL}).status_code == 403
    # a manager cannot touch an evaluation about themselves either
    own = client.post(url, headers=staff["Quality Assurance Officer"]["head"], json={"agent_id": staff["Contact Centre Manager"]["id"], "scores": FULL}).json()["id"]
    assert client.put(f"{url}/{own}", headers=h, json={"scores": FULL}).status_code == 404
    assert client.post(f"{url}/{own}/review", headers=h).status_code == 404 and own not in client.get(url, headers=h).text


def test_nobody_rewrites_and_approves_the_work_of_another_person(client, staff):
    url = f"{API}/qa/scorecards"
    one = client.post(url, headers=staff["Contact Centre Supervisor"]["head"], json={"agent_id": staff["Contact Centre Agent"]["id"], "scores": FULL}).json()["id"]
    assert client.put(f"{url}/{one}", headers=staff["Contact Centre Manager"]["head"], json={"scores": {k: 1 for k in FULL}}).status_code == 403


def test_read_only_roles_cannot_change_shared_state(client, admin, staff):
    conv = say(client, admin, "+237000009001", "Hello")["conversation_id"]
    auditor, agent = staff["Auditor"]["head"], staff["Contact Centre Agent"]["head"]
    unread = lambda: client.get(f"{API}/conversations/{conv}", headers=admin).json()["unread"]  # noqa: E731
    before = unread()
    assert before and client.post(f"{API}/conversations/{conv}/read", headers=auditor).status_code == 200 and unread() == before
    assert client.post(f"{API}/conversations/{conv}/read", headers=agent).status_code == 200 and unread() == 0
    for role in ("Auditor", "Read-only Executive", "Finance Manager"):
        assert client.post(f"{API}/analytics/sentiment/none/correct", headers=staff[role]["head"], json={"sentiment": "neutral"}).status_code == 403
    assert client.post(f"{API}/analytics/sentiment/none/correct", headers=staff["AI Administrator"]["head"], json={"sentiment": "neutral"}).status_code == 404


def test_staff_names_hide_contact_details(client, staff):
    items = client.get(f"{API}/staff", headers=staff["Contact Centre Agent"]["head"]).json()["items"]
    assert items and all(set(i) == {"id", "full_name", "is_active"} for i in items)
    assert client.get(f"{API}/staff", headers=staff["Finance Manager"]["head"]).status_code == 403


# ---------------------------------------------------------------- working time (Douala is UTC+1)
def policy(**k):
    return SLAPolicy(**{"business_hours_only": True, "business_start": "08:00", "business_end": "17:00", "business_days": [1, 2, 3, 4, 5], **k})


FRI = datetime(2026, 12, 18)


def test_working_hours():
    p = policy()
    at = lambda day, h, m=0: FRI + timedelta(days=day, hours=h - 1, minutes=m)  # noqa: E731 - local time to UTC
    assert sla.deadline(at(0, 9), 30, p) == at(0, 9, 30)
    assert sla.deadline(at(0, 16, 45), 30, p) == at(3, 8, 15)      # over the weekend
    assert sla.deadline(at(0, 20), 30, p) == at(3, 8, 30)          # after closing
    assert sla.deadline(at(0, 9), 9 * 60, p) == at(3, 9)           # one working day later
    assert sla.minutes_between(at(0, 16, 45), at(3, 8, 15), p) == 30
    assert sla.minutes_between(at(1, 9), at(2, 9), p) == 0         # weekend only
    assert sla.minutes_between(at(1, 9), at(1, 10), policy(business_hours_only=False)) == 60
    for start in range(0, 24 * 7, 5):                              # both calculations always agree
        s = FRI + timedelta(hours=start, minutes=13)
        assert abs(sla.minutes_between(s, sla.deadline(s, 777, p), p) - 777) < 0.01


def test_policy_choice():
    general, own, urgent = policy(id="g", priority="normal"), policy(id="o", priority="normal", department_id="d1"), policy(id="u", priority="urgent")
    c = lambda pr, d=None: Conversation(priority=pr, department_id=d)  # noqa: E731
    pick = lambda conv, ps: getattr(sla.policy_for(conv, ps), "id", None)  # noqa: E731
    assert pick(c("normal", "d1"), [general, own, urgent]) == "o"
    assert pick(c("normal", "d2"), [general, own, urgent]) == "g"
    assert pick(c("normal"), [urgent]) is None  # an urgent target never applies to a normal conversation


# ---------------------------------------------------------------- clocks and alerts through the real pipeline
@pytest.fixture()
def targets(client, admin):
    body = {"name": "All day", "first_response_minutes": 10, "resolution_minutes": 100, "business_hours_only": False}
    ids = [client.post(f"{API}/sla/policies", headers=admin, json={**body, "priority": p}).json()["id"] for p in ("normal", "high", "urgent")]
    yield ids
    for i in ids:
        assert client.delete(f"{API}/sla/policies/{i}", headers=admin).status_code == 200


def back(conv, minutes):
    """Move one conversation into the past."""
    by = timedelta(minutes=minutes)
    with SessionLocal() as db:
        c = db.get(Conversation, conv)
        c.created_at -= by
        for model in (Message, Escalation):
            for m in db.query(model).filter(model.conversation_id == conv):
                m.created_at -= by
        db.commit()


def status(client, h, conv):
    return client.get(f"{API}/sla/status/{conv}", headers=h).json()


def quiet():
    """Close what earlier tests left open, so that only the conversation under test can raise an alert."""
    with SessionLocal() as db:
        for c in db.query(Conversation):
            c.status = "closed"
        db.commit()


def test_assistant_answers_and_has_no_resolution_target(client, admin, targets):
    conv = say(client, admin, "+237000009101", "What are your opening hours?")["conversation_id"]
    back(conv, 5000)
    s = status(client, admin, conv)
    assert s["first_response_status"] == "ok" and s["first_response"]["done"] and s["resolution_status"] == "not_applicable"
    with SessionLocal() as db:
        sla.run_sla(db)
        assert not [r for r in db.query(AutomationRun) if r.target_ref.startswith(conv)]


def test_staff_clock_alerts_once_and_reaches_supervisors(client, admin, staff, targets):
    quiet()
    agent, sup = staff["Contact Centre Agent"], staff["Contact Centre Supervisor"]
    res = say(client, admin, "+237000009102", "I suddenly can't see anything with my right eye")
    conv = res["conversation_id"]
    alerts = lambda who, kind: [n for n in client.get(f"{API}/notifications?limit=200", headers=who["head"]).json()["items"] if n["entity_id"] == conv and n["kind"] == kind]  # noqa: E731
    assert len(alerts(agent, "escalation")) == 1 and alerts(agent, "escalation")[0]["link"] == f"/inbox?id={conv}"
    assert status(client, admin, conv)["first_response"]["done"] is False  # the automatic message is not a reply

    def run():
        with SessionLocal() as db:
            for p in db.query(SLAPolicy):
                p.created_at = utcnow() - timedelta(days=9)
            set_setting(db, sla.ALERTS_FROM, {"all": (utcnow() - timedelta(days=9)).isoformat()})
            db.commit()
            return sla.run_sla(db)
    assert run() == {"warnings": 0, "breaches": 0}
    back(conv, 9)
    assert status(client, admin, conv)["first_response_status"] == "warning"
    assert run() == {"warnings": 1, "breaches": 0} and run() == {"warnings": 0, "breaches": 0}
    assert len(alerts(agent, "sla_warning")) == 1 and not alerts(sup, "sla_breach")
    # the clock is tied to the moment staff received the case: keep the same moment for the next step
    with SessionLocal() as db:
        now = utcnow() + timedelta(minutes=5)
        assert sla.run_sla(db, now) == {"warnings": 0, "breaches": 1} and sla.run_sla(db, now) == {"warnings": 0, "breaches": 0}
        assert db.query(AuditLog).filter(AuditLog.action == "sla.breach", AuditLog.entity_id == conv).count() == 1
        assert db.query(Escalation).filter(Escalation.conversation_id == conv).count() == 1  # figures about escalations stay correct
    assert len(alerts(sup, "sla_breach")) == 1 and len(alerts(agent, "sla_breach")) == 1
    listed = next(c for c in client.get(f"{API}/conversations?limit=200", headers=agent["head"]).json()["items"] if c["id"] == conv)
    assert listed["sla"]["first_response"]["due_at"]

    assert client.post(f"{API}/conversations/{conv}/takeover", headers=agent["head"]).status_code == 200
    assert client.post(f"{API}/conversations/{conv}/messages", headers=agent["head"], json={"body": "Come now"}).status_code == 200
    s = status(client, admin, conv)
    assert s["first_response"]["done"] and not s["resolution"]["done"]
    assert client.post(f"{API}/conversations/{conv}/resolve", headers=agent["head"]).status_code == 200
    assert status(client, admin, conv)["resolution"]["done"]


def test_no_clock_when_the_patient_waits_for_nothing(client, admin, staff, targets):
    agent = staff["Contact Centre Agent"]["head"]
    # staff open a chat that the assistant already answered, and give it back without writing
    looked = say(client, admin, "+237000009201", "What are your opening hours?")["conversation_id"]
    for step in ("takeover", "release"):
        assert client.post(f"{API}/conversations/{looked}/{step}", headers=agent).status_code == 200
    stop = say(client, admin, "+237000009202", "STOP")["conversation_id"]
    with SessionLocal() as db:  # a reminder that we sent, with no message from the patient
        c = Conversation(contact_id=db.get(Conversation, stop).contact_id, channel="whatsapp", status="open", control="ai")
        db.add(c)
        db.flush()
        db.add(Message(conversation_id=c.id, direction="out", sender_type="system", body="Reminder"))
        db.commit()
        reminder = c.id
    for conv in (looked, stop, reminder):
        back(conv, 900)
        s = status(client, admin, conv)
        assert s["first_response_status"] in ("ok", "not_applicable") and s["resolution_status"] == "not_applicable", (conv, s)
    # a message that arrives while staff hold the chat does start the clock
    assert client.post(f"{API}/conversations/{looked}/takeover", headers=agent).status_code == 200
    say(client, admin, "+237000009201", "Hello, are you there?")
    s = status(client, admin, looked)
    assert s["by_staff"] and not s["first_response"]["done"] and s["first_response_elapsed_min"] < 1


def test_no_burst_of_alerts_after_an_update_or_a_stricter_target(client, admin, targets):
    quiet()
    conv = say(client, admin, "+237000009203", "I want to talk to a person")["conversation_id"]
    back(conv, 3000)
    with SessionLocal() as db:
        for p in db.query(SLAPolicy):
            p.created_at = utcnow() - timedelta(days=9)
        db.delete(db.get(AppSetting, sla.ALERTS_FROM))
        db.commit()
        assert sla.run_sla(db) == {"warnings": 0, "breaches": 0}  # first run after the update
        set_setting(db, sla.ALERTS_FROM, {"all": (utcnow() - timedelta(days=9)).isoformat()})
        db.commit()
    body = {"name": "Stricter", "first_response_minutes": 1, "business_hours_only": False}
    for i, pr in zip(targets, ("normal", "high", "urgent")):
        assert client.put(f"{API}/sla/policies/{i}", headers=admin, json={**body, "priority": pr}).status_code == 200
    with SessionLocal() as db:
        assert sla.run_sla(db)["breaches"] == 0


def test_reopened_conversation_starts_a_new_clock(client, admin, staff, targets):
    agent = staff["Contact Centre Agent"]["head"]
    conv = say(client, admin, "+237000009103", "I want to talk to a person")["conversation_id"]
    for step in ("takeover", "resolve"):
        assert client.post(f"{API}/conversations/{conv}/{step}", headers=agent).status_code == 200
    back(conv, 6000)
    with SessionLocal() as db:
        db.get(Conversation, conv).resolved_at -= timedelta(minutes=6000)
        db.commit()
    say(client, admin, "+237000009103", "5")  # the rating belongs to the first case
    assert status(client, admin, conv)["is_resolved"]
    say(client, admin, "+237000009103", "I want to talk to a person again")
    s = status(client, admin, conv)
    assert not s["is_resolved"] and s["first_response_elapsed_min"] < 1 and s["first_response_status"] == "ok"


def test_old_deadlines_are_not_reported_when_a_policy_is_new(client, admin, targets):
    quiet()
    conv = say(client, admin, "+237000009104", "I want to talk to a person")["conversation_id"]
    back(conv, 3000)
    with SessionLocal() as db:
        assert sla.run_sla(db) == {"warnings": 0, "breaches": 0}
        assert db.query(Notification).filter(Notification.entity_id == conv, Notification.kind.like("sla%")).count() == 0


def test_sla_performance_and_validation(client, admin, staff, targets):
    d = client.get(f"{API}/sla/performance?days=30", headers=admin).json()
    f = d["first_response"]
    assert f["met"] + f["missed"] + f["running"] <= d["with_target"] <= d["conversations"]
    assert sum(x["conversations"] for x in d["by_channel"]) == d["with_target"]
    executive = client.get(f"{API}/sla/performance", headers=staff["Read-only Executive"]["head"]).json()
    assert executive["late"] == [] and executive["late_now"] == d["late_now"]
    assert client.get(f"{API}/sla/performance", headers=staff["Contact Centre Agent"]["head"]).status_code == 403
    assert client.get(f"{API}/sla/performance?format=csv", headers=admin).text.startswith("\ufeffGroup,")
    bad = lambda **k: client.post(f"{API}/sla/policies", headers=admin, json={"name": "x", **k}).status_code  # noqa: E731
    assert bad(business_start="18:00", business_end="08:00") == 422 and bad(business_days=[]) == 422 and bad(business_start="8am") == 422
    assert bad(department_id="none") == 404


# ---------------------------------------------------------------- other repairs
def test_schedule_accepts_a_time_with_a_zone(client, admin):
    cid = client.post(f"{API}/campaigns", headers=admin, json={"name": "Zone"}).json()["id"]
    for step in ("submit", "approve"):
        assert client.post(f"{API}/campaigns/{cid}/{step}", headers=admin).status_code == 200
    r = client.post(f"{API}/campaigns/{cid}/schedule", headers=admin, json={"schedule_at": "2030-01-01T10:00:00+01:00"})
    assert r.status_code == 200 and r.json()["schedule_at"] == "2030-01-01T09:00:00"


def test_workflow_actions_are_audited(client, admin):
    w = client.post(f"{API}/workflows", headers=admin, json={
        "name": "W", "trigger_type": "manual", "nodes": [{"id": "t", "type": "trigger", "label": "Start"}, {"id": "n", "type": "notification", "label": "Tell", "config": {"title": "x"}}],
        "edges": [{"from": "t", "to": "n"}]}).json()["id"]
    assert client.post(f"{API}/workflows/{w}/run", headers=admin, json={}).status_code == 409  # a draft cannot be started
    for step in ("publish", "run", "pause", "archive"):
        assert client.post(f"{API}/workflows/{w}/{step}", headers=admin, json={}).status_code == 200
    actions = {a["action"] for a in client.get(f"{API}/audit?action=workflow&limit=200", headers=admin).json()["items"]}
    assert {f"workflow.{x}" for x in ("create", "publish", "run", "pause", "archive")} <= actions


def test_connector_status_names_settings_but_never_values(client, admin, staff, monkeypatch):
    monkeypatch.setenv("SMTP_HOST", "mail.secret.example")
    r = client.get(f"{API}/integrations/status", headers=admin)
    email = next(i for i in r.json()["items"] if i["key"] == "email")
    assert "mail.secret.example" not in r.text and {"name": "SMTP_HOST", "set": True} in email["needs"] and "SMTP_FROM" in email["missing"]
    assert client.get(f"{API}/integrations/status", headers=staff["Contact Centre Agent"]["head"]).status_code == 403


def test_every_read_endpoint_answers(client, admin):
    """No list or detail endpoint may fail with a server error, with real or unknown IDs."""
    say(client, admin, "+237000009105", "Hello")
    contact = client.get(f"{API}/contacts?limit=1", headers=admin).json()["items"][0]["id"]
    client.post(f"{API}/referrals", headers=admin, json={"contact_id": contact, "referrer_name": "Dr Test"})
    real = {"conv_id": client.get(f"{API}/conversations", headers=admin).json()["items"][0]["id"], "contact_id": contact}
    failed, checked = [], 0
    for path, methods in app.openapi()["paths"].items():
        if "get" not in methods or path.startswith("/webhooks"):
            continue
        for ids in (real, {}):
            url = path
            while "{" in url:
                name = url[url.index("{") + 1:url.index("}")]
                url = url.replace("{" + name + "}", ids.get(name, "unknown"))
            r = client.get(url, headers=admin)
            checked += 1
            if r.status_code >= 500:
                failed.append((url, r.status_code))
    assert checked > 80 and not failed


def test_migration_on_an_existing_database_keeps_data_and_can_be_undone(tmp_path):
    """The hospital's database was created at start-up, without a migration record."""
    db, root = tmp_path / "old.db", os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env = {**os.environ, "DATABASE_URL": f"sqlite:///{db.as_posix()}"}
    alembic = lambda *a: subprocess.run([sys.executable, "-m", "alembic", *a], cwd=root, env=env, capture_output=True, text=True)  # noqa: E731
    subprocess.run([sys.executable, "-c", "from app.db.models import Base; from app.db.session import engine; Base.metadata.create_all(engine)"], cwd=root, env=env, check=True)
    new = ("reviewed_by", "reviewed_at", "approved_by", "approved_at")
    con = sqlite3.connect(db)
    for c in new:
        con.execute(f"alter table qa_scorecards drop column {c}")
    con.execute("insert into qa_scorecards (id,agent_id,reviewer_id,scores,overall_score,max_score,coaching_notes,status,ai_assisted,created_at,updated_at) values ('a','b','c','{}',30,45,'keep','submitted',0,'2026-01-01','2026-01-01')")
    con.commit()
    columns = lambda: {r[1] for r in con.execute("pragma table_info(qa_scorecards)")}  # noqa: E731
    r = alembic("upgrade", "head")
    assert r.returncode == 0, r.stderr
    assert set(new) <= columns() and con.execute("select coaching_notes, reviewed_by from qa_scorecards").fetchall() == [("keep", None)]
    assert alembic("downgrade", "0001_baseline").returncode == 0 and not set(new) & columns()
    assert alembic("upgrade", "head").returncode == 0 and con.execute("select overall_score from qa_scorecards").fetchone() == (30,)
    con.close()
