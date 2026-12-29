"""WhatsApp template management and template sending from the Inbox.

Nothing here reaches Meta: the Graph API is a stand-in on httpx's mock transport, and the live sender is a recording fake.
"""
import json
from datetime import timedelta

import httpx
import pytest

from tests.test_api import API, admin, client, make_user  # noqa: F401

GOOD = {"name": "visit_note", "language": "en", "category": "UTILITY", "header": "", "footer": "",
        "body": "Hello {{1}}, your visit on {{2}} is booked. Thank you.", "buttons": [],
        "variables": [{"index": 1, "name": "patient_first_name", "example": "Amina"}, {"index": 2, "name": "appointment_date", "example": "Monday"}]}


@pytest.fixture(scope="module")
def team(client, admin):  # noqa: F811
    people = {"agent": "Contact Centre Agent", "boss": "Contact Centre Supervisor", "it": "IT Administrator"}
    return {k: make_user(client, admin, v, f"{k}@wat.test") for k, v in people.items()}


def body(**changes):
    return {**GOOD, **changes}


def codes(result):
    return {e["code"] for e in result["errors"]}


def make_template(name, language="en", origin="APPROVED", text="Hello {{1}}, your visit is on {{2}}. Thank you.", flag=""):
    from app.db.models import WhatsAppTemplate
    from app.db.session import SessionLocal
    from app.services import whatsapp_templates as wt
    with SessionLocal() as db:
        t = wt.create_draft(db, None, {"name": name, "language": language, "category": "UTILITY", "body": text,
                                       "variables": [{"index": 1, "name": "patient_first_name", "example": "Amina"}, {"index": 2, "name": "appointment_date", "example": "Monday"}]})
        wt.set_origin(t, origin)
        t.availability_flag = flag
        db.commit()
        return t.id


def me(client, head):
    return client.get(f"{API}/auth/me", headers=head).json()["id"]


def make_conv(client, head, phone, *, lang="en", consent="opted_in", hours_ago=48, synthetic=False, own=True):
    from app.core.security import utcnow
    from app.db.models import Contact, Conversation
    from app.db.session import SessionLocal
    with SessionLocal() as db:
        c = Contact(phone=phone, display_name="Amina Test", preferred_language=lang, consent_status=consent, is_synthetic=synthetic)
        db.add(c)
        db.flush()
        v = Conversation(contact_id=c.id, channel="whatsapp", status="in_progress", control="human" if own else "ai",
                         assigned_user_id=me(client, head) if own else None, is_synthetic=synthetic, state={},
                         last_inbound_at=utcnow() - timedelta(hours=hours_ago))
        db.add(v)
        db.commit()
        return v.id


def audit_actions(entity_id=None):
    from sqlalchemy import select
    from app.db.models import AuditLog
    from app.db.session import SessionLocal
    with SessionLocal() as db:
        q = select(AuditLog.action)
        if entity_id:
            q = q.where(AuditLog.entity_id == entity_id)
        return list(db.scalars(q))


def connect(monkeypatch, handler):
    from app.services import whatsapp_templates as wt
    monkeypatch.setattr(wt, "build_client", lambda: wt.MetaTemplateClient("tok", "waba1", "vTEST", transport=httpx.MockTransport(handler)))


