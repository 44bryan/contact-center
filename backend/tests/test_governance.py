"""Retention policies, holds, patient data requests and controlled clean-up. Nothing is removed without an approved policy and a second person."""
from datetime import timedelta

import pytest
from sqlalchemy import select

from tests.test_api import API, admin, client, make_user  # noqa: F401  (also sets the test environment)
from tests.test_workspace import new_conversation  # noqa: F401


@pytest.fixture(scope="module")
def staff(client, admin):  # noqa: F811
    # "Contact Centre Manager" can manage governance; the agent cannot.
    h = {n: make_user(client, admin, role, f"{n}@gov.test") for n, role in (("m1", "Contact Centre Manager"), ("m2", "Contact Centre Manager"), ("agent", "Contact Centre Agent"))}
    return h


def new_contact(client, head, **kw):  # noqa: F811
    r = client.post(f"{API}/contacts", headers=head, json={"display_name": "Gov Patient", **kw})
    assert r.status_code == 201, r.text
    return r.json()


def policy(client, head, category="conversation_text", days=90):  # noqa: F811
    r = client.post(f"{API}/governance/policies", headers=head, json={"category": category, "name": f"Keep {category}", "retention_days": days,
                                                                      "basis": "Hospital records policy section 4, confirmed by the records officer."})
    assert r.status_code == 201, r.text
    return r.json()


def age(conv_id, days):
    """Make a closed conversation look old."""
    from app.core.security import utcnow
    from app.db.models import Conversation
    from app.db.session import SessionLocal
    with SessionLocal() as db:
        c = db.get(Conversation, conv_id)
        c.status = "resolved"
        db.commit()
        db.execute(Conversation.__table__.update().where(Conversation.id == conv_id).values(updated_at=utcnow() - timedelta(days=days)))
        db.commit()


def test_only_governance_staff_can_use_it_and_no_policy_exists_by_default(client, admin, staff):  # noqa: F811
    assert client.get(f"{API}/governance/overview", headers=staff["agent"]).status_code == 403
    assert client.get(f"{API}/governance/policies", headers=staff["agent"]).status_code == 403
    o = client.get(f"{API}/governance/overview", headers=staff["m1"]).json()
    assert "No retention period is set" in o["notice"] and any("Medical records" in x for x in o["never"])
    assert all(c["class"] == "administrative" for c in o["categories"])


def test_a_policy_needs_a_basis_and_a_second_person_before_it_counts(client, admin, staff):  # noqa: F811
    bad = client.post(f"{API}/governance/policies", headers=staff["m1"], json={"category": "conversation_text", "name": "x" * 5, "retention_days": 5, "basis": "short"})
    assert bad.status_code == 422  # too short a period and no real basis
    p = policy(client, staff["m1"])
    assert p["status"] == "draft"
    assert client.post(f"{API}/governance/policies/{p['id']}/approve", headers=staff["m1"]).status_code == 403  # not the author
    assert client.post(f"{API}/governance/runs", headers=staff["m1"], json={"policy_id": p["id"]}).status_code == 409  # a draft cannot run
    assert client.post(f"{API}/governance/policies/{p['id']}/approve", headers=staff["m2"]).json()["status"] == "approved"
    assert client.put(f"{API}/governance/policies/{p['id']}", headers=staff["m1"], json={"category": "conversation_text", "name": "Changed", "retention_days": 60,
                                                                                         "basis": "A different basis that is long enough"}).status_code == 409


