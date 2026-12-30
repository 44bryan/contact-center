"""Newsletter studio: blocks, safe rendering, test mailbox, suppression and honest reporting."""
from email import policy
from email.parser import BytesParser

import pytest
from sqlalchemy import select

from tests.test_api import API, admin, client, make_user  # noqa: F401  (also sets the test environment)

GOOD = [{"type": "header", "text": "News for {{first_name}}", "sub": "{{hospital}}"},
        {"type": "text", "text": "Hello {{first_name}},\n\nA **bold** point and a [link](https://example.org/x).\n\n- one\n- two"},
        {"type": "image", "url": "https://example.org/a.png", "alt": "A clinic waiting room"},
        {"type": "button", "label": "Book", "url": "https://example.org/book"},
        {"type": "columns", "columns": ["Left", "Right"]}, {"type": "divider"}, {"type": "footer", "text": ""}]


@pytest.fixture(scope="module")
def staff(client, admin):  # noqa: F811
    return make_user(client, admin, "IT Administrator", "it@studio.test"), make_user(client, admin, "Contact Centre Agent", "agent@studio.test")


def new_newsletter(client, admin, **kw):  # noqa: F811
    r = client.post(f"{API}/newsletters", headers=admin, json={"name": "Studio test", "subject": "Hello", **kw})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def test_rendering_escapes_everything_and_always_adds_unsubscribe():
    from app.services import newsletter_studio as s

    html, text = s.render([{"type": "text", "text": "<script>alert(1)</script> [x](javascript:alert(1)) [ok](https://a.example/p?x=1&y=2)"},
                           {"type": "button", "label": "<b>go</b>", "url": "javascript:alert(1)"},
                           {"type": "image", "url": "http://insecure.example/i.png", "alt": "x"}], {"brand": "red;background:url(x)", "font": "x}</style><script>"}, {"first_name": "<i>A</i>"},
                          unsubscribe_url="https://h.example/u?token=abc")
    assert "<script" not in html and "javascript:" not in html and "http://insecure" not in html and "<b>go" not in html
    assert "&lt;script&gt;" in html and 'href="https://a.example/p?x=1&amp;y=2"' in html
    assert "https://h.example/u?token=abc" in html and "Unsubscribe" in html and "https://h.example/u?token=abc" in text
    fr, _ = s.render(GOOD, None, {}, unsubscribe_url="https://h.example/u", french=True)
    assert "Se désabonner" in fr and 'lang="fr"' in fr


def test_validation_names_each_problem_in_plain_words():
    from app.services import newsletter_studio as s

    r = s.validate([{"type": "image", "url": "http://x", "alt": ""}, {"type": "button", "label": "", "url": "javascript:x"}, {"type": "text", "text": "{{secret}}"}], None, "")
    msgs = " ".join(r["errors"])
    assert "subject" in msgs and "https://" in msgs and "describe the picture" in msgs and "button text" in msgs and "{{secret}}" in msgs
    assert s.validate(GOOD, None, "Subject") == {"errors": [], "warnings": []}
    assert s.validate([{"type": "text", "text": "x"}], {"brand": "#BBBBBB"}, "S")["warnings"]  # low contrast and no footer


def test_designing_a_draft_and_previewing(client, admin, staff):  # noqa: F811
    nid = new_newsletter(client, admin)
    r = client.put(f"{API}/newsletters/{nid}/design", headers=admin, json={"blocks": GOOD, "design": {"brand": "#0F766E"}, "preheader": "Pre"})
    assert r.status_code == 200 and r.json()["check"]["errors"] == [] and "Sample" in r.json()["html_content"]
    assert client.put(f"{API}/newsletters/{nid}/design", headers=admin, json={"blocks": [{"type": "evil"}]}).status_code == 422
    assert client.put(f"{API}/newsletters/{nid}/design", headers=staff[1], json={"blocks": GOOD}).status_code == 403
    p = client.post(f"{API}/newsletter-studio/preview", headers=admin, json={"blocks": GOOD, "subject": "S", "language": "fr"}).json()
    assert "Amina" in p["html"] and "Se désabonner" in p["html"] and p["check"]["errors"] == []
    client.post(f"{API}/newsletters/{nid}/submit", headers=admin)
    same = client.put(f"{API}/newsletters/{nid}/design", headers=admin, json={"blocks": GOOD})
    assert same.status_code == 200 and same.json()["status"] == "pending_approval"  # saving the same design again changes nothing, so the submission stands