# ---------------------------------------------------------------- validation
def test_validation_rules():
    from app.services import whatsapp_templates as wt
    assert wt.validate(GOOD)["ok"]
    assert "name_format" in codes(wt.validate(body(name="Visit Note")))
    assert "name_format" in codes(wt.validate(body(name="visit-note")))
    assert "language" in codes(wt.validate(body(language="de")))
    assert wt.validate(body(language="fr_FR"))["ok"] and wt.validate(body(language="en_US"))["ok"]
    assert "category_unsupported" in codes(wt.validate(body(category="AUTHENTICATION")))
    assert "category" in codes(wt.validate(body(category="PROMO")))
    assert "body_length" in codes(wt.validate(body(body="x" * 1025, variables=[])))
    assert wt.validate(body(body="x" * 1024, variables=[]))["ok"]
    assert "header_length" in codes(wt.validate(body(header="h" * 61)))
    assert "footer_length" in codes(wt.validate(body(footer="f" * 61)))
    assert "footer_variables" in codes(wt.validate(body(footer="Hi {{1}}")))
    # numbering must be contiguous, examples must exist, no named variables
    gap = wt.validate(body(body="Hello {{1}} on {{3}}. Thanks.", variables=[{"index": 1, "name": "a", "example": "x"}, {"index": 3, "name": "b", "example": "y"}]))
    assert "variable_numbering" in codes(gap)
    assert "example_required" in codes(wt.validate(body(variables=[{"index": 1, "name": "patient_first_name", "example": ""}, GOOD["variables"][1]])))
    assert "variable_missing" in codes(wt.validate(body(variables=[GOOD["variables"][0]])))
    assert "variable_unused" in codes(wt.validate(body(variables=[*GOOD["variables"], {"index": 5, "name": "extra", "example": "z"}])))
    assert "variable_syntax" in codes(wt.validate(body(body="Hello {{name}}. Thanks.", variables=[])))
    # buttons
    assert "button_text" in codes(wt.validate(body(buttons=[{"type": "QUICK_REPLY", "text": "t" * 26}])))
    assert "button_type" in codes(wt.validate(body(buttons=[{"type": "FLOW", "text": "Go"}])))
    assert "button_url" in codes(wt.validate(body(buttons=[{"type": "URL", "text": "Open", "url": "http://x.test"}])))
    assert wt.validate(body(buttons=[{"type": "QUICK_REPLY", "text": "Stop"}, {"type": "PHONE_NUMBER", "text": "Call", "phone_number": "+237600000000"}]))["ok"]
    # a variable at the edge is only a warning (an unverified rule)
    edge = wt.validate(body(body="{{1}} is booked on {{2}}", variables=GOOD["variables"]))
    assert edge["ok"] and any(w["code"] == "variable_at_edge" for w in edge["warnings"])


def test_components_follow_the_graph_api_shape():
    from app.services import whatsapp_templates as wt
    comps = wt.components_from(body(header="Hospital", footer="Reply STOP", buttons=[{"type": "QUICK_REPLY", "text": "Stop"}]))
    assert [c["type"] for c in comps] == ["HEADER", "BODY", "FOOTER", "BUTTONS"]
    assert comps[1]["example"] == {"body_text": [["Amina", "Monday"]]}
    assert comps[3]["buttons"] == [{"type": "QUICK_REPLY", "text": "Stop"}]


# ---------------------------------------------------------------- drafts, versions
def test_create_edit_versions_and_approved_is_never_edited(client, admin):  # noqa: F811
    r = client.post(f"{API}/whatsapp-templates", headers=admin, json=body(name="versions_demo"))
    assert r.status_code == 201, r.text
    t = r.json()
    assert (t["origin_status"], t["version"], t["wording_approved"], t["status"] if "status" in t else "LOCAL_DRAFT") == ("LOCAL_DRAFT", 1, False, "LOCAL_DRAFT")
    assert client.post(f"{API}/whatsapp-templates", headers=admin, json=body(name="versions_demo")).status_code == 409  # same name and language
    assert client.post(f"{API}/whatsapp-templates", headers=admin, json=body(name="Bad Name")).status_code == 422
    r = client.put(f"{API}/whatsapp-templates/{t['id']}", headers=admin, json=body(name="versions_demo", body="Hello {{1}}, see you on {{2}}. Thank you."))
    assert r.status_code == 200 and r.json()["version"] == 2
    detail = client.get(f"{API}/whatsapp-templates/{t['id']}", headers=admin).json()
    assert [h["version"] for h in detail["history"]] == [2, 1]
    assert "see you" in detail["history"][0]["snapshot"]["body"] and "is booked" in detail["history"][1]["snapshot"]["body"]
    # an approved version is never edited in place; a new version is a new local draft
    from app.db.models import WhatsAppTemplate
    from app.db.session import SessionLocal
    from app.services import whatsapp_templates as wt
    with SessionLocal() as db:
        db.get(WhatsAppTemplate, t["id"]).origin_status = "APPROVED"
        db.commit()
    r = client.put(f"{API}/whatsapp-templates/{t['id']}", headers=admin, json=body(name="versions_demo"))
    assert r.status_code == 409 and r.json()["detail"]["code"] == "not_editable"
    nv = client.post(f"{API}/whatsapp-templates/{t['id']}/new-version", headers=admin)
    assert nv.status_code == 201 and nv.json()["name"] == "versions_demo_v2" and nv.json()["origin_status"] == "LOCAL_DRAFT"
    assert client.delete(f"{API}/whatsapp-templates/{t['id']}", headers=admin).status_code == 409  # approved: no delete
    assert client.delete(f"{API}/whatsapp-templates/{nv.json()['id']}", headers=admin).status_code == 200
    actions = audit_actions()
    assert {"whatsapp_template.create", "whatsapp_template.edit", "whatsapp_template.new_version", "whatsapp_template.delete"} <= set(actions)
    assert wt.usable  # imported name used above


