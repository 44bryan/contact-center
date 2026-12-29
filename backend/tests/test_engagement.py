"""VIP, patient memory, message calendar and feedback requests."""
from datetime import timedelta

from app.core.security import utcnow
from app.db.models import FeedbackRequest, SurveyResponse
from tests.test_api import API, admin, client  # noqa: F401

PHONE = "+237677800777"


def _say(client, admin, text, name="Memory Sim"):  # noqa: F811
    return client.post(f"{API}/simulator/inbound", headers=admin, json={"phone": PHONE, "name": name, "text": text}).json()


def test_vip_priority_memory_and_erase(client, admin):  # noqa: F811
    first = _say(client, admin, "Hello")
    cid = client.get(f"{API}/conversations/{first['conversation_id']}", headers=admin).json()["contact"]["id"]
    assert client.put(f"{API}/contacts/{cid}/vip", headers=admin, json={"note": "Board member"}).json() == {"vip": True}
    r = _say(client, admin, "I need help with my glasses")
    conv = client.get(f"{API}/conversations/{r['conversation_id']}", headers=admin).json()
    assert conv["priority"] in ("high", "urgent")
    assert any(v["contact_id"] == cid for v in client.get(f"{API}/vip", headers=admin).json()["items"])
    from app.db.models import Contact
    from app.db.session import SessionLocal
    from app.services import memory
    with SessionLocal() as db:  # simulator chats are test traffic and are not remembered, so remember directly
        memory.remember(db, db.get(Contact, cid), language="en", intent="optical", names=["Marie Ndi"])
        db.commit()
    facts = client.get(f"{API}/contacts/{cid}/memory", headers=admin).json()["facts"]
    assert facts["name"] == "Memory" and facts["relatives"][0]["name"] == "Marie Ndi" and facts["topics"][0]["intent"] == "optical"
    assert "VIP" not in r["reply"] and "vip" not in (r["reply"] or "").lower()  # never mentioned to the patient
    assert client.delete(f"{API}/contacts/{cid}/memory", headers=admin).json()["facts"] == {}
    client.delete(f"{API}/contacts/{cid}/vip", headers=admin)
    assert client.get(f"{API}/contacts/{cid}/memory", headers=admin).status_code == 200


def test_calendar_seed_edit_and_campaign(client, admin):  # noqa: F811
    assert client.post(f"{API}/calendar/seed?year=2031", headers=admin).json()["added"] >= 20
    assert client.post(f"{API}/calendar/seed?year=2031", headers=admin).json()["added"] == 0  # safe to run again
    items = client.get(f"{API}/calendar?year=2031", headers=admin).json()["items"]
    xmas = next(i for i in items if i["title_en"] == "Christmas")
    assert xmas["date"] == "2031-12-25" and xmas["text_fr"]
    made = client.post(f"{API}/calendar/{xmas['id']}/campaign", headers=admin, json={"channel": "whatsapp"})
    assert made.status_code == 201
    camp = client.get(f"{API}/campaigns/{made.json()['campaign_id']}", headers=admin).json()
    assert camp["status"] == "draft"  # nothing is sent: it still needs submission and approval
    assert client.post(f"{API}/calendar/{xmas['id']}/campaign", headers=admin, json={}).status_code == 409


def test_feedback_reply_updates_feedback_module(client, admin, db_session=None):  # noqa: F811
    from app.db.session import SessionLocal
    first = _say(client, admin, "Hi", name="Fb Sim")
    cid = client.get(f"{API}/conversations/{first['conversation_id']}", headers=admin).json()["contact"]["id"]
    camp = client.post(f"{API}/feedback/campaigns", headers=admin, json={"name": "December visit feedback"}).json()["campaign_id"]
    with SessionLocal() as db:
        db.add(FeedbackRequest(campaign_id=camp, contact_id=cid))
        db.commit()
    before = client.get(f"{API}/feedback", headers=admin).json()["responses"]
    r = _say(client, admin, "4", name="Fb Sim")
    assert client.get(f"{API}/feedback", headers=admin).json()["responses"] == before + 1
    row = next(c for c in client.get(f"{API}/feedback/campaigns", headers=admin).json()["items"] if c["id"] == camp)
    assert row["asked"] == 1 and row["answered"] == 1 and row["average"] == 4.0