def test_a_test_email_without_a_provider_is_kept_not_delivered(client, admin, staff):  # noqa: F811
    nid = new_newsletter(client, admin)
    client.put(f"{API}/newsletters/{nid}/design", headers=admin, json={"blocks": GOOD})
    r = client.post(f"{API}/newsletters/{nid}/test-send", headers=admin, json={"to": "it@studio.test"})
    assert r.status_code == 200 and r.json()["delivered"] is False and r.json()["captured"] is True and "nothing was delivered" in r.json()["message"]
    outside = client.post(f"{API}/newsletters/{nid}/test-send", headers=admin, json={"to": "stranger@outside.test"})  # anyone, not only staff or contacts
    assert outside.status_code == 200 and outside.json()["captured"] is True
    assert client.post(f"{API}/newsletters/{nid}/test-send", headers=admin, json={"to": "not-an-address"}).status_code == 422
    box = client.get(f"{API}/newsletter-studio/test-mailbox", params={"newsletter_id": nid}, headers=admin).json()["items"]
    assert len(box) == 2 and box[0]["subject"].startswith("[TEST]") and "Test" in box[0]["html"]
    empty = new_newsletter(client, admin)
    assert client.post(f"{API}/newsletters/{empty}/test-send", headers=admin, json={"to": "it@studio.test"}).status_code == 422  # nothing designed yet


def test_templates_builtin_and_saved(client, admin, staff):  # noqa: F811
    t = client.get(f"{API}/newsletter-studio/templates", headers=admin).json()
    keys = {x["key"] for x in t["items"]}
    assert {"health-update", "eye-health-tips", "blank"} <= keys and "first_name" in t["placeholders"]
    from app.services import newsletter_studio as s
    for tpl in t["items"]:
        assert s.validate(tpl["blocks"], None, "S")["errors"] == [], tpl["key"]  # every built-in template is valid
    ok = client.post(f"{API}/newsletter-studio/templates", headers=admin, json={"name": "Mine", "blocks": GOOD})
    assert ok.status_code == 201
    assert client.post(f"{API}/newsletter-studio/templates", headers=admin, json={"name": "Mine", "blocks": GOOD}).status_code == 409
    assert client.post(f"{API}/newsletter-studio/templates", headers=admin, json={"name": "Blank", "blocks": GOOD}).status_code == 409
    assert client.delete(f"{API}/newsletter-studio/templates/{ok.json()['id']}", headers=admin).status_code == 204


def contact_with_email(client, admin, name, email, phone):  # noqa: F811
    c = client.post(f"{API}/contacts", headers=admin, json={"display_name": name, "email": email, "phone": phone}).json()
    client.patch(f"{API}/contacts/{c['id']}", headers=admin, json={"email_consent": "opted_in", "consent_note": "test"})
    return c


def test_suppression_keeps_people_out_of_the_audience(client, admin, staff):  # noqa: F811
    keep = contact_with_email(client, admin, "Keep Receiving", "keep@patients.test", "+237677300001")
    out = contact_with_email(client, admin, "Stop Receiving", "stop@patients.test", "+237677300002")
    nid = new_newsletter(client, admin)
    before = client.get(f"{API}/newsletters/{nid}/audience", headers=admin).json()
    r = client.post(f"{API}/email-suppressions", headers=admin, json={"email": "STOP@patients.test", "note": "asked by phone"})
    assert r.status_code == 201 and r.json()["reason"] == "manual"
    after = client.get(f"{API}/newsletters/{nid}/audience", headers=admin).json()
    assert after["eligible"] == before["eligible"] - 1 and after["excluded"]["suppressed"] == before["excluded"].get("suppressed", 0) + 1
    assert client.post(f"{API}/email-suppressions", headers=admin, json={"email": "not an address"}).status_code == 422
    listed = client.get(f"{API}/email-suppressions", params={"q": "stop@"}, headers=admin).json()
    assert listed["total"] == 1 and listed["items"][0]["source"] == "asked by phone"
    assert client.post(f"{API}/email-suppressions/{r.json()['id']}/remove", headers=admin, json={"why": "x"}).status_code == 422  # a reason is needed
    assert client.post(f"{API}/email-suppressions/{r.json()['id']}/remove", headers=admin, json={"why": "Added by mistake"}).status_code == 200
    assert client.get(f"{API}/newsletters/{nid}/audience", headers=admin).json()["eligible"] == before["eligible"]
    assert keep["id"] != out["id"]