def test_list_filters(client, admin):  # noqa: F811
    make_template("filter_me_fr", "fr", "REJECTED")
    items = client.get(f"{API}/whatsapp-templates", headers=admin, params={"status": "REJECTED", "language": "fr", "q": "filter_me"}).json()["items"]
    assert [i["name"] for i in items] == ["filter_me_fr"]
    assert client.get(f"{API}/whatsapp-templates", headers=admin, params={"category": "MARKETING", "q": "filter_me"}).json()["items"] == []


def test_preview_in_both_languages(client, admin):  # noqa: F811
    en = client.post(f"{API}/whatsapp-templates", headers=admin, json=body(name="preview_demo", language="en")).json()
    fr = client.post(f"{API}/whatsapp-templates", headers=admin, json=body(name="preview_demo", language="fr", body="Bonjour {{1}}, votre visite du {{2}} est prévue. Merci.")).json()
    p = client.post(f"{API}/whatsapp-templates/{en['id']}/preview", headers=admin).json()
    assert p["preview"]["body"] == "Hello Amina, your visit on Monday is booked. Thank you." and p["preview"]["sample"] is True
    assert p["siblings"][0]["language"] == "fr" and "Bonjour Amina" in p["siblings"][0]["body"]
    p2 = client.post(f"{API}/whatsapp-templates/{fr['id']}/preview", headers=admin, json={"1": "Paul", "2": "lundi"}).json()
    assert p2["preview"]["body"].startswith("Bonjour Paul, votre visite du lundi")


# ---------------------------------------------------------------- Meta: submit and sync
def test_submit_without_connection_stays_a_local_draft(client, admin, team):  # noqa: F811
    t = client.post(f"{API}/whatsapp-templates", headers=admin, json=body(name="offline_demo")).json()
    assert client.post(f"{API}/whatsapp-templates/{t['id']}/wording-approval", headers=admin).status_code == 403
    # the hospital must approve the wording first
    r = client.post(f"{API}/whatsapp-templates/{t['id']}/submit", headers=admin)
    assert r.status_code == 409 and r.json()["detail"]["code"] == "wording_not_approved"
    assert client.post(f"{API}/whatsapp-templates/{t['id']}/wording-approval", headers=team["it"]).json()["wording_approved"] is True
    r = client.post(f"{API}/whatsapp-templates/{t['id']}/submit", headers=admin)
    assert r.status_code == 200 and r.json()["ok"] is False and r.json()["code"] == "not_connected" and r.json()["connected"] is False
    assert client.get(f"{API}/whatsapp-templates/{t['id']}", headers=admin).json()["origin_status"] == "LOCAL_DRAFT"
    assert client.post(f"{API}/whatsapp-templates/sync", headers=admin).json()["code"] == "not_connected"
    # editing removes the hospital's approval
    client.put(f"{API}/whatsapp-templates/{t['id']}", headers=admin, json=body(name="offline_demo", footer="Reply STOP"))
    assert client.get(f"{API}/whatsapp-templates/{t['id']}", headers=admin).json()["wording_approved"] is False


def test_submit_with_a_mock_transport(client, admin, team, monkeypatch):  # noqa: F811
    seen = {}

    def handler(request: httpx.Request):
        seen["url"], seen["auth"], seen["json"] = str(request.url), request.headers.get("authorization"), json.loads(request.content)
        return httpx.Response(200, json={"id": "1234567890", "status": "PENDING", "category": "UTILITY"})

    connect(monkeypatch, handler)
    t = client.post(f"{API}/whatsapp-templates", headers=admin, json=body(name="submit_demo")).json()
    client.post(f"{API}/whatsapp-templates/{t['id']}/wording-approval", headers=team["it"])
    r = client.post(f"{API}/whatsapp-templates/{t['id']}/submit", headers=admin)
    assert r.status_code == 200 and r.json()["ok"] is True, r.text
    assert seen["url"] == "https://graph.facebook.com/vTEST/waba1/message_templates" and seen["auth"] == "Bearer tok"
    assert seen["json"]["name"] == "submit_demo" and seen["json"]["language"] == "en" and seen["json"]["category"] == "UTILITY"
    assert seen["json"]["components"][0]["example"] == {"body_text": [["Amina", "Monday"]]}
    got = r.json()["template"]
    assert (got["origin_status"], got["meta_template_id"], got["submitted_by"]) == ("SUBMITTED", "1234567890", me(client, admin))
    assert "whatsapp_template.submit" in audit_actions(t["id"])
    # a submitted template cannot be edited or submitted again
    assert client.put(f"{API}/whatsapp-templates/{t['id']}", headers=admin, json=body(name="submit_demo")).status_code == 409
    assert client.post(f"{API}/whatsapp-templates/{t['id']}/submit", headers=admin).status_code == 409


