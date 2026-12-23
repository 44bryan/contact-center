"""The workflow engine: checking designs, publishing versions, running, waiting, approving, retrying, no loops, no duplicates."""
from datetime import timedelta

import pytest
from sqlalchemy import select

from tests.test_api import API, admin, client, make_user  # noqa: F401  (also sets the test environment)
from tests.test_workspace import new_conversation  # noqa: F401


@pytest.fixture(scope="module")
def staff(client, admin):  # noqa: F811
    return {n: make_user(client, admin, role, f"{n}@wf.test") for n, role in (
        ("agent", "Contact Centre Agent"), ("boss", "Contact Centre Supervisor"))}


def node(id, type, label=None, **config):
    return {"id": id, "type": type, "label": label or id, "config": config}


def edge(a, b, label=None):
    return {"from": a, "to": b, **({"label": label} if label else {})}


def design(name="Flow", event="handover.requested", nodes=None, edges=None, **trigger):
    nodes = nodes or [node("t", "trigger"), node("n", "notification", title="Look at {{reason}}", to="supervisors")]
    edges = edges if edges is not None else [edge("t", "n")]
    return {"name": name, "trigger_type": "event", "trigger_config": {"event": event, **trigger}, "nodes": nodes, "edges": edges}


def make(client, admin, **kw):  # noqa: F811
    r = client.post(f"{API}/workflows", headers=admin, json=design(**kw))
    assert r.status_code == 200, r.text
    return r.json()


def publish(client, admin, wid):  # noqa: F811
    return client.post(f"{API}/workflows/{wid}/publish", headers=admin)


def runs(client, admin, wid):  # noqa: F811
    return client.get(f"{API}/workflows/{wid}/runs", headers=admin).json()["items"]


def test_only_settings_managers_can_use_workflows(client, admin, staff):  # noqa: F811
    assert client.get(f"{API}/workflows", headers=staff["agent"]).status_code == 403
    assert client.post(f"{API}/workflows", headers=staff["agent"], json=design()).status_code == 403
    assert client.get(f"{API}/workflows/meta", headers=admin).json()["events"]["call.missed"]


def test_a_design_is_checked_before_it_can_be_published(client, admin):  # noqa: F811
    loop = make(client, admin, name="Loop", nodes=[node("t", "trigger"), node("a", "notification", title="x"), node("b", "notification", title="y")],
                edges=[edge("t", "a"), edge("a", "b"), edge("b", "a")])
    assert "loop" in " ".join(loop["check"]["errors"]).lower()
    assert publish(client, admin, loop["id"]).status_code == 422
    bad = make(client, admin, name="Bad", nodes=[node("t", "trigger"), node("c", "condition", field="priority", op="is", value="high"), node("n", "notification", title="x")],
               edges=[edge("t", "c"), edge("c", "n", "yes")])
    assert any("'no'" in e for e in bad["check"]["errors"])
    empty = make(client, admin, name="No event", event="")
    assert empty["check"]["errors"]
    two = make(client, admin, name="Two next", nodes=[node("t", "trigger"), node("a", "notification", title="x"), node("b", "notification", title="y")], edges=[edge("t", "a"), edge("t", "b")])
    assert any("several next steps" in e for e in two["check"]["errors"])
    orphan = make(client, admin, name="Orphan", nodes=[node("t", "trigger"), node("a", "notification", title="x"), node("z", "notification", title="lost")], edges=[edge("t", "a")])
    assert not orphan["check"]["errors"] and any("not connected" in w for w in orphan["check"]["warnings"])
    delay = make(client, admin, name="Bad delay", nodes=[node("t", "trigger"), node("d", "delay", minutes=0)], edges=[edge("t", "d")])
    assert delay["check"]["errors"]


def test_a_test_run_changes_nothing_and_says_what_each_step_would_do(client, admin):  # noqa: F811
    cid = new_conversation(client, admin, "+237677700001")
    w = make(client, admin, name="Dry", nodes=[node("t", "trigger"), node("p", "action", action="set_priority", priority="urgent"),
                                              node("k", "action", action="create_task", title="Call back {{reason}}"), node("w", "delay", minutes=60),
                                              node("m", "action", action="message_patient", text="Hello")],
             edges=[edge("t", "p"), edge("p", "k"), edge("k", "w"), edge("w", "m")])
    r = client.post(f"{API}/workflows/{w['id']}/test", headers=admin, json={"context": {"conversation_id": cid, "reason": "pain"}})
    assert r.status_code == 200, r.text
    run = r.json()
    assert run["is_test"] and run["status"] == "completed"
    results = [s["result"] for s in run["execution_log"]]
    assert any(x.startswith("would set the priority") for x in results) and any("skipped in a test" in x for x in results)
    assert client.get(f"{API}/conversations/{cid}", headers=admin).json()["priority"] != "urgent"
    assert client.get(f"{API}/workflows/{w['id']}", headers=admin).json()["total_runs"] == 0  # a test is not counted