def test_unsubscribing_and_bounces_add_to_the_list_and_cannot_be_undone_by_staff(client, admin, staff):  # noqa: F811
    from app.db.session import SessionLocal
    from app.services.outbound import unsubscribe_token

    c = contact_with_email(client, admin, "Leaver", "leaver@patients.test", "+237677300003")
    assert client.post(f"{API}/public/unsubscribe", params={"token": unsubscribe_token(c["id"])}).status_code == 200
    row = client.get(f"{API}/email-suppressions", params={"q": "leaver@"}, headers=admin).json()["items"][0]
    assert row["reason"] == "unsubscribed"
    assert client.post(f"{API}/email-suppressions/{row['id']}/remove", headers=admin, json={"why": "They asked again"}).status_code == 409
    assert client.get(f"{API}/contacts/{c['id']}/profile", headers=admin).json()["email_consent"] == "opted_out"

    from app.services import mail
    raw = ("From: mailer-daemon@x.test\r\nTo: me@x.test\r\nSubject: Undelivered\r\nContent-Type: multipart/report; report-type=delivery-status; boundary=B\r\n\r\n"
           "--B\r\nContent-Type: text/plain\r\n\r\nfailed\r\n--B\r\nContent-Type: message/delivery-status\r\n\r\n"
           "Reporting-MTA: dns; x.test\r\n\r\nFinal-Recipient: rfc822; gone@patients.test\r\nAction: failed\r\nStatus: 5.1.1\r\n\r\n"
           "Final-Recipient: rfc822; later@patients.test\r\nAction: failed\r\nStatus: 4.2.2\r\n\r\n--B--\r\n").encode()
    msg = BytesParser(policy=policy.default).parsebytes(raw)
    assert mail._bounced_recipients(msg) == ["gone@patients.test"]  # a permanent failure only; a full mailbox (4.x) is not a reason
    with SessionLocal() as db:
        from app.services.suppression import suppress
        suppress(db, "gone@patients.test", "bounced", "returned message")
        db.commit()
    assert client.get(f"{API}/email-suppressions", params={"reason": "bounced"}, headers=admin).json()["total"] >= 1


def test_the_report_never_invents_opens_and_says_what_was_simulated(client, admin, staff):  # noqa: F811
    nid = new_newsletter(client, admin)
    r = client.get(f"{API}/newsletters/{nid}/report", headers=admin).json()
    assert r["tracking"]["opens"] is None and r["tracking"]["clicks"] is None and "switched off" in r["tracking"]["note"]
    assert r["total"] == 0 and r["rates"]["failed"] is None and r["unsubscribed_since_send"] is None


def test_the_designed_email_is_what_the_sender_gets(client, admin, staff):  # noqa: F811
    from app.db.models import Contact, Newsletter
    from app.db.session import SessionLocal
    from app.services import outbound

    nid = new_newsletter(client, admin, subject_fr="Bonjour")
    client.put(f"{API}/newsletters/{nid}/design", headers=admin, json={"blocks": GOOD})
    with SessionLocal() as db:
        n = db.get(Newsletter, nid)
        c = Contact(display_name="Marie Claire", email="marie@patients.test", preferred_language="fr")
        html, subject, text = outbound.html_for("newsletter", n, c), *outbound.message_for("newsletter", n, c)
        assert "Marie" in html and "Se désabonner" in html and "<table" in html
        assert subject == "Bonjour" and "Marie" in text and "unsubscribe?token=" in text
        assert outbound.html_for("campaign", n, c) is None


def test_studio_actions_are_audited(client, admin, staff):  # noqa: F811
    from app.db.models import AuditLog
    from app.db.session import SessionLocal

    nid = new_newsletter(client, admin)
    client.put(f"{API}/newsletters/{nid}/design", headers=admin, json={"blocks": GOOD})
    with SessionLocal() as db:
        actions = {a.action for a in db.scalars(select(AuditLog))}
    assert {"newsletter.design", "email.suppress"} <= actions or "newsletter.design" in actions


# ---- AI drafts ----
GOOD_AI = ('Here you go: {"subject": "Eye health in March", "preheader": "Simple tips", "blocks": ['
           '{"type": "header", "text": "Look after your eyes", "sub": "{{hospital}}"},'
           '{"type": "text", "text": "Hello {{first_name}}, rest your eyes often."},'
           '{"type": "image", "url": "https://evil.example/x.png", "alt": "no"},'
           '{"type": "button", "label": "Book", "url": "https://made-up.example/book"}]}')


def test_ai_draft_parsing_keeps_only_known_blocks_and_drops_links():
    from app.services import newsletter_studio as s
    d = s.ai_parse(GOOD_AI)
    assert [b["type"] for b in d["blocks"]] == ["header", "text", "image", "button", "footer"]
    assert "url" not in [b for b in d["blocks"] if b["type"] == "image"][0]   # a picture address made up by the model is never kept
    assert [b for b in d["blocks"] if b["type"] == "button"][0]["url"] == ""
    with pytest.raises(ValueError):
        s.ai_parse("no json here")
    with pytest.raises(ValueError):
        s.ai_parse('{"blocks": [{"type": "text", "text": "x"}]}')