def test_a_cleanup_is_previewed_approved_by_another_person_and_only_touches_what_is_eligible(client, admin, staff):  # noqa: F811
    from app.db.models import Message
    from app.db.session import SessionLocal
    old = new_conversation(client, admin, "+237677900001", "My name is Test Person and my number is private")
    fresh = new_conversation(client, admin, "+237677900002", "A recent message")
    held = new_conversation(client, admin, "+237677900003", "Under a hold")
    age(old, 200)
    age(held, 200)
    age(fresh, 2)
    ph = client.get(f"{API}/conversations/{held}", headers=admin).json()["contact"]["id"]
    assert client.post(f"{API}/governance/holds", headers=staff["m1"], json={"scope": "contact", "subject_id": ph, "reason": "Legal hold: pending complaint review"}).status_code == 201
    p = policy(client, staff["m1"])
    client.post(f"{API}/governance/policies/{p['id']}/approve", headers=staff["m2"])
    pv = client.get(f"{API}/governance/policies/{p['id']}/preview", headers=staff["m1"]).json()
    assert pv["count"] >= 1 and "ids" not in pv and "ids_all" not in pv  # the preview never lists personal content
    run = client.post(f"{API}/governance/runs", headers=staff["m1"], json={"policy_id": p["id"]})
    assert run.status_code == 201, run.text
    rid = run.json()["id"]
    assert client.post(f"{API}/governance/runs/{rid}/execute", headers=staff["m2"]).status_code == 409  # not approved yet
    assert client.post(f"{API}/governance/runs/{rid}/approve", headers=staff["m1"]).status_code == 403  # the preparer cannot approve it
    assert client.post(f"{API}/governance/runs/{rid}/approve", headers=staff["m2"]).json()["status"] == "approved"
    done = client.post(f"{API}/governance/runs/{rid}/execute", headers=staff["m1"]).json()
    assert done["status"] == "executed" and done["result"]["records"] >= 1
    assert client.post(f"{API}/governance/runs/{rid}/execute", headers=staff["m1"]).status_code == 409  # once only
    with SessionLocal() as db:
        text = lambda cid: [m.body for m in db.scalars(select(Message).where(Message.conversation_id == cid, Message.direction == "in")).all()]  # noqa: E731
        assert all("removed under the retention policy" in b for b in text(old))
        assert any("recent message" in b for b in text(fresh))
        assert any("Under a hold" in b for b in text(held))  # a hold protects it
    actions = {a["action"] for a in client.get(f"{API}/audit?limit=200", headers=admin).json()["items"]}
    assert {"retention.policy_approve", "retention.run_preview", "retention.run_approve", "retention.run_execute", "retention.hold_place"} <= actions
    detail = next(a for a in client.get(f"{API}/audit?action=retention.run_execute&limit=5", headers=admin).json()["items"])
    assert "Test Person" not in str(detail)  # the audit trail records counts, never the words


def test_inactive_contacts_with_open_obligations_are_never_anonymised(client, admin, staff):  # noqa: F811
    from app.core.security import utcnow
    from app.db.models import Contact
    from app.db.session import SessionLocal
    quiet = new_contact(client, staff["m1"], display_name="Quiet Person", phone="+237677900010", email="quiet@example.test", notes="private")
    busy = new_contact(client, staff["m1"], display_name="Busy Person", phone="+237677900011")
    client.post(f"{API}/tasks", headers=admin, json={"title": "Call back", "kind": "callback", "contact_id": busy["id"]})
    with SessionLocal() as db:
        for cid in (quiet["id"], busy["id"]):
            db.execute(Contact.__table__.update().where(Contact.id == cid).values(created_at=utcnow() - timedelta(days=900)))
        db.commit()
    p = policy(client, staff["m1"], "inactive_contacts", 365)
    client.post(f"{API}/governance/policies/{p['id']}/approve", headers=staff["m2"])
    rid = client.post(f"{API}/governance/runs", headers=staff["m1"], json={"policy_id": p["id"]}).json()["id"]
    client.post(f"{API}/governance/runs/{rid}/approve", headers=staff["m2"])
    client.post(f"{API}/governance/runs/{rid}/execute", headers=staff["m2"])
    q = client.get(f"{API}/contacts/{quiet['id']}", headers=admin).json()
    b = client.get(f"{API}/contacts/{busy['id']}", headers=admin).json()
    assert q["display_name"] == "Anonymised patient" and not q.get("phone") and not q.get("email")
    assert b["display_name"] == "Busy Person"  # an open follow-up keeps the record


def test_access_request_needs_identity_check_and_a_second_decision_and_keeps_no_copy(client, admin, staff):  # noqa: F811
    c = new_contact(client, staff["m1"], display_name="Access Patient", phone="+237677900020")
    r = client.post(f"{API}/governance/requests", headers=staff["m1"], json={"kind": "access", "contact_id": c["id"], "requester_note": "Asked at the front desk"})
    assert r.status_code == 201 and r.json()["ref"].startswith("DSR-") and r.json()["due_at"]
    rid = r.json()["id"]
    assert client.post(f"{API}/governance/requests/{rid}/decide", headers=staff["m2"], json={"approve": True}).status_code == 409  # identity first
    assert client.post(f"{API}/governance/requests/{rid}/verify", headers=staff["m1"], json={"method": "Photo ID at desk"}).json()["status"] == "verified"
    assert client.post(f"{API}/governance/requests/{rid}/decide", headers=staff["m1"], json={"approve": True}).status_code == 403
    assert client.post(f"{API}/governance/requests/{rid}/decide", headers=staff["m2"], json={"approve": True}).json()["status"] == "approved"
    done = client.post(f"{API}/governance/requests/{rid}/complete", headers=staff["m1"]).json()
    assert done["status"] == "completed" and done["export"]["contact"]["name"] == "Access Patient" and "Medical records" in done["export"]["scope"]
    again = client.get(f"{API}/governance/requests", headers=staff["m1"]).json()["items"]
    assert "export" not in next(x for x in again if x["id"] == rid)