def test_meta_refusal_keeps_the_draft_and_hides_the_token(client, admin, team, monkeypatch):  # noqa: F811
    connect(monkeypatch, lambda r: httpx.Response(400, json={"error": {"message": "Invalid parameter. Bearer tok leaked", "code": 100}}))
    t = client.post(f"{API}/whatsapp-templates", headers=admin, json=body(name="refused_demo")).json()
    client.post(f"{API}/whatsapp-templates/{t['id']}/wording-approval", headers=team["it"])
    r = client.post(f"{API}/whatsapp-templates/{t['id']}/submit", headers=admin).json()
    assert r["ok"] is False and r["code"] == "meta_refused" and "tok" not in r["message"] and "[hidden]" in r["message"]
    assert client.get(f"{API}/whatsapp-templates/{t['id']}", headers=admin).json()["origin_status"] == "LOCAL_DRAFT"


def test_sync_statuses_reasons_missing_and_idempotence(client, admin, monkeypatch):  # noqa: F811
    from app.db.models import WhatsAppTemplate
    from app.db.session import SessionLocal
    ids = {n: make_template(n, "en", "SUBMITTED") for n in ("sync_ok", "sync_rej", "sync_gone")}
    with SessionLocal() as db:
        for i in ids.values():
            db.get(WhatsAppTemplate, i).submitted_at = __import__("app.core.security", fromlist=["utcnow"]).utcnow()
        db.commit()
    remote = [
        {"id": "m1", "name": "sync_ok", "language": "en", "status": "APPROVED", "category": "UTILITY"},
        {"id": "m2", "name": "sync_rej", "language": "en", "status": "REJECTED", "category": "UTILITY", "rejected_reason": "INCORRECT_CATEGORY"},
        {"id": "m3", "name": "only_at_meta", "language": "fr", "status": "IN_APPEAL", "category": "MARKETING",
         "components": [{"type": "BODY", "text": "Bonjour {{1}} merci.", "example": {"body_text": [["Paul"]]}}]},
        {"id": "m4", "name": "odd_status", "language": "en", "status": "SOMETHING_NEW", "category": "UTILITY", "components": [{"type": "BODY", "text": "Hi."}]},
    ]
    calls = []

    def handler(request: httpx.Request):
        calls.append(str(request.url))
        assert request.method == "GET" and "/waba1/message_templates" in str(request.url)
        return httpx.Response(200, json={"data": remote})

    connect(monkeypatch, handler)
    first = client.post(f"{API}/whatsapp-templates/sync", headers=admin).json()
    assert first["ok"] and first["imported"] == 2 and first["updated"] == 2 and first["missing"] >= 1, first  # submit_demo from the earlier test is also unknown to this fake Meta
    by = {t["name"]: t for t in client.get(f"{API}/whatsapp-templates", headers=admin).json()["items"]}
    assert by["sync_ok"]["origin_status"] == "APPROVED" and by["sync_ok"]["usable"] and by["sync_ok"]["last_synced_at"]
    assert by["sync_rej"]["origin_status"] == "REJECTED" and by["sync_rej"]["rejected_reason"] == "INCORRECT_CATEGORY"
    assert by["only_at_meta"]["origin_status"] == "SUBMITTED" and by["only_at_meta"]["variables"][0]["example"] == "Paul"
    assert by["odd_status"]["origin_status"] == "DISABLED" and by["odd_status"]["meta_status"] == "SOMETHING_NEW" and not by["odd_status"]["usable"]
    assert by["sync_gone"]["missing_at_meta"] is True and by["sync_gone"]["availability_flag"] == "missing" and not by["sync_gone"]["usable"]
    # the second run changes nothing and warns nobody again
    from sqlalchemy import func, select
    from app.db.models import Notification
    with SessionLocal() as db:
        before = db.scalar(select(func.count()).select_from(Notification).where(Notification.kind == "whatsapp_template"))
    second = client.post(f"{API}/whatsapp-templates/sync", headers=admin).json()
    assert (second["imported"], second["updated"], second["missing"]) == (0, 0, 0), second
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Notification).where(Notification.kind == "whatsapp_template")) == before
    assert "whatsapp_template.sync" in audit_actions() and "whatsapp_template.status_change" in audit_actions()
    # a rejected template can be edited again (back to a local draft) and keeps its history
    rej = by["sync_rej"]["id"]
    assert client.put(f"{API}/whatsapp-templates/{rej}", headers=admin, json=body(name="sync_rej", category="MARKETING")).json()["origin_status"] == "LOCAL_DRAFT"