def test_published_version_is_what_runs_and_old_versions_are_kept(client, admin):  # noqa: F811
    w = make(client, admin, name="Versions")
    assert publish(client, admin, w["id"]).json()["published_version"] == w["version"]
    assert publish(client, admin, w["id"]).status_code == 409  # nothing new to publish
    body = design(name="Versions")
    body["nodes"] = [node("t", "trigger"), node("n", "notification", title="Second design", to="supervisors")]
    edited = client.put(f"{API}/workflows/{w['id']}", headers=admin, json=body).json()
    assert edited["version"] == w["version"] + 1 and edited["published_version"] == w["version"] and edited["has_unpublished_changes"]
    v = client.get(f"{API}/workflows/{w['id']}/versions", headers=admin).json()["items"]
    assert [x["number"] for x in v] == [w["version"]]
    assert publish(client, admin, w["id"]).json()["published_version"] == edited["version"]
    back = client.post(f"{API}/workflows/{w['id']}/restore/{w['version']}", headers=admin).json()
    assert back["nodes"][1]["config"]["title"] == "Look at {{reason}}" and back["has_unpublished_changes"]


def test_an_event_starts_a_published_workflow_once_and_never_loops(client, admin, staff):  # noqa: F811
    from app.db.session import SessionLocal
    from app.services import workflows
    w = make(client, admin, name="Handover alert")
    publish(client, admin, w["id"])
    paused = make(client, admin, name="Paused")
    publish(client, admin, paused["id"])
    client.post(f"{API}/workflows/{paused['id']}/pause", headers=admin)
    cid = new_conversation(client, admin, "+237677700002", "I have severe eye pain and cannot see")
    mine = runs(client, admin, w["id"])
    assert len(mine) >= 1 and mine[0]["status"] == "completed" and not runs(client, admin, paused["id"])
    n = len(mine)
    with SessionLocal() as db:
        from app.db.models import Conversation
        conv = db.get(Conversation, cid)
        assert workflows.emit(db, "handover.requested", workflows.ctx_of(conv), "same-key") >= 1
        assert workflows.emit(db, "handover.requested", workflows.ctx_of(conv), "same-key") == 0  # the same event is ignored the second time
        db.commit()
    assert len(runs(client, admin, w["id"])) == n + 1


def test_waiting_delays_resume_later_and_follow_ups_are_created(client, admin):  # noqa: F811
    from app.db.models import FollowUpTask
    from app.db.session import SessionLocal
    from app.core.security import utcnow
    from app.services import workflows
    cid = new_conversation(client, admin, "+237677700003")
    w = make(client, admin, name="Delay then task", event="complaint.opened",
             nodes=[node("t", "trigger"), node("d", "delay", minutes=30), node("k", "action", action="create_task", title="Chase complaint", kind="complaint", due_minutes=60)],
             edges=[edge("t", "d"), edge("d", "k")])
    publish(client, admin, w["id"])
    with SessionLocal() as db:
        workflows.emit(db, "complaint.opened", {"conversation_id": cid, "kind": "complaint"}, "c-1")
        db.commit()
    r = runs(client, admin, w["id"])[0]
    assert r["status"] == "waiting" and r["resume_at"]
    with SessionLocal() as db:
        before = db.scalar(select(FollowUpTask.id).where(FollowUpTask.title == "Chase complaint"))
        assert before is None
        assert workflows.run_workflows(db, now=utcnow() + timedelta(minutes=5))["resumed"] == 0  # too early
        assert workflows.run_workflows(db, now=utcnow() + timedelta(minutes=45))["resumed"] == 1
        assert db.scalar(select(FollowUpTask.id).where(FollowUpTask.title == "Chase complaint", FollowUpTask.conversation_id == cid))
    assert runs(client, admin, w["id"])[0]["status"] == "completed"


def test_conditions_choose_the_branch(client, admin):  # noqa: F811
    cid = new_conversation(client, admin, "+237677700004")
    w = make(client, admin, name="Branch", nodes=[node("t", "trigger"), node("c", "condition", field="priority", op="is", value="urgent"),
                                                 node("a", "notification", "Urgent path", title="u"), node("b", "notification", "Normal path", title="n")],
             edges=[edge("t", "c"), edge("c", "a", "yes"), edge("c", "b", "no")])
    run = client.post(f"{API}/workflows/{w['id']}/test", headers=admin, json={"context": {"priority": "urgent"}}).json()
    assert "Urgent path" in [s["step"] for s in run["execution_log"]] and "Normal path" not in [s["step"] for s in run["execution_log"]]
    run = client.post(f"{API}/workflows/{w['id']}/test", headers=admin, json={"context": {"priority": "normal"}}).json()
    assert "Normal path" in [s["step"] for s in run["execution_log"]]
    assert cid


