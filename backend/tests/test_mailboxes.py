"""Shared mailboxes: receiving, threading, drafts, attachments, scheduling, bounces and the IMAP adapter."""
from datetime import timedelta
from email.message import EmailMessage as Mime

from tests.test_api import API, admin, client, make_user  # noqa: F401  (also sets the test environment)


def incoming(sender, subject, text, **headers) -> bytes:
    m = Mime()
    m["From"], m["Subject"] = sender, subject
    for key, value in headers.items():
        m[key.replace("_", "-")] = value
    m.set_content(text)
    return m.as_bytes()


def test_shared_mailbox_thread_reply_attachments_schedule_and_bounce(client, admin):  # noqa: F811
    from app.core.security import utcnow
    from app.db.models import Contact, EmailMessage, Mailbox
    from app.db.session import SessionLocal
    from app.services import mail

    one = make_user(client, admin, "Contact Centre Agent", "box1@mail.test")
    two = make_user(client, admin, "Contact Centre Agent", "box2@mail.test")
    with SessionLocal() as db:
        db.add(Contact(phone="+237633000010", display_name="Box Patient", email="box.patient@mail.test"))
        db.commit()
    made = client.post(f"{API}/email/mailboxes", headers=admin, json={"name": "Reception", "address": "Reception@Hospital.test"})
    assert made.status_code == 201, made.text
    box = made.json()["id"]
    assert client.post(f"{API}/email/mailboxes", headers=one, json={"name": "Mine", "address": "a@b.cd"}).status_code == 403

    r = client.post(f"{API}/email/simulate-incoming", headers=admin, json={
        "mailbox_id": box, "sender": "box.patient@mail.test", "subject": "Question",
        "body": "<script>alert(1)</script> When do you open?"})
    assert r.json() == {"outcome": "received"}, r.text
    found = client.get(f"{API}/email/threads", headers=one, params={"q": "do you open"}).json()["items"]
    assert len(found) == 1 and found[0]["unread"] and found[0]["contact_name"] == "Box Patient"
    tid = found[0]["id"]
    assert "<script>" not in client.get(f"{API}/email/threads/{tid}", headers=one).json()["messages"][0]["html"]

    me = client.get(f"{API}/auth/me", headers=one).json()["id"]
    r = client.patch(f"{API}/email/threads/{tid}", headers=one, json={"assigned_user_id": me, "tags": ["hours", "hours"]})
    assert r.json()["tags"] == ["hours"]
    assert client.patch(f"{API}/email/threads/{tid}", headers=two, json={"assigned_user_id": None}).status_code == 409

    draft = client.post(f"{API}/email/drafts", headers=one,
                        json={"thread_id": tid, "subject": "Re: Question", "body": "We open at **7:30**."}).json()
    assert draft["address"] == "box.patient@mail.test" and draft["from_address"] == "reception@hospital.test"
    assert len(client.get(f"{API}/email/threads/{tid}", headers=two).json()["messages"]) == 1  # a draft is private
    files = f"{API}/email/drafts/{draft['id']}/attachments"
    assert client.post(files, headers=one, files={"file": ("run.exe", b"MZ", "application/pdf")}).status_code == 422
    assert client.post(files, headers=one, files={"file": ("fake.pdf", b"MZ", "application/pdf")}).status_code == 422
    attachment = client.post(files, headers=one, files={"file": ("../../map.pdf", b"%PDF-1.4 x", "x/y")}).json()["attachments"][0]
    assert attachment["filename"] == "map.pdf"
    bad = {"thread_id": tid, "cc": ["not an address"], "subject": "x", "body": "y"}  # copies may go to any valid address, but not to junk
    assert client.put(f"{API}/email/drafts/{draft['id']}", headers=one, json=bad).status_code == 422

    later = (utcnow() + timedelta(hours=2)).isoformat() + "Z"
    queued = client.post(f"{API}/email/drafts/{draft['id']}/send", headers=one, json={"schedule_at": later}).json()
    assert queued["status"] == "scheduled", queued
    with SessionLocal() as db:
        db.get(EmailMessage, draft["id"]).schedule_at = utcnow() - timedelta(minutes=1)
        db.commit()
        assert mail.run_scheduled(db)["emails"] == 1 and mail.run_scheduled(db)["emails"] == 0
        sent = db.get(EmailMessage, draft["id"])
        assert sent.status == "simulated"
        mime = mail.build_mime(db, sent)
        assert mime["In-Reply-To"] and any(p.get_filename() == "map.pdf" for p in mime.iter_attachments())
        sent_id, mailbox = sent.message_id, db.get(Mailbox, box)

        reply = incoming("box.patient@mail.test", "Re: Question", "Thank you", Message_ID="<p1@x>", In_Reply_To=sent_id)
        assert mail.receive(db, mailbox, reply) == "received"
        db.commit()
        assert mail.receive(db, mailbox, reply) == "duplicate"
        assert mail.receive(db, mailbox, incoming("x@y.zz", "Away", "Out", Auto_Submitted="auto-replied")) == "ignored"
        # Quoting a message ID is not enough to join someone else's conversation.
        assert mail.receive(db, mailbox, incoming("other@else.test", "Re: Question", "Let me in", In_Reply_To=sent_id)) == "received"
        db.commit()
        bounce = (b"From: mailer-daemon@x.test\r\nContent-Type: multipart/report; report-type=delivery-status; boundary=b\r\n\r\n"
                  b"--b\r\nContent-Type: message/delivery-status\r\n\r\nAction: failed\r\n\r\n--b\r\n"
                  b"Content-Type: message/rfc822\r\n\r\nMessage-ID: " + sent_id.encode() + b"\r\n\r\n--b--\r\n")
        assert mail.receive(db, mailbox, bounce) == "bounce"
        db.commit()

    assert len(client.get(f"{API}/email/threads/{tid}", headers=one).json()["messages"]) == 3
    problems = client.get(f"{API}/email/threads", headers=one, params={"folder": "problems"}).json()["items"]
    assert [t["id"] for t in problems] == [tid]
    got = client.get(f"{API}/email/attachments/{attachment['id']}", headers=two)
    assert got.content == b"%PDF-1.4 x" and got.headers["content-disposition"].startswith("attachment")
    numbers = client.get(f"{API}/email/analytics", headers=admin).json()
    assert numbers["received"] >= 2 and numbers["median_reply_minutes"] is not None
    assert client.get(f"{API}/email/analytics", headers=one).status_code == 403