def test_paused_template_is_flagged_warned_and_blocks_sending(client, admin, team, monkeypatch):  # noqa: F811
    from app.services import whatsapp_templates as wt
    make_template("pause_me", "en", "APPROVED")
    state = {"status": "APPROVED"}
    connect(monkeypatch, lambda r: httpx.Response(200, json={"data": [{"id": "p1", "name": "pause_me", "language": "en", "status": state["status"], "category": "UTILITY"}]}))
    assert client.post(f"{API}/whatsapp-templates/sync", headers=admin).json()["ok"]
    tid = next(t["id"] for t in client.get(f"{API}/whatsapp-templates", headers=admin).json()["items"] if t["name"] == "pause_me")
    head = team["agent"]
    conv = make_conv(client, head, "+237691000001")
    ok = client.post(f"{API}/conversations/{conv}/template-check", headers=head, json={"template_id": tid, "values": {"1": "Amina", "2": "Monday"}}).json()
    assert ok["ok"] is True, ok
    state["status"] = "PAUSED"
    sync = client.post(f"{API}/whatsapp-templates/sync", headers=admin).json()
    assert sync["updated"] == 1
    detail = client.get(f"{API}/whatsapp-templates/{tid}", headers=admin).json()
    assert detail["origin_status"] == "PAUSED" and detail["availability_flag"] == "paused" and detail["usable"] is False
    notes = client.get(f"{API}/notifications", headers=admin).json()["items"]
    assert any("pause_me" in n["title"] and n["link"] == "/whatsapp-templates" for n in notes)
    st = client.get(f"{API}/whatsapp-templates/status", headers=admin).json()
    assert any(f["name"] == "pause_me" for f in st["availability"]["flagged"])
    # the setup centre says so too, by name of template only
    cards = client.get(f"{API}/integrations", headers=admin)
    if cards.status_code == 200:
        assert "pause_me" in json.dumps(cards.json())
    r = client.post(f"{API}/conversations/{conv}/template-send", headers=head, json={"template_id": tid, "values": {"1": "Amina", "2": "Monday"}})
    assert r.status_code == 409 and r.json()["detail"]["code"] == "template_not_approved", r.text
    assert tid not in {i["id"] for i in client.get(f"{API}/conversations/{conv}/template-options", headers=head).json()["items"]}
    # reminders and workflows that name the template are blocked as well
    from app.db.models import Contact
    from app.db.session import SessionLocal
    from app.services import conversation as svc
    with SessionLocal() as db:
        contact = db.query(Contact).filter(Contact.phone == "+237691000001").one()
        assert svc.send_notification(db, contact, "Reminder", "reminder", template="pause_me") == "template_unavailable"
        assert wt.blocked_reason(db, "never_heard_of_it") is None  # a template that exists only at Meta is not ours to block


# ---------------------------------------------------------------- seed
def test_seed_is_idempotent_neutral_and_never_approved(client, admin, team):  # noqa: F811
    from app.services import whatsapp_templates as wt
    r1 = client.post(f"{API}/whatsapp-templates/seed", headers=admin).json()
    assert r1["created"] == 22 and r1["existing"] == 0
    r2 = client.post(f"{API}/whatsapp-templates/seed", headers=admin).json()
    assert r2["created"] == 0 and r2["existing"] == 22
    seeded = [t for t in client.get(f"{API}/whatsapp-templates", headers=admin).json()["items"] if t["seed_key"]]
    assert len(seeded) == 22
    assert {t["origin_status"] for t in seeded} == {"LOCAL_DRAFT"} and not any(t["wording_approved"] or t["usable"] for t in seeded)
    names = {t["name"] for t in seeded}
    assert names == {"appointment_confirmation", "appointment_reminder", "appointment_rescheduling", "missed_appointment_followup", "optical_order_collection",
                     "administrative_followup", "hospital_announcement", "callback_notification", "patient_satisfaction_survey", "surgery_update_notice", "optical_ready_notice"}
    assert {t["language"] for t in seeded} == {"en", "fr"}
    for t in seeded:
        assert wt.validate(t)["ok"] and all(v["example"] for v in t["variables"])
        assert t["category"] != "MARKETING" or "STOP" in t["footer"]  # marketing carries an opt-out hint
    # nothing in the seed gives advice or diagnosis
    text = " ".join(t["body"] for t in seeded).lower()
    assert not any(w in text for w in ("diagnos", "treatment", "medication", "surgery", "result"))
    assert client.post(f"{API}/whatsapp-templates/seed", headers=team["agent"]).status_code == 403