def test_an_approval_step_waits_for_the_right_person(client, admin, staff):  # noqa: F811
    w = make(client, admin, name="Approve", event="sla.breach",
             nodes=[node("t", "trigger"), node("a", "approval", title="Please approve", permission="sla.supervise"), node("n", "notification", "After approval", title="Approved")],
             edges=[edge("t", "a"), edge("a", "n")])
    publish(client, admin, w["id"])
    from app.db.session import SessionLocal
    from app.services import workflows
    with SessionLocal() as db:
        workflows.emit(db, "sla.breach", {"reason": "first"}, "ap-1")
        db.commit()
    r = runs(client, admin, w["id"])[0]
    assert r["status"] == "awaiting_approval"
    assert client.post(f"{API}/workflow-runs/{r['id']}/approve", headers=staff["agent"]).status_code == 403  # no authority
    assert any(x["id"] == r["id"] for x in client.get(f"{API}/workflow-runs/waiting", headers=staff["boss"]).json()["items"])
    assert not any(x["id"] == r["id"] for x in client.get(f"{API}/workflow-runs/waiting", headers=staff["agent"]).json()["items"])
    done = client.post(f"{API}/workflow-runs/{r['id']}/approve", headers=staff["boss"]).json()
    assert done["status"] == "completed" and "After approval" in [s["step"] for s in done["execution_log"]]
    assert client.post(f"{API}/workflow-runs/{r['id']}/approve", headers=staff["boss"]).status_code == 409
    with SessionLocal() as db:
        workflows.emit(db, "sla.breach", {"reason": "second"}, "ap-2")
        db.commit()
    second = runs(client, admin, w["id"])[0]
    rej = client.post(f"{API}/workflow-runs/{second['id']}/reject", headers=staff["boss"]).json()
    assert rej["status"] == "rejected" and "After approval" not in [s["step"] for s in rej["execution_log"]]


def test_a_failing_step_is_retried_then_stops_and_can_be_retried_by_a_person(client, admin):  # noqa: F811
    w = make(client, admin, name="Fails", event="task.overdue",
             nodes=[node("t", "trigger"), node("p", "action", "Needs a conversation", action="set_priority", priority="high", retries=2), node("n", "notification", "After", title="x")],
             edges=[edge("t", "p"), edge("p", "n")])
    publish(client, admin, w["id"])
    from app.db.session import SessionLocal
    from app.services import workflows
    with SessionLocal() as db:
        workflows.emit(db, "task.overdue", {"kind": "follow_up"}, "f-1")  # no conversation: the step cannot work
        db.commit()
    r = runs(client, admin, w["id"])[0]
    assert r["status"] == "failed" and "Needs a conversation" in r["error"]
    assert sum("trying again" in s["result"] for s in r["execution_log"]) == 2
    assert client.post(f"{API}/workflow-runs/{r['id']}/retry", headers=admin).json()["status"] == "failed"
    cont = make(client, admin, name="Continues", event="task.overdue",
                nodes=[node("t", "trigger"), node("p", "action", "Optional", action="set_priority", priority="high", on_error="continue"), node("n", "notification", "Still runs", title="x")],
                edges=[edge("t", "p"), edge("p", "n")])
    publish(client, admin, cont["id"])
    with SessionLocal() as db:
        workflows.emit(db, "task.overdue", {"kind": "follow_up"}, "f-2")
        db.commit()
    r = runs(client, admin, cont["id"])[0]
    assert r["status"] == "completed" and "Still runs" in [s["step"] for s in r["execution_log"]]


def test_workflow_steps_never_start_other_workflows(client, admin):  # noqa: F811
    """A workflow that opens a handover must not start the workflow that listens for handovers, or they would feed each other."""
    from app.db.session import SessionLocal
    from app.services import workflows
    a = make(client, admin, name="Hands over", event="sla.breach", nodes=[node("t", "trigger"), node("h", "handover", priority="high")], edges=[edge("t", "h")])
    b = make(client, admin, name="Listens", event="handover.requested")
    publish(client, admin, a["id"])
    publish(client, admin, b["id"])
    cid = new_conversation(client, admin, "+237677700005")
    before = len(runs(client, admin, b["id"]))
    with SessionLocal() as db:
        from app.db.models import Conversation
        workflows.emit(db, "sla.breach", workflows.ctx_of(db.get(Conversation, cid)), "loop-1")
        db.commit()
    assert runs(client, admin, a["id"])[0]["status"] == "completed"
    assert len(runs(client, admin, b["id"])) == before


def test_changes_are_audited_and_a_manual_run_is_real(client, admin):  # noqa: F811
    w = make(client, admin, name="By hand")
    assert client.post(f"{API}/workflows/{w['id']}/run", headers=admin, json={}).status_code == 409  # not published yet
    publish(client, admin, w["id"])
    r = client.post(f"{API}/workflows/{w['id']}/run", headers=admin, json={})
    assert r.status_code == 200 and r.json()["status"] == "completed"
    actions = {a["action"] for a in client.get(f"{API}/audit?limit=200", headers=admin).json()["items"]}
    assert {"workflow.create", "workflow.publish", "workflow.run"} <= actions
