"""Usage limits, drafts for staff and ratings of AI replies."""
from tests.test_api import API, admin, client, make_user  # noqa: F401  (also sets the test environment)


def ask(client, admin, phone, text):  # noqa: F811
    r = client.post(f"{API}/simulator/inbound", headers=admin, json={"phone": phone, "text": text})
    assert r.status_code == 200, r.text
    return r.json()


def test_drafts_ratings_and_limits(client, admin):  # noqa: F811
    from app.db.session import SessionLocal
    from app.services import ai_control
    from app.services.common import set_setting

    agent = make_user(client, admin, "Contact Centre Agent", "ai1@ai.test")
    first = ask(client, admin, "+237633000030", "What are your opening hours?")
    conv = first["conversation_id"]

    summary = client.post(f"{API}/conversations/{conv}/assist/draft", headers=agent, json={"kind": "summary"}).json()
    assert summary["generated_by"] == "rules" and "opening hours" in summary["text"]  # no model is claimed

    thread = client.get(f"{API}/conversations/{conv}", headers=agent).json()
    said = next(m for m in thread["messages"] if m["sender_type"] == "ai")
    url = f"{API}/messages/{said['id']}/feedback"
    assert client.post(url, headers=agent, json={"verdict": "good"}).status_code == 200
    assert client.post(url, headers=agent, json={"verdict": "unsafe", "note": "old hours"}).status_code == 200
    report = client.get(f"{API}/ai/evaluation", headers=admin).json()
    assert report["rated"] == 1 and report["unsafe"] == 1 and report["flagged"][0]["note"] == "old hours"
    assert client.get(f"{API}/ai/evaluation", headers=agent).status_code == 403

    limits = {"daily_requests": 1, "daily_tokens": 0, "stop_at_budget": False, "max_replies_per_conversation": 1,
              "external_assist": False}
    assert client.put(f"{API}/settings/ai_limits", headers=admin, json={"value": {**limits, "daily_requests": -1}}).status_code == 422
    with SessionLocal() as db:
        set_setting(db, "ai_limits", limits)
        db.commit()
        try:
            assert ai_control.limit_reached(db) == "daily_requests"
            assert ai_control.run_limit_alert(db)["ai_limit_alerts"] >= 1 and ai_control.run_limit_alert(db)["ai_limit_alerts"] == 0
            again = ask(client, admin, "+237633000030", "Where is the hospital?")
            assert again["escalated"] and again["escalation_reason"] == "reply_limit"
        finally:
            set_setting(db, "ai_limits", {**limits, "daily_requests": 0, "max_replies_per_conversation": 0})
            db.commit()


def test_an_outside_model_needs_authorisation_and_its_reply_is_checked(client, admin):  # noqa: F811
    from app.ai.providers import LLMResult
    from app.db.models import Contact, Conversation, Message
    from app.db.session import SessionLocal
    from app.services import ai_control
    from app.services.common import set_setting

    class Outside:
        kind = "openai"
        seen = ""
        answer = "You have glaucoma and should take drops."

        def chat(self, system, messages, **kw):
            Outside.seen = messages[-1].content
            return LLMResult(text=self.answer, input_tokens=5, output_tokens=5, model="x", provider="outside", latency_ms=1)

    with SessionLocal() as db:
        contact = Contact(phone="+237633000031", display_name="Amina Testcase")
        db.add(contact)
        db.flush()
        conv = Conversation(contact_id=contact.id, channel="webchat", status="awaiting_human")
        db.add(conv)
        db.flush()
        db.add(Message(conversation_id=conv.id, direction="in", sender_type="contact",
                       body="I am Amina Testcase, call +237 699 11 22 33 or a.t@mail.test"))
        db.commit()
        try:
            ai_control.draft(db, conv, "summary", [], Outside(), True)
            raise AssertionError("should have refused")
        except ai_control.DraftRefused:
            assert Outside.seen == ""  # nothing left the server
        set_setting(db, "ai_limits", {"external_assist": True})
        try:
            ai_control.draft(db, conv, "summary", [], Outside(), True)
            assert "Amina" not in Outside.seen and "699" not in Outside.seen and "mail.test" not in Outside.seen
            try:
                ai_control.draft(db, conv, "reply", [], Outside(), True)
                raise AssertionError("clinical advice must be refused")
            except ai_control.DraftRefused as exc:
                assert "safety check" in str(exc)
        finally:
            set_setting(db, "ai_limits", {"daily_requests": 0, "daily_tokens": 0, "stop_at_budget": False,
                                          "max_replies_per_conversation": 0, "external_assist": False})
            conv.status = "resolved"
            db.commit()