def test_seed_does_not_run_by_itself():
    from sqlalchemy import func, select
    from app.db.models import WhatsAppTemplate
    from app.db.session import SessionLocal
    import app.services.seed as seed_module
    assert "seed_templates" not in open(seed_module.__file__, encoding="utf-8").read()
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(WhatsAppTemplate).where(WhatsAppTemplate.seed_key.is_(None), WhatsAppTemplate.origin_status == "APPROVED")) is not None


# ---------------------------------------------------------------- the 24-hour window
def test_window_states():
    from app.core.security import utcnow
    from app.db.models import Contact, Conversation
    from app.services import whatsapp_templates as wt
    now = utcnow()
    c = Conversation(channel="whatsapp", is_synthetic=False, is_test=False, last_inbound_at=now - timedelta(hours=1), contact=Contact(is_synthetic=False))
    assert wt.window_info(c, now)["state"] == "open"
    c.last_inbound_at = now - timedelta(hours=23)
    w = wt.window_info(c, now)
    assert w["state"] == "closing_soon" and 3000 < w["seconds_left"] <= 3600
    c.last_inbound_at = now - timedelta(hours=24, seconds=1)
    assert wt.window_info(c, now)["state"] == "closed" and wt.window_info(c, now)["seconds_left"] == 0
    c.last_inbound_at = None
    assert wt.window_info(c, now)["state"] == "closed"
    c.channel = "webchat"
    assert wt.window_info(c, now)["applies"] is False and wt.free_text_refusal(c) is None


def test_free_text_outside_the_window_is_refused_by_the_api(client, team):  # noqa: F811
    head = team["agent"]
    closed = make_conv(client, head, "+237692000001", hours_ago=30)
    r = client.post(f"{API}/conversations/{closed}/messages", headers=head, json={"body": "Hello again"})
    assert r.status_code == 409 and r.json()["detail"]["code"] == "whatsapp_window_closed", r.text
    w = client.get(f"{API}/conversations/{closed}/whatsapp-window", headers=head).json()
    assert w["state"] == "closed" and w["simulated"] is True and w["contact_language"] == "en"
    assert client.get(f"{API}/conversations/{closed}", headers=head).json()["whatsapp_window"]["state"] == "closed"
    opened = make_conv(client, head, "+237692000002", hours_ago=2)
    assert client.post(f"{API}/conversations/{opened}/messages", headers=head, json={"body": "Hello"}).status_code == 200
    # an internal note is not a message to the patient and stays allowed
    assert client.post(f"{API}/conversations/{closed}/messages", headers=head, json={"body": "note to self", "note": True}).status_code == 200
    demo = make_conv(client, head, "+237692000003", hours_ago=90, synthetic=True)  # demo data is simulated and not held to the rule
    assert client.post(f"{API}/conversations/{demo}/messages", headers=head, json={"body": "Hello"}).status_code == 200


# ---------------------------------------------------------------- sending a template from the Inbox
VALUES = {"1": "Amina", "2": "Monday"}


def send(client, head, conv, tid, values=VALUES, **extra):
    return client.post(f"{API}/conversations/{conv}/template-send", headers=head, json={"template_id": tid, "values": values, **extra})


def test_template_send_eligibility_refusals(client, team):  # noqa: F811
    head = team["agent"]
    tid = make_template("elig_en", "en", "APPROVED")
    fr_id = make_template("elig_fr", "fr", "APPROVED", "Bonjour {{1}}, votre visite du {{2}}. Merci.")
    draft = make_template("elig_draft", "en", "LOCAL_DRAFT")
    submitted = make_template("elig_wait", "en", "SUBMITTED")
    conv = make_conv(client, head, "+237693000001")

    def code(r):
        assert r.status_code in (409, 422), r.text
        return r.json()["detail"]["code"]

    assert code(send(client, head, make_conv(client, head, "+237693000002", consent="unknown"), tid)) == "no_consent"
    assert code(send(client, head, make_conv(client, head, "+237693000003", consent="opted_out"), tid)) == "opted_out"
    assert code(send(client, head, conv, fr_id)) == "language_mismatch"
    assert code(send(client, head, conv, draft)) == "template_not_approved"
    assert code(send(client, head, conv, submitted)) == "template_not_approved"
    assert code(send(client, head, conv, "nope")) == "template_not_found"
    assert code(send(client, head, conv, tid, {"1": "Amina"})) == "variable_missing"
    assert code(send(client, head, make_conv(client, head, "+237693000004", own=False), tid)) == "not_in_control"
    web = make_conv(client, head, "+237693000005")
    from app.db.models import Contact
    from app.db.session import SessionLocal
    with SessionLocal() as db:
        db.query(Contact).filter(Contact.phone == "+237693000005").one().phone = "web:abc"
        db.commit()
    assert code(send(client, head, web, tid)) == "phone_invalid"
    assert "whatsapp_template.send_refused" in audit_actions(conv)
    # a French-speaking patient gets the French template, and the options list puts it first
    fr_conv = make_conv(client, head, "+237693000006", lang="fr")
    opts = client.get(f"{API}/conversations/{fr_conv}/template-options", headers=head).json()
    assert opts["contact_language"] == "fr" and opts["items"][0]["language"] == "fr" and opts["items"][0]["language_match"] is True
    assert {i["origin_status"] for i in opts["items"]} == {"APPROVED"}
    assert code(send(client, head, fr_conv, tid)) == "language_mismatch"
    check = client.post(f"{API}/conversations/{fr_conv}/template-check", headers=head, json={"template_id": fr_id, "values": VALUES}).json()
    assert check["ok"] and check["preview"]["body"].startswith("Bonjour Amina")