def test_imap_adapter_marks_a_message_seen_only_after_filing_it(client, admin):  # noqa: F811
    from app.db.models import Mailbox
    from app.db.session import SessionLocal
    from app.services import mail

    class FakeImap:
        seen: list = []

        def __init__(self, host, port):
            pass

        def login(self, *args):
            pass

        def select(self, *args):
            pass

        def logout(self):
            pass

        def search(self, *args):
            return "OK", [b"1 2"]

        def fetch(self, number, what):
            assert "PEEK" in what
            return "OK", [(b"", b"From: imap@mail.test\r\nSubject: Hi\r\nMessage-ID: <imap-" + number + b"@x>\r\n\r\nHello")]

        def store(self, number, *args):
            self.seen.append(number)

    with SessionLocal() as db:
        box = Mailbox(name="IMAP test", address="imap-box@hospital.test")
        db.add(box)
        db.commit()
        source = mail.ImapSource("host", 993, "user", "password", factory=FakeImap)
        assert mail.poll(db, box, source) == {"received": 2} and FakeImap.seen == [b"1", b"2"]


def test_uncertain_smtp_result_is_not_rescheduled(monkeypatch):
    from types import SimpleNamespace
    from app.services import mail
    monkeypatch.setattr(mail.outbound, "live_allowed", lambda: True)
    monkeypatch.setattr(mail, "build_mime", lambda *args: None)
    monkeypatch.setattr(mail, "smtp_send", lambda *args: {"status": "failed", "error": "timeout"})
    m = SimpleNamespace(contact_id=None, attempts=0, address="demo@example.test", cc=[], bcc=[])
    mail.deliver(None, m)
    assert m.status == "unknown" and m.attempts == 1
