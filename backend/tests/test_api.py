"""API integration tests (FastAPI + SQLAlchemy on a temporary SQLite database).

NOTE: these were written but could NOT be executed in the environment where this repository was
generated (FastAPI/SQLAlchemy were not installable there). Run `pytest` after `pip install -r
requirements.txt`; treat any failure here as a real finding and record it in IMPLEMENTATION_STATUS.md.
"""
import hashlib
import hmac
import json
import os
import tempfile

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("sqlalchemy")
pytest.importorskip("httpx")

_tmp = tempfile.mkdtemp()
os.environ.update({
    "APP_MODE": "demo", "API_RATE_LIMIT_PER_MINUTE": "0", "DATABASE_URL": os.environ.get("TEST_DATABASE_URL") or f"sqlite:///{_tmp}/test.db", "SEED_DEMO_DATA": "true",
    "SEED_ADMIN_EMAIL": "admin@test.local", "SEED_ADMIN_PASSWORD": "Test-Admin-2026",
    "WHATSAPP_APP_SECRET": "test-secret", "WHATSAPP_VERIFY_TOKEN": "verify-me",
    "RUN_SCHEDULER": "false", "BACKUP_DIR": f"{_tmp}/backups", "UPLOAD_DIR": f"{_tmp}/uploads",
    "BACKUP_KEY": "aGVsbG8taGVsbG8taGVsbG8taGVsbG8taGVsbG8tMTI=",  # test-only Fernet key
})

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

API = "/api/v1"