def test_simulated_send_never_reports_real_delivery(client, team):  # noqa: F811
    head = team["agent"]
    tid = make_template("sim_en", "en", "APPROVED")
    conv = make_conv(client, head, "+237694000001")
    r = send(client, head, conv, tid, idempotency_key="key-sim-1")
    assert r.status_code == 200, r.text
    got = r.json()
    assert got["delivery_status"] == "simulated" and got["simulated"] is True and got["meta"]["simulated"] is True
    assert got["body"] == "Hello Amina, your visit is on Monday. Thank you."
    thread = client.get(f"{API}/conversations/{conv}", headers=head).json()
    last = thread["messages"][-1]
    assert last["delivery_status"] == "simulated" and last["meta"]["kind"] == "template" and last["meta"]["template_name"] == "sim_en"
    assert last["delivery_status"] not in ("sent", "delivered", "read")
    assert "whatsapp_template.send" in audit_actions(conv)
    # the same key sends nothing a second time
    again = send(client, head, conv, tid, idempotency_key="key-sim-1").json()
    assert again["duplicate"] is True and again["id"] == got["id"]
    assert send(client, head, conv, tid, values={**VALUES, "1": "Other"}, idempotency_key="key-sim-1").status_code == 409
    thread = client.get(f"{API}/conversations/{conv}", headers=head).json()
    assert len([m for m in thread["messages"] if (m["meta"] or {}).get("kind") == "template"]) == 1
    check = client.post(f"{API}/conversations/{conv}/template-check", headers=head, json={"template_id": tid, "values": VALUES}).json()
    assert check["simulated"] is True


class FakeSender:
    def __init__(self, results):
        self.results, self.calls = list(results), []

    def send_template(self, to, name, language_code, components=None):
        self.calls.append({"to": to, "name": name, "language": language_code, "components": components})
        return self.results.pop(0)


def test_live_send_payload_failure_and_explicit_retry(client, team, monkeypatch):  # noqa: F811
    from app.core.config import get_settings
    from app.services import whatsapp_templates as wt
    head = team["agent"]
    monkeypatch.setattr(get_settings(), "whatsapp_live_enabled", True)
    fake = FakeSender([{"ok": False, "external_id": None, "status": "failed", "error": "rate limited", "retryable": True},
                       {"ok": True, "external_id": "wamid.1", "status": "sent"},
                       {"ok": False, "external_id": None, "status": "failed", "error": '{"error":{"code":131030}}', "retryable": False}])
    monkeypatch.setattr(wt, "live_sender", lambda: fake)
    tid = make_template("live_en", "en", "APPROVED")
    conv = make_conv(client, head, "+237695000001")
    assert client.get(f"{API}/conversations/{conv}/whatsapp-window", headers=head).json()["simulated"] is False
    assert send(client, head, conv, tid).status_code == 422
    first = send(client, head, conv, tid, idempotency_key="live-test").json()
    assert send(client, head, conv, tid, idempotency_key="live-test").json()["id"] == first["id"]
    assert first["delivery_status"] == "failed" and first["meta"]["retryable"] is True and "rate limited" in first["meta"]["delivery_error"]
    assert fake.calls[0] == {"to": "+237695000001", "name": "live_en", "language": "en",
                             "components": [{"type": "body", "parameters": [{"type": "text", "text": "Amina"}, {"type": "text", "text": "Monday"}]}]}
    assert len(fake.calls) == 1  # nothing was sent again silently
    retried = client.post(f"{API}/conversations/{conv}/messages/{first['id']}/template-retry", headers=head)
    assert retried.status_code == 200 and retried.json()["delivery_status"] == "sent" and retried.json()["meta"]["retry_of"] == first["id"]
    assert len(fake.calls) == 2
    # the first failure is closed: a second retry is refused, and a successful message cannot be retried
    assert client.post(f"{API}/conversations/{conv}/messages/{first['id']}/template-retry", headers=head).json()["detail"]["code"] == "not_retryable"
    assert client.post(f"{API}/conversations/{conv}/messages/{retried.json()['id']}/template-retry", headers=head).json()["detail"]["code"] == "not_failed"
    # a refusal by WhatsApp itself is not worth repeating
    hard = send(client, head, conv, tid, {"1": "Amina", "2": "Tuesday"}, idempotency_key="hard-test").json()
    assert hard["delivery_status"] == "failed" and hard["meta"]["retryable"] is False
    assert client.post(f"{API}/conversations/{conv}/messages/{hard['id']}/template-retry", headers=head).json()["detail"]["code"] == "not_retryable"
    assert len(fake.calls) == 3
    # a contact who opts out in the meantime is not written to, even by a retry of an earlier failure
    from app.db.models import Contact
    from app.db.session import SessionLocal
    with SessionLocal() as db:
        db.query(Contact).filter(Contact.phone == "+237695000001").one().consent_status = "opted_out"
        db.commit()
    assert send(client, head, conv, tid, {"1": "Amina", "2": "Wednesday"}).json()["detail"]["code"] == "opted_out"
    assert len(fake.calls) == 3