def test_correction_request_changes_only_allowed_fields(client, admin, staff):  # noqa: F811
    c = new_contact(client, staff["m1"], display_name="Wrong Name", phone="+237677900021")
    assert client.post(f"{API}/governance/requests", headers=staff["m1"], json={"kind": "correction", "contact_id": c["id"], "correction": {"consent_status": "opted_in"}}).status_code == 422
    r = client.post(f"{API}/governance/requests", headers=staff["m1"], json={"kind": "correction", "contact_id": c["id"], "correction": {"display_name": "Right Name"}}).json()
    client.post(f"{API}/governance/requests/{r['id']}/verify", headers=staff["m1"], json={"method": "Phone call, date of birth"})
    client.post(f"{API}/governance/requests/{r['id']}/decide", headers=staff["m2"], json={"approve": True})
    assert client.post(f"{API}/governance/requests/{r['id']}/complete", headers=staff["m2"]).json()["status"] == "completed"
    assert client.get(f"{API}/contacts/{c['id']}", headers=admin).json()["display_name"] == "Right Name"


def test_deletion_request_is_blocked_by_obligations_and_holds_then_anonymises(client, admin, staff):  # noqa: F811
    cid = new_conversation(client, admin, "+237677900030", "Please remove my details")
    contact = client.get(f"{API}/conversations/{cid}", headers=admin).json()["contact"]["id"]
    r = client.post(f"{API}/governance/requests", headers=staff["m1"], json={"kind": "deletion", "contact_id": contact}).json()
    client.post(f"{API}/governance/requests/{r['id']}/verify", headers=staff["m1"], json={"method": "Photo ID at desk"})
    client.post(f"{API}/governance/requests/{r['id']}/decide", headers=staff["m2"], json={"approve": True})
    blocked = client.post(f"{API}/governance/requests/{r['id']}/complete", headers=staff["m2"]).json()
    assert blocked["status"] == "blocked" and any("still open" in x for x in blocked["result"]["reasons"])  # the conversation is not resolved
    age(cid, 1)  # resolved now
    h = client.post(f"{API}/governance/holds", headers=staff["m1"], json={"scope": "contact", "subject_id": contact, "reason": "Legal hold: dispute under review"}).json()["id"]
    assert client.post(f"{API}/governance/requests/{r['id']}/complete", headers=staff["m2"]).json()["status"] == "blocked"
    client.post(f"{API}/governance/holds/{h}/release", headers=staff["m1"])
    done = client.post(f"{API}/governance/requests/{r['id']}/complete", headers=staff["m2"]).json()
    assert done["status"] == "completed" and "Medical records" in done["result"]["kept"]
    assert client.get(f"{API}/contacts/{contact}", headers=admin).json()["display_name"] == "Anonymised patient"
    msgs = client.get(f"{API}/conversations/{cid}", headers=admin).json()["messages"]
    assert all("Please remove" not in m["body"] for m in msgs)
    rejected = client.post(f"{API}/governance/requests", headers=staff["m1"], json={"kind": "access", "contact_id": contact}).json()
    client.post(f"{API}/governance/requests/{rejected['id']}/verify", headers=staff["m1"], json={"method": "Photo ID at desk"})
    assert client.post(f"{API}/governance/requests/{rejected['id']}/decide", headers=staff["m2"], json={"approve": False, "note": ""}).status_code == 422  # a refusal needs a reason


def test_removed_files_say_so_instead_of_failing(client, admin, staff):  # noqa: F811
    from app.db.models import Message, MessageMedia
    from app.db.session import SessionLocal
    from app.services import governance, media
    cid = new_conversation(client, admin, "+237677900040", "A picture follows")
    with SessionLocal() as db:
        m = db.scalar(select(Message).where(Message.conversation_id == cid))
        row = media.store(db, m.id, "scan.png", b"\x89PNG\r\n\x1a\n" + b"0" * 64)
        db.commit()
        rid = row.id
        governance.remove_media(db, db.get(MessageMedia, rid))
        db.commit()
    assert client.get(f"{API}/media/{rid}", headers=admin).status_code == 410