def test_ai_description_must_not_carry_personal_details():
    from app.services import newsletter_studio as s
    assert s.ai_check_description("A newsletter about summer eye care for everyone")==""
    assert s.ai_check_description("short")
    assert s.ai_check_description("Write to jean@example.com about glaucoma screening")
    assert s.ai_check_description("Call +237 600 000 018 about screening day")


def test_ai_draft_endpoint_refuses_without_a_real_provider_and_never_fakes(client, admin):  # noqa: F811
    r = client.post(f"{API}/newsletter-studio/ai-draft", headers=admin, json={"description": "A newsletter about summer eye protection", "language": "en"})
    assert r.status_code == 409 and "No AI provider" in r.json()["detail"]
    r = client.post(f"{API}/newsletter-studio/ai-draft", headers=admin, json={"description": "Mail jean@example.com about it", "language": "en"})
    assert r.status_code == 422


def test_ai_draft_endpoint_with_a_provider(client, admin, monkeypatch):  # noqa: F811
    from app.ai.providers.base import LLMResult
    from app.services import ai_tasks
    sent = {}

    class Fake:
        kind, capabilities, used = "openai_compatible", set(), None
        def __init__(self): self.rows = [object()]
        def chat(self, system, messages, **kw):
            sent["system"], sent["text"] = system, messages[0].content
            return LLMResult(text=GOOD_AI, input_tokens=1, output_tokens=1, model="m", provider="groq")
    monkeypatch.setattr(ai_tasks, "provider_for", lambda db, task, allow_external=False: Fake())
    monkeypatch.setattr(ai_tasks, "is_local", lambda row: False)
    r = client.post(f"{API}/newsletter-studio/ai-draft", headers=admin, json={"description": "A newsletter about summer eye protection", "language": "fr"})
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["subject"] == "Eye health in March" and j["external"] is True and j["blocks"][0]["type"] == "header"
    assert "French" in sent["system"] and sent["text"].startswith("A newsletter")


def test_pictures_upload_samples_and_templates(client, admin, monkeypatch):  # noqa: F811
    import io

    from PIL import Image

    from app.core.config import get_settings
    from app.services import newsletter_studio as studio

    monkeypatch.setattr(get_settings(), "public_base_url", "https://hospital.example")
    # a sample picture is served without login, from its fixed name; anything else is not
    r = client.get(f"{API}/public/newsletter-images/sample-eyecare.jpg")
    assert r.status_code == 200 and r.headers["content-type"] == "image/jpeg" and r.content[:2] == b"\xff\xd8"
    for bad in ("../secret.jpg", "sample-nope.jpg", "x.jpg", "0" * 32 + ".png", "0" * 32 + ".jpg"):
        assert client.get(f"{API}/public/newsletter-images/{bad}").status_code == 404, bad
    # upload: a PNG with a transparent corner becomes a plain JPEG; junk and the wrong type are refused; login is required
    buf = io.BytesIO()
    Image.new("RGBA", (2400, 800), (255, 0, 0, 0)).save(buf, "PNG")
    up = client.post(f"{API}/newsletter-studio/images", headers=admin, files={"file": ("p.png", buf.getvalue(), "image/png")})
    assert up.status_code == 201, up.text
    url = up.json()["url"]
    assert url.startswith("https://hospital.example/api/v1/public/newsletter-images/") and url.endswith(".jpg")
    got = client.get(f"{API}/public/newsletter-images/{url.rsplit('/', 1)[1]}")
    assert got.status_code == 200 and Image.open(io.BytesIO(got.content)).size == (1200, 400)
    assert client.post(f"{API}/newsletter-studio/images", headers=admin, files={"file": ("a.png", b"not a picture", "image/png")}).status_code == 422
    assert client.post(f"{API}/newsletter-studio/images", files={"file": ("p.png", buf.getvalue(), "image/png")}).status_code in (401, 403)
    # the picture address is allowed in a newsletter, and a sample name becomes a full address when the email is built
    blocks = [{"type": "header", "text": "Hi", "sub": ""}, {"type": "image", "url": url, "alt": "Our team"}, {"type": "image", "url": "sample:thanks", "alt": "A heart"}, {"type": "footer", "text": ""}]
    assert studio.validate(blocks, None, "Subject")["errors"] == []
    html = studio.render(blocks, None, {}, subject="S")[0]
    assert url in html and "https://hospital.example/api/v1/public/newsletter-images/sample-thanks.jpg" in html
    assert studio.validate([{"type": "image", "url": "http://x.example/a.jpg", "alt": "x"}], None, "S")["errors"]
    # every ready-made design except the blank one now has a picture
    assert all(any(b["type"] == "image" for b in t["blocks"]) for t in studio.SYSTEM_TEMPLATES if t["key"] != "blank")