def test_only_the_assigned_agent_may_send(client, team):  # noqa: F811
    tid = make_template("owner_en", "en", "APPROVED")
    conv = make_conv(client, team["agent"], "+237696000001")
    r = send(client, team["boss"], conv, tid)  # a different person than the one who holds the conversation
    assert r.status_code == 409 and r.json()["detail"]["code"] == "not_in_control"


# ---------------------------------------------------------------- permissions
def test_permission_boundaries(client, admin, team):  # noqa: F811
    agent, boss, it = team["agent"], team["boss"], team["it"]
    tid = make_template("perm_demo", "en", "LOCAL_DRAFT")
    # agents may look, not change
    assert client.get(f"{API}/whatsapp-templates", headers=agent).status_code == 200
    assert client.get(f"{API}/whatsapp-templates/{tid}", headers=agent).status_code == 200
    assert client.post(f"{API}/whatsapp-templates", headers=agent, json=body(name="agent_made")).status_code == 403
    assert client.put(f"{API}/whatsapp-templates/{tid}", headers=agent, json=body(name="perm_demo")).status_code == 403
    assert client.delete(f"{API}/whatsapp-templates/{tid}", headers=agent).status_code == 403
    assert client.post(f"{API}/whatsapp-templates/{tid}/submit", headers=agent).status_code == 403
    assert client.post(f"{API}/whatsapp-templates/sync", headers=agent).status_code == 403
    assert client.post(f"{API}/whatsapp-templates/{tid}/wording-approval", headers=agent).status_code == 403
    # supervisors manage drafts but do not talk to Meta
    assert client.post(f"{API}/whatsapp-templates", headers=boss, json=body(name="boss_made")).status_code == 201
    assert client.post(f"{API}/whatsapp-templates/{tid}/submit", headers=boss).status_code == 403
    assert client.post(f"{API}/whatsapp-templates/sync", headers=boss).status_code == 403
    # administrators may
    assert client.post(f"{API}/whatsapp-templates/sync", headers=it).status_code == 200
    assert client.post(f"{API}/whatsapp-templates/{tid}/wording-approval", headers=it).status_code == 200
    assert client.post(f"{API}/whatsapp-templates/{tid}/submit", headers=it).json()["code"] == "not_connected"
    # nobody signed out
    assert client.get(f"{API}/whatsapp-templates").status_code == 401
    # template sending needs the right to reply
    from tests.test_api import make_user as mk
    ro = mk(client, admin, "Read-only Executive", "ro@wat.test")
    assert client.get(f"{API}/whatsapp-templates", headers=ro).status_code == 403
    assert client.post(f"{API}/conversations/x/template-send", headers=ro, json={"template_id": tid}).status_code == 403


def test_status_never_reveals_secret_values(client, admin):  # noqa: F811
    text = client.get(f"{API}/whatsapp-templates/status", headers=admin).text
    from app.core.config import get_settings
    s = get_settings()
    for secret in (s.whatsapp_app_secret, s.whatsapp_verify_token):
        assert not secret or secret not in text
    assert json.loads(text)["connected"] is False