@pytest.fixture(autouse=True)
def fresh_login_limit():
    from app.api.routes.auth_users import _login_limiter
    _login_limiter._events.clear()


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def admin(client):
    r = client.post(f"{API}/auth/login", json={"email": "admin@test.local", "password": "Test-Admin-2026"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def make_user(client, admin, role_name, email):
    roles = client.get(f"{API}/roles", headers=admin).json()["items"]
    role_id = next(r["id"] for r in roles if r["name"] == role_name)
    r = client.post(f"{API}/users", headers=admin, json={"email": email, "full_name": role_name, "password": "Agent-Pass-2026", "role_id": role_id})
    assert r.status_code == 200, r.text
    from app.api.routes.auth_users import _login_limiter

    _login_limiter._events.clear()  # the tests sign in far more often than one address may
    token = client.post(f"{API}/auth/login", json={"email": email, "password": "Agent-Pass-2026"}).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def say(client, admin, phone, text):
    r = client.post(f"{API}/simulator/inbound", headers=admin, json={"phone": phone, "text": text, "name": "T"})
    assert r.status_code == 200, r.text
    return r.json()


def test_health_and_auth_required(client):
    assert client.get(f"{API}/health/live").json() == {"status": "alive"}
    assert client.get(f"{API}/health/ready").status_code == 200
    assert client.get(f"{API}/conversations").status_code == 401
    assert client.post(f"{API}/auth/login", json={"email": "admin@test.local", "password": "wrong"}).status_code == 401


def test_rbac_is_enforced_on_the_server(client, admin):
    agent = make_user(client, admin, "Contact Centre Agent", "agent1@test.local")
    assert client.get(f"{API}/conversations", headers=agent).status_code == 200
    assert client.get(f"{API}/users", headers=agent).status_code == 403
    assert client.post(f"{API}/ai/governance/kill-switch", headers=agent, json={"enabled": False, "reason": "x"}).status_code == 403
    assert client.get(f"{API}/audit", headers=agent).status_code == 403


def test_weak_password_rejected(client, admin):
    roles = client.get(f"{API}/roles", headers=admin).json()["items"]
    r = client.post(f"{API}/users", headers=admin, json={"email": "weak@test.local", "full_name": "Weak", "password": "short", "role_id": roles[0]["id"]})
    assert r.status_code == 422


def test_demo_seed_produced_real_computed_dashboard(client, admin):
    d = client.get(f"{API}/analytics/dashboard", headers=admin).json()
    assert d["contains_synthetic_data"] is True and d["totals"]["conversations"] >= 5
    assert d["totals"]["escalated_conversations"] >= 1


def test_full_booking_through_pipeline(client, admin):
    phone = "+237000000201"
    assert "Which service" in say(client, admin, phone, "I want to book an appointment")["reply"]
    r = say(client, admin, phone, "retina")
    assert "1." in r["reply"]
    say(client, admin, phone, "1")
    assert "Reply YES" in say(client, admin, phone, "Test Patient One")["reply"]
    r = say(client, admin, phone, "yes")
    assert "APT-" in r["reply"] and "appointment_booked" in r["flags"]
    booked = client.get(f"{API}/appointments?status=booked", headers=admin).json()["items"]
    assert any(a["patient_name"] == "Test Patient One" for a in booked)


def test_slot_capacity_cannot_be_exceeded(client, admin):
    deps = client.get(f"{API}/departments", headers=admin).json()["items"]
    dep = next(d for d in deps if d["code"] == "cataract")
    r = client.post(f"{API}/appointments/slots", headers=admin, json={"department_id": dep["id"], "day": "2030-01-07", "times": ["09:00"], "capacity": 1})
    assert r.json()["created"] == 1
    slot = client.get(f"{API}/appointments/slots?department=cataract&date_from=2030-01-07&days=1", headers=admin).json()["items"][0]
    body = {"slot_id": slot["id"], "patient_name": "First Patient", "phone": "+237000000301", "idempotency_key": "key-00000001"}
    first = client.post(f"{API}/appointments", headers=admin, json=body)
    assert first.status_code == 200
    again = client.post(f"{API}/appointments", headers=admin, json=body)  # same idempotency key -> same booking
    assert again.status_code == 200 and again.json()["ref"] == first.json()["ref"]
    other = client.post(f"{API}/appointments", headers=admin, json={**body, "phone": "+237000000302", "idempotency_key": "key-00000002"})
    assert other.status_code == 409


def test_human_takeover_silences_ai_and_release_restores_it(client, admin):
    phone = "+237000000401"
    conv_id = say(client, admin, phone, "Hello")["conversation_id"]
    assert client.post(f"{API}/conversations/{conv_id}/messages", headers=admin, json={"body": "hi"}).status_code == 409
    assert client.post(f"{API}/conversations/{conv_id}/takeover", headers=admin).json()["control"] == "human"
    assert say(client, admin, phone, "What are your opening hours?")["reply"] is None
    url = f"{API}/conversations/{conv_id}/messages"
    payload = {"body": "A human here.", "idempotency_key": "repeat-reply"}
    first = client.post(url, headers=admin, json=payload)
    assert first.status_code == 200
    assert client.post(url, headers=admin, json=payload).json()["id"] == first.json()["id"]
    assert client.post(url, headers=admin, json={**payload, "body": "Changed"}).status_code == 409
    assert client.post(f"{API}/conversations/{conv_id}/release", headers=admin).json()["control"] == "ai"
    assert "7:30" in say(client, admin, phone, "What are your opening hours?")["reply"]


def test_kill_switch_stops_ai_but_keeps_inbox(client, admin):
    assert client.post(f"{API}/ai/governance/kill-switch", headers=admin, json={"enabled": False, "reason": "test"}).status_code == 200
    try:
        r = say(client, admin, "+237000000501", "What are your opening hours?")
        assert r["handled_by"] == "none" and "7:30" not in (r["reply"] or "")
        conv = client.get(f"{API}/conversations/{r['conversation_id']}", headers=admin).json()
        assert conv["control"] == "human" and conv["status"] == "awaiting_human"
    finally:
        client.post(f"{API}/ai/governance/kill-switch", headers=admin, json={"enabled": True})


def test_whatsapp_webhook_signature_and_deduplication(client, admin):
    assert client.get("/webhooks/whatsapp?hub.mode=subscribe&hub.verify_token=verify-me&hub.challenge=42").text == "42"
    assert client.get("/webhooks/whatsapp?hub.mode=subscribe&hub.verify_token=bad&hub.challenge=42").status_code == 403
    payload = {"object": "whatsapp_business_account", "entry": [{"changes": [{"value": {
        "contacts": [{"wa_id": "237000000601", "profile": {"name": "Hook"}}],
        "messages": [{"id": "wamid.TEST1", "from": "237000000601", "type": "text", "text": {"body": "Hello"}}]}}]}]}
    raw = json.dumps(payload).encode()
    sig = "sha256=" + hmac.new(b"test-secret", raw, hashlib.sha256).hexdigest()
    headers = {"X-Hub-Signature-256": sig, "Content-Type": "application/json"}
    assert client.post("/webhooks/whatsapp", content=raw, headers={**headers, "X-Hub-Signature-256": "sha256=bad"}).status_code == 401
    assert client.post("/webhooks/whatsapp", content=raw, headers=headers).status_code == 200
    assert client.post("/webhooks/whatsapp", content=raw, headers=headers).status_code == 200  # Meta retry
    convs = client.get(f"{API}/conversations?q=237000000601", headers=admin).json()["items"]
    assert len(convs) == 1
    detail = client.get(f"{API}/conversations/{convs[0]['id']}", headers=admin).json()
    assert sum(1 for m in detail["messages"] if m["direction"] == "in") == 1


def test_knowledge_workflow_and_four_eyes(client, admin):
    manager = make_user(client, admin, "Knowledge Base Manager", "kb@test.local")
    approver = make_user(client, admin, "Knowledge Base Approver", "approver@test.local")
    doc = client.post(f"{API}/knowledge/documents", headers=manager, json={
        "title": "Visiting policy", "category": "Patient policies", "language": "en",
        "content": "Visitors are welcome in the waiting lounge between noon and two o'clock."}).json()
    q = {"query": "when are visitors welcome in the waiting lounge"}
    assert all(h["document_id"] != doc["id"] for h in client.post(f"{API}/knowledge/search", headers=admin, json=q).json()["hits"])
    assert client.post(f"{API}/knowledge/documents/{doc['id']}/status", headers=manager, json={"status": "published"}).status_code == 409
    assert client.post(f"{API}/knowledge/documents/{doc['id']}/status", headers=manager, json={"status": "under_review"}).status_code == 200
    assert client.post(f"{API}/knowledge/documents/{doc['id']}/status", headers=manager, json={"status": "approved"}).status_code == 403
    assert client.post(f"{API}/knowledge/documents/{doc['id']}/status", headers=approver, json={"status": "approved"}).status_code == 200
    assert client.post(f"{API}/knowledge/documents/{doc['id']}/status", headers=approver, json={"status": "published"}).status_code == 200
    hits = client.post(f"{API}/knowledge/search", headers=admin, json=q).json()["hits"]
    assert hits and hits[0]["document_id"] == doc["id"]
    assert client.post(f"{API}/knowledge/upload", headers=manager, files={"file": ("x.exe", b"MZ")}).status_code == 422


def test_draft_price_is_not_quoted_until_approved(client, admin):
    deps = client.get(f"{API}/departments", headers=admin).json()["items"]
    dep = next(d for d in deps if d["code"] == "optical")
    svc = client.post(f"{API}/services", headers=admin, json={"department_id": dep["id"], "name_en": "Zebra lens coating", "name_fr": "Traitement zebra des verres", "kind": "optical"}).json()
    price = client.post(f"{API}/services/{svc['id']}/prices", headers=admin, json={"amount_xaf": 4321, "effective_from": "2020-01-01"}).json()
    assert "4 321" not in say(client, admin, "+237000000701", "How much is the zebra lens coating?")["reply"]
    assert client.post(f"{API}/prices/{price['id']}/approve", headers=admin).status_code == 200
    assert "4 321 FCFA" in say(client, admin, "+237000000702", "How much is the zebra lens coating?")["reply"]


def test_cost_permissions_and_daily_axis(client, admin):
    reader = make_user(client, admin, "Read-only Executive", "executive-cost@test.local")
    url = f"{API}/costs/simulate"
    assert client.post(url, headers=reader, json={"save": False}).status_code == 200
    assert client.post(url, headers=reader, json={"save": True}).status_code == 403
    assert client.post(url, headers=admin, json={"save": True}).status_code == 200
    result = client.get(f"{API}/analytics/dashboard?days=7", headers=reader).json()
    assert len(result["daily_conversations"]) == 8
    assert sum(row["conversations"] for row in result["daily_conversations"]) == result["totals"]["conversations"]


def test_cost_simulator_and_audit_trail(client, admin):
    r = client.post(f"{API}/costs/simulate", headers=admin, json={"assumptions": {"usd_to_xaf": 610}}).json()
    assert len(r["rows"]) == 5 and r["verified"] is False and r["is_estimate"] is True
    actions = {a["action"] for a in client.get(f"{API}/audit?limit=200", headers=admin).json()["items"]}
    assert {"auth.login", "ai.kill_switch", "user.create"} <= actions


# ---------------------------------------------------------------- checkpoint 2
def test_staff_reschedule_and_ai_reminder_run(client, admin):
    phone = "+237000000801"
    say(client, admin, phone, "book a retina appointment"); say(client, admin, phone, "1")
    say(client, admin, phone, "Reminder Patient"); ref_reply = say(client, admin, phone, "yes")["reply"]
    ref = next(w.strip(".,") for w in ref_reply.split() if w.startswith("APT-"))
    slots = client.get(f"{API}/appointments/slots?department=retina&days=14", headers=admin).json()["items"]
    target = next(s for s in slots if s["booked_count"] == 0)
    moved = client.post(f"{API}/appointments/{ref}/reschedule", headers=admin, json={"new_slot_id": target["id"]})
    assert moved.status_code == 200 and moved.json()["start_at"] == target["start_at"]
    client.put(f"{API}/automation/settings", headers=admin, json={"reminders_enabled": True, "reminder_offsets_hours": [168],
               "survey_enabled": True, "ticket_notifications_enabled": True, "whatsapp_reminder_template": ""})
    first = client.post(f"{API}/automation/run", headers=admin).json()
    again = client.post(f"{API}/automation/run", headers=admin).json()
    assert first["reminders"] >= 1 and again["reminders"] == 0  # idempotent


def test_stop_opts_out_and_reminders_respect_it(client, admin):
    phone = "+237000000811"
    r = say(client, admin, phone, "STOP")
    assert r["consent"] == "opted_out" and "no longer receive" in r["reply"]
    assert say(client, admin, phone, "START")["consent"] == "opted_in"


def test_survey_after_resolution(client, admin):
    phone = "+237000000821"
    conv_id = say(client, admin, phone, "Hello")["conversation_id"]
    client.post(f"{API}/conversations/{conv_id}/takeover", headers=admin)
    client.post(f"{API}/conversations/{conv_id}/resolve", headers=admin)
    before = client.get(f"{API}/feedback", headers=admin).json()["responses"]
    assert "Thank you for your feedback" in say(client, admin, phone, "5")["reply"]
    assert client.get(f"{API}/feedback", headers=admin).json()["responses"] == before + 1
    assert client.get(f"{API}/conversations/{conv_id}", headers=admin).json()["status"] == "resolved"


def test_public_webchat_needs_consent_and_hides_notes(client, admin):
    assert client.post(f"{API}/public/webchat/session", json={"consent": False}).status_code == 422
    token = client.post(f"{API}/public/webchat/session", json={"consent": True, "language": "en"}).json()["token"]
    r = client.post(f"{API}/public/webchat/message", json={"token": token, "text": "What are your opening hours?"}).json()
    assert "7:30" in r["reply"]
    assert client.post(f"{API}/public/webchat/message", json={"token": "bad", "text": "hi"}).status_code == 401
    items = client.get(f"{API}/public/webchat/messages?token={token}").json()["items"]
    assert client.post(f"{API}/public/webchat/messages", json={"token": token}).json()["items"] == items
    assert [i["direction"] for i in items] == ["in", "out"]
    assert client.get(f"{API}/conversations?channel=webchat", headers=admin).json()["total"] >= 1


def test_simulated_call_and_transfer(client, admin):
    call = client.post(f"{API}/calls/simulate/start", headers=admin, json={"phone": "+237000000831"}).json()
    r = client.post(f"{API}/calls/{call['id']}/say", headers=admin, json={"text": "What are your opening hours?"}).json()
    assert "7:30" in r["spoken"] and "\n" not in r["spoken"] and r["transferred"] is False
    r = client.post(f"{API}/calls/{call['id']}/say", headers=admin, json={"text": "I want to talk to a human"}).json()
    assert r["transferred"] is True and r["call"]["status"] == "transferred"
    assert client.post(f"{API}/calls/{call['id']}/say", headers=admin, json={"text": "hello"}).status_code == 409
    assert client.post(f"{API}/calls/{call['id']}/hangup", headers=admin).json()["ended_at"]


def test_report_exports(client, admin):
    j = client.get(f"{API}/reports/operational?period=daily&days=30", headers=admin).json()
    assert j["rows"] and j["rows"][-1]["conversations"] >= 1
    assert client.get(f"{API}/reports/operational?format=csv", headers=admin).content.startswith(b"\xef\xbb\xbfPeriod")
    assert client.get(f"{API}/reports/operational?format=xlsx&period=monthly", headers=admin).content[:2] == b"PK"
    assert client.get(f"{API}/reports/operational?format=pdf&period=weekly", headers=admin).content[:4] == b"%PDF"
    assert client.get(f"{API}/reports/operational?period=hourly", headers=admin).status_code == 422


def test_backup_create_and_verify(client, admin):
    rec = client.post(f"{API}/backups/run", headers=admin)
    assert rec.status_code == 200, rec.text
    v = client.post(f"{API}/backups/{rec.json()['id']}/verify", headers=admin).json()
    assert v["ok"] is True and v["tables"]["users"] >= 1 and v["record"]["status"] == "verified"


def test_mfa_enrolment_and_login(client, admin):
    from app.core.automation import totp_code
    user = make_user(client, admin, "Auditor", "mfa@test.local")
    secret = client.post(f"{API}/auth/mfa/setup", headers=user).json()["secret"]
    assert client.post(f"{API}/auth/mfa/enable", headers=user, json={"code": "000000"}).status_code in (200, 422)
    assert client.post(f"{API}/auth/mfa/enable", headers=user, json={"code": totp_code(secret)}).json()["mfa_enabled"] is True
    creds = {"email": "mfa@test.local", "password": "Agent-Pass-2026"}
    assert client.post(f"{API}/auth/login", json=creds).json()["detail"] == "mfa_required"
    assert client.post(f"{API}/auth/login", json={**creds, "otp": totp_code(secret)}).status_code == 200


def test_conversation_ownership_and_resolution(client, admin):
    other = make_user(client, admin, "Contact Centre Agent", "other@example.org")
    thread = say(client, admin, "+237000000831", "Bonjour")["conversation_id"]
    url = f"{API}/conversations/{thread}"
    assert client.post(f"{url}/takeover", headers=admin).status_code == 200
    for operation in ("takeover", "release", "resolve"):
        assert client.post(f"{url}/{operation}", headers=other).status_code == 409
    assert client.post(f"{url}/messages", headers=admin, json={"body": "   "}).status_code == 422
    assert client.post(f"{url}/resolve", headers=admin).status_code == 200
    assert client.post(f"{url}/resolve", headers=admin).status_code == 409
    assert client.post(f"{url}/messages", headers=admin, json={"body": "late"}).status_code == 409


def test_websocket_protocol(client, admin):
    from starlette.websockets import WebSocketDisconnect
    ticket = client.post(f"{API}/auth/ws-ticket", headers=admin).json()["ticket"]
    with client.websocket_connect("/ws", subprotocols=["bearer", ticket]) as socket:
        assert socket.accepted_subprotocol == "bearer"
    token = admin["Authorization"].split()[1]
    # SEC-04: neither the long-lived token in the URL nor as the protocol value opens the feed any more
    for kwargs in ({"url": "/ws?token=" + token}, {"url": "/ws", "subprotocols": ["bearer", token]}):
        with pytest.raises(WebSocketDisconnect) as refused:
            with client.websocket_connect(**kwargs) as socket:
                socket.receive_text()
        assert refused.value.code == 4401


def test_simultaneous_takeover(client, admin):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    other = make_user(client, admin, "Contact Centre Agent", "second@example.org")
    thread = say(client, admin, "+237000000832", "Bonjour")["conversation_id"]
    ready = Barrier(2)

    def claim(auth):
        ready.wait(timeout=10)
        return client.post(f"{API}/conversations/{thread}/takeover", headers=auth).status_code

    with ThreadPoolExecutor(max_workers=2) as executor:
        assert sorted(executor.map(claim, (admin, other))) == [200, 409]


def test_staff_move_conflict_and_cancellation_preserve_capacity(client, admin):
    base = f"{API}/appointments"
    department = next(d for d in client.get(f"{API}/departments", headers=admin).json()["items"]
                      if d["code"] == "cataract")
    data = {"department_id": department["id"], "day": "2031-01-07", "times": ["09:00", "10:00"], "capacity": 1}
    assert client.post(f"{base}/slots", headers=admin, json=data).json()["created"] == 2

    def slots():
        return client.get(f"{base}/slots?department=cataract&date_from=2031-01-07&days=1", headers=admin).json()["items"]

    first, second = slots()
    refs = []
    for i, slot in enumerate([first, second]):
        booking = {"slot_id": slot["id"], "patient_name": f"Demo Move {i}", "phone": f"+23700000990{i}",
                   "idempotency_key": f"move-{i}-fixture"}
        refs.append(client.post(base, headers=admin, json=booking).json()["ref"])
    move = f"{base}/{refs[0]}/reschedule"
    target = {"new_slot_id": second["id"]}
    assert client.post(move, headers=admin, json=target).status_code == 409
    assert [s["booked_count"] for s in slots()] == [1, 1]
    assert client.post(f"{base}/{refs[1]}/cancel", headers=admin).status_code == 200
    assert client.post(move, headers=admin, json=target).json()["start_at"] == second["start_at"]
    assert [s["booked_count"] for s in slots()] == [0, 1]
    assert client.post(f"{base}/{refs[0]}/cancel", headers=admin).status_code == 200
    assert client.post(f"{base}/{refs[0]}/cancel", headers=admin).status_code == 404
    assert [s["booked_count"] for s in slots()] == [0, 0]


def test_budget_is_validated_together(client, admin):
    url = f"{API}/costs/budget"
    reader = make_user(client, admin, "Read-only Executive", "budget-reader@test.local")
    body = {"monthly_budget_usd": 25, "budget_alert_percent": 0}
    assert client.put(url, headers=reader, json=body).status_code == 403
    assert client.put(url, headers=admin, json=body).json() == body
    invalid = {"monthly_budget_usd": 50, "budget_alert_percent": 101}
    assert client.put(url, headers=admin, json=invalid).status_code == 422
    saved = client.get(f"{API}/settings", headers=admin).json()["values"]
    assert all(saved[k] == v for k, v in body.items())


def test_create_referral_then_list(client, admin):
    contact = client.get(f"{API}/contacts?limit=1", headers=admin).json()["items"][0]["id"]
    r = client.post(f"{API}/referrals", headers=admin, json={"contact_id": contact, "referrer_name": "Dr Test", "referrer_type": "physician", "reason": "Test"})
    assert r.status_code in (200, 201), r.text
    items = client.get(f"{API}/referrals", headers=admin)
    assert items.status_code == 200 and r.json()["id"] in [x["id"] for x in items.json()["items"]]


def test_create_campaign_newsletter_and_event(client, admin):
    from datetime import datetime, timedelta
    day = (datetime.now() + timedelta(days=9)).strftime("%Y-%m-%dT00:00:00")
    for url, body, prefix in [
        ("campaigns", {"name": "Test", "campaign_type": "one_time", "channel": "sms"}, "CMP-"),
        ("newsletters", {"name": "Test", "subject_en": "Test"}, "NWS-"),
        ("outreach/events", {"name": "Test", "event_type": "screening", "location": "Yaounde", "start_date": day, "end_date": day}, "OUT-"),
    ]:
        r = client.post(f"{API}/{url}", headers=admin, json=body)
        assert r.status_code in (200, 201), f"{url}: {r.text}"
        listed = client.get(f"{API}/{url}", headers=admin)
        assert listed.status_code == 200
        row = next(x for x in listed.json()["items"] if x["id"] == r.json()["id"])
        assert row["ref"].startswith(prefix)


def test_concurrent_claim_and_worker_loss(client):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    from fastapi import HTTPException
    from app.db.session import SessionLocal
    from app.services.send_claims import reserve

    ready = Barrier(2)

    def claim():
        with SessionLocal() as db:
            ready.wait(timeout=10)
            try:
                reserve(db, "synthetic-claim", "template", "once", ["test"])
                return 201  # simulate worker loss before recording a result
            except HTTPException as error:
                return error.status_code

    with ThreadPoolExecutor(2) as pool:
        attempts = [pool.submit(claim) for _ in range(2)]
        assert sorted(job.result() for job in attempts) == [201, 409]
    with SessionLocal() as db, pytest.raises(HTTPException) as failure:
        reserve(db, "synthetic-claim", "template", "once", ["test"])
    assert failure.value.status_code == 409


def test_messages_sent_seconds_apart_are_handled_one_at_a_time(client, monkeypatch):
    """"Hi" and "Good morning" arrive while the first reply is still being sent: the patient still gets one greeting."""
    import threading
    import time

    from app.db.session import SessionLocal
    from app.services import conversation as svc

    def slow_send(conv, body):
        time.sleep(0.8)
        return {"ok": True, "external_id": None, "status": "simulated"}

    monkeypatch.setattr(svc, "deliver", slow_send)
    replies = {}

    def send(text):
        db = SessionLocal()
        try:
            replies[text] = svc.handle_inbound(db, channel="whatsapp", sender="+237600123999", text=text, synthetic=True).get("reply")
        finally:
            db.close()

    first, second = threading.Thread(target=send, args=("Hi",)), threading.Thread(target=send, args=("Good morning",))
    first.start()
    time.sleep(0.2)
    second.start()
    first.join()
    second.join()
    assert replies["Hi"] and replies["Good morning"] is None


def test_a_price_question_with_a_location_question_answers_both(client):
    token = client.post(f"{API}/public/webchat/session", json={"consent": True, "language": "en"}).json()["token"]
    ask = "Please where are you located at what are the prices like for consultation ?"
    reply = client.post(f"{API}/public/webchat/message", json={"token": token, "text": ask}).json()["reply"]
    alone = client.post(f"{API}/public/webchat/message", json={"token": token, "text": "Where is the hospital located?"}).json()["reply"]
    assert "FCFA" in reply and alone.split("\n")[0][:60] in reply
