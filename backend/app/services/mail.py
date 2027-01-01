"""Email: building, sending, receiving and threading. Provider-independent.

Outgoing uses SMTP, incoming uses a `source` that yields raw RFC 822 messages (IMAP is provided). Nothing leaves the
computer unless bulk/real delivery is switched on (see services/outbound.live_allowed) and the recipient is not
synthetic; otherwise the message is recorded as "simulated".
"""
from __future__ import annotations

import hashlib
import html
import imaplib
import os
import re
import smtplib
import ssl
import uuid
from datetime import timedelta
from email import message_from_bytes, policy
from email.message import EmailMessage as Mime
from email.utils import getaddresses, parseaddr
from pathlib import Path

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import utcnow
from app.db.models import Contact, EmailAttachment, EmailMessage, EmailThread, Mailbox
from app.services import outbound
from app.services.common import notify, staff_with

MAX_ATTEMPTS = 3
MAX_ATTACHMENT, MAX_ATTACHMENTS = 5 * 1024 * 1024, 5
# extension -> (content type, required first bytes)
ALLOWED = {".pdf": ("application/pdf", b"%PDF-"), ".png": ("image/png", b"\x89PNG"), ".jpg": ("image/jpeg", b"\xff\xd8\xff"),
           ".jpeg": ("image/jpeg", b"\xff\xd8\xff"), ".docx": ("application/vnd.openxmlformats-officedocument.wordprocessingml.document", b"PK"),
           ".txt": ("text/plain", b"")}
ADDRESS = re.compile(r"^[^@\s,;<>]+@[^@\s,;<>]+\.[^@\s,;<>]+$")


# ---------------------------------------------------------------- formatting
def render_html(text: str) -> str:
    """Plain text with light markup to safe HTML: **bold**, _italic_, "- " lists, web links. Everything is escaped
    first, so nothing the writer or a patient typed can become markup."""
    def inline(line: str) -> str:
        line = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", line)
        line = re.sub(r"(?<![\w/])_(.+?)_(?![\w/])", r"<i>\1</i>", line)
        return re.sub(r"(https?://[^\s<]+[^\s<.,;:)])", r'<a href="\1" rel="noopener noreferrer">\1</a>', line)

    out: list[str] = []
    for block in re.split(r"\n{2,}", html.escape(text.strip())):
        lines = block.split("\n")
        if all(x.startswith("- ") for x in lines):
            out.append("<ul>" + "".join(f"<li>{inline(x[2:])}</li>" for x in lines) + "</ul>")
        else:
            out.append("<p>" + "<br>".join(inline(x) for x in lines) + "</p>")
    return "".join(out)


# ---------------------------------------------------------------- attachments
def attachment_dir() -> Path:
    path = Path(get_settings().upload_dir) / "email"
    path.mkdir(parents=True, exist_ok=True)
    return path


def check_attachment(filename: str, data: bytes) -> tuple[str, str]:
    """(safe name, content type). Raises ValueError. The type is taken from the name AND the file's first bytes."""
    name = re.sub(r"[^\w .()\-]", "_", os.path.basename(filename.replace("\\", "/"))).strip(". ")[:160]
    ext = os.path.splitext(name)[1].lower()
    if ext not in ALLOWED:
        raise ValueError("Only PDF, PNG, JPG, DOCX and TXT files can be attached")
    content_type, start = ALLOWED[ext]
    if not data or len(data) > MAX_ATTACHMENT:
        raise ValueError("A file must be between 1 byte and 5 MB")
    if not data.startswith(start) or (ext == ".txt" and b"\x00" in data):
        raise ValueError("The file does not match its name")
    return name, content_type


def store_attachment(db: Session, message_id: str, filename: str, data: bytes) -> EmailAttachment:
    name, content_type = check_attachment(filename, data)
    row = EmailAttachment(id=uuid.uuid4().hex, message_id=message_id, filename=name, content_type=content_type, size=len(data))
    (attachment_dir() / row.id).write_bytes(data)
    db.add(row)
    return row


# ---------------------------------------------------------------- sending
def build_mime(db: Session, m: EmailMessage) -> Mime:
    s = get_settings()
    mime = Mime()
    mime["From"], mime["To"], mime["Subject"], mime["Message-ID"] = m.from_address or s.smtp_from, m.address, m.subject, m.message_id
    if m.cc:
        mime["Cc"] = ", ".join(m.cc)
    if m.in_reply_to:
        mime["In-Reply-To"] = mime["References"] = m.in_reply_to
    mime.set_content(m.body)
    mime.add_alternative(f"<!doctype html><html><body>{render_html(m.body)}</body></html>", subtype="html")
    for a in db.scalars(select(EmailAttachment).where(EmailAttachment.message_id == m.id)):
        main, _, sub = a.content_type.partition("/")
        mime.add_attachment((attachment_dir() / a.id).read_bytes(), maintype=main, subtype=sub, filename=a.filename)
    return mime


class ApiRefused(smtplib.SMTPException):
    """The web e-mail service said no, in words. Unlike a lost connection, this is a known outcome: nothing was sent."""


class ApiMailSession:
    """Sends through an e-mail company's web interface (HTTPS, port 443) instead of SMTP. Many hosts, Render's free plan included, block the
    SMTP ports, so this is the way mail leaves them. It offers the few calls the SMTP code uses, so everything else stays the same."""
    ENDPOINTS = {"brevo": ("https://api.brevo.com/v3/smtp/email", "https://api.brevo.com/v3/account"),
                 "resend": ("https://api.resend.com/emails", "https://api.resend.com/domains")}

    def __init__(self, provider: str, key: str, timeout: int):
        if provider not in self.ENDPOINTS or not key:
            raise smtplib.SMTPException("EMAIL_API_PROVIDER must be brevo or resend, and EMAIL_API_KEY must be set")
        self.provider, self.key, self.timeout = provider, key, timeout
        self.last_id = ""  # the service's own id for the last message, used to match its delivery reports

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def close(self):
        pass

    def login(self, *a):
        pass

    def _headers(self):
        return {"api-key": self.key} if self.provider == "brevo" else {"Authorization": f"Bearer {self.key}"}

    def ehlo(self):
        """Checks the key without sending anything."""
        import httpx
        r = httpx.get(self.ENDPOINTS[self.provider][1], headers=self._headers(), timeout=self.timeout)
        if r.status_code == 401 and self.provider == "resend" and "restricted" in r.text.lower():
            return 250, b"sending-only key"  # a key that can only send cannot list domains; that is fine
        if r.status_code in (401, 403):
            raise smtplib.SMTPAuthenticationError(r.status_code, (f"The {self.provider.title()} service did not accept the key (answer {r.status_code}: {r.text[:140].strip()}). "
                                                                  "Use an API key, not an SMTP password. In Brevo the key starts with xkeysib-. "
                                                                  "Brevo can also block unknown server addresses: turn off Authorised IPs in its security settings").encode())
        r.raise_for_status()
        return 250, b"ok"

    def send_message(self, msg, from_addr=None, to_addrs=None, **kw):
        import base64
        from email.utils import getaddresses, parseaddr

        import httpx
        name, sender = parseaddr(str(msg["From"] or ""))
        to = [a for _, a in getaddresses([str(msg["To"] or "")]) if a]
        cc = [a for _, a in getaddresses([str(msg["Cc"] or "")]) if a]
        bcc = [a for a in (to_addrs or []) if a not in to and a not in cc]
        text_part, html_part = msg.get_body(("plain",)), msg.get_body(("html",))
        text, html = (text_part.get_content() if text_part else ""), (html_part.get_content() if html_part else "")
        files = [(p.get_filename() or "attachment", base64.b64encode(p.get_payload(decode=True) or b"").decode()) for p in msg.iter_attachments()]
        if self.provider == "brevo":
            body = {"sender": {"email": sender, **({"name": name} if name else {})}, "to": [{"email": a} for a in to or bcc[:1]], "subject": str(msg["Subject"] or ""),
                    **({"htmlContent": html} if html else {"textContent": text or " "})}
            if cc:
                body["cc"] = [{"email": a} for a in cc]
            if bcc and to:
                body["bcc"] = [{"email": a} for a in bcc]
            if files:
                body["attachment"] = [{"name": n, "content": c} for n, c in files]
        else:
            body = {"from": f"{name} <{sender}>" if name else sender, "to": to or bcc[:1], "subject": str(msg["Subject"] or ""), "text": text or " "}
            if html:
                body["html"] = html
            if cc:
                body["cc"] = cc
            if bcc and to:
                body["bcc"] = bcc
            if files:
                body["attachments"] = [{"filename": n, "content": c} for n, c in files]
        r = httpx.post(self.ENDPOINTS[self.provider][0], json=body, headers=self._headers(), timeout=self.timeout)
        if r.status_code >= 300:
            raise ApiRefused(f"The e-mail service refused the message ({r.status_code}): {r.text[:200]}")
        try:
            got = r.json()
            self.last_id = str(got.get("messageId") or got.get("id") or "")[:200]
        except (ValueError, AttributeError):
            self.last_id = ""  # the message was accepted; only report matching is lost
        return {}


def open_smtp(s, timeout: int):
    """A connected, encrypted SMTP session. "none" is allowed only for a server on this machine, so a password never crosses a network in clear."""
    if str(s.smtp_host).startswith("api:"):
        return ApiMailSession(str(s.smtp_host)[4:], get_settings().email_api_key, timeout)
    mode = (s.smtp_security or "starttls").lower()
    if mode == "ssl":
        return smtplib.SMTP_SSL(s.smtp_host, s.smtp_port, timeout=timeout, context=ssl.create_default_context())
    smtp = smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=timeout)
    if mode == "none":
        if s.smtp_host not in ("localhost", "127.0.0.1", "::1"):
            smtp.close()
            raise smtplib.SMTPException("SMTP_SECURITY=none is only allowed for a mail server on this machine")
    else:
        smtp.starttls(context=ssl.create_default_context())
    return smtp


def smtp_send(mime: Mime, recipients: list[str]) -> dict:
    s = get_settings()
    if not (s.smtp_host and s.smtp_from):
        return {"status": "failed", "error": "The mail server is not set up"}
    from app.core import pilot
    if (stop := next((b for a in recipients if (b := pilot.blocked("email", a))), None)):  # pilot mode: every address, cc and bcc included
        return {"status": "failed", "error": stop["error"]}
    try:
        with open_smtp(s, 20) as smtp:
            if s.smtp_user:
                smtp.login(s.smtp_user, s.smtp_password)
            refused = smtp.send_message(mime, to_addrs=recipients)
        return {"status": "sent", "error": f"Refused: {', '.join(refused)}" if refused else "", "external_id": getattr(smtp, "last_id", "")}
    except ApiRefused as exc:
        return {"status": "failed", "error": str(exc)[:300]}
    except smtplib.SMTPAuthenticationError as exc:
        why = exc.smtp_error.decode(errors="replace") if isinstance(exc.smtp_error, bytes) else str(exc)
        return {"status": "failed", "error": why[:300]}
    except (smtplib.SMTPException, OSError):
        return {"status": "unknown", "error": "SMTP outcome unknown"}


def deliver(db: Session, m: EmailMessage) -> None:
    """Send one message that has been claimed (status "sending"), then record what happened."""
    contact = db.get(Contact, m.contact_id) if m.contact_id else None
    m.attempts += 1
    if contact is not None and contact.email_consent == "opted_out":
        result = {"status": "failed", "error": "This patient refused email"}
        m.attempts = MAX_ATTEMPTS
    elif not outbound.live_allowed() or (contact is not None and contact.is_synthetic):
        result = {"status": "simulated"}
    else:
        try:
            result = smtp_send(build_mime(db, m), [m.address, *m.cc, *m.bcc])
        except Exception as exc:  # noqa: BLE001 - recorded on the message
            result = {"status": "unknown", "error": type(exc).__name__}
    if "timeout" in str(result.get("error", "")).lower():
        result["status"] = "unknown"
    m.status, m.error = result["status"], (result.get("error") or "")[:300]
    if result.get("external_id"):  # sent through a web service: this is the Message-ID the recipient sees and reports refer to
        m.message_id = result["external_id"]
    if m.status in ("sent", "simulated"):
        m.sent_at = utcnow()
    elif result.get("safe_to_retry") is True and m.attempts < MAX_ATTEMPTS:  # confirmed non-delivery only
        m.status, m.schedule_at = "scheduled", utcnow() + timedelta(minutes=5 * 2 ** (m.attempts - 1))


def claim(db: Session, m: EmailMessage, from_status: tuple[str, ...]) -> bool:
    """Only one worker or request may move a message to "sending"."""
    changed = db.execute(update(EmailMessage).where(EmailMessage.id == m.id, EmailMessage.status.in_(from_status))
                         .values(status="sending")).rowcount
    db.commit()
    db.refresh(m)
    return bool(changed)


def run_scheduled(db: Session) -> dict:
    done = 0
    for m in db.scalars(select(EmailMessage).where(EmailMessage.status == "scheduled", EmailMessage.schedule_at <= utcnow()).limit(100)).all():
        if claim(db, m, ("scheduled",)):
            deliver(db, m)
            db.commit()
            done += 1
    return {"emails": done}


# ---------------------------------------------------------------- receiving
def _plain(msg: Mime) -> str:
    part = msg.get_body(preferencelist=("plain", "html"))
    if part is None:
        return ""
    try:
        text = part.get_content()
    except (LookupError, ValueError):
        return ""
    if part.get_content_type() == "text/html":  # incoming HTML is never shown as HTML
        text = html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"(?is)<(script|style).*?</\1>|<br\s*/?>|</p>", "\n", text)))
    return text.strip()[:50_000]


def _subject_key(subject: str) -> str:
    return re.sub(r"^\s*((re|fw|fwd|tr)\s*:\s*)+", "", subject, flags=re.I).strip().lower()


def _bounced_recipients(msg: Mime) -> list[str]:
    """Addresses a permanent-failure report (status 5.x.x) names as undeliverable."""
    if msg.get_content_type() != "multipart/report" or msg.get_param("report-type") != "delivery-status":
        return []
    text = msg.as_string()
    out = []
    for block in re.split(r"\n\s*\n", text):
        if re.search(r"(?im)^action:\s*failed", block) and re.search(r"(?im)^status:\s*5\.", block):
            out += [m.lower() for m in re.findall(r"(?im)^final-recipient:\s*rfc822;\s*([^\s;]+)", block)]
    return out


def _bounced_ids(msg: Mime) -> list[str]:
    if msg.get_content_type() != "multipart/report" or msg.get_param("report-type") != "delivery-status":
        return []
    text = msg.as_string()
    if not re.search(r"(?im)^action:\s*failed", text):
        return []
    return re.findall(r"(?im)^message-id:\s*(<[^>\s]+>)", text)


def receive(db: Session, mailbox: Mailbox, raw: bytes) -> str:
    """File one incoming message. Returns received | duplicate | bounce | ignored. The caller commits."""
    msg = message_from_bytes(raw, policy=policy.default)
    for address in _bounced_recipients(msg):  # a permanent failure to a patient's address: stop sending newsletters there
        from app.services.suppression import suppress
        suppress(db, address, "bounced", "returned message")
    for original in _bounced_ids(msg):
        sent = db.scalar(select(EmailMessage).where(EmailMessage.message_id == original, EmailMessage.direction == "out"))
        if sent:
            sent.status, sent.error = "bounced", "The receiving server returned this message"
            thread = db.get(EmailThread, sent.thread_id)
            thread.unread, thread.status, thread.last_at = True, "open", utcnow()
            return "bounce"
    sender = parseaddr(str(msg.get("From", "")))[1].lower()
    if not ADDRESS.match(sender) or len(sender) > 200 or sender == mailbox.address.lower() or str(msg.get("Auto-Submitted", "no")).lower() != "no":
        return "ignored"  # our own copies and automatic replies must not start loops
    message_id = str(msg.get("Message-ID", "")).strip()[:300]
    key = "in:" + hashlib.sha256((mailbox.id + (message_id or raw.decode("latin-1"))).encode()).hexdigest()[:60]
    if db.scalar(select(EmailMessage.id).where(EmailMessage.idempotency_key == key)):
        return "duplicate"
    subject = str(msg.get("Subject", "")).strip().replace("\r", " ").replace("\n", " ")[:200] or "(no subject)"
    contact = db.scalar(select(Contact).where(Contact.email == sender))
    references = re.findall(r"<[^>\s]+>", f"{msg.get('In-Reply-To', '')} {msg.get('References', '')}")
    thread = None
    if references:
        found = db.scalar(select(EmailMessage).join(EmailThread, EmailThread.id == EmailMessage.thread_id).where(
            EmailMessage.message_id.in_(references), EmailThread.mailbox_id == mailbox.id))
        # A reference alone is not proof: only someone already in the conversation may add to it.
        if found and sender in {found.address.lower(), found.from_address.lower(), *(a.lower() for a in found.cc)}:
            thread = db.get(EmailThread, found.thread_id)
    if thread is None:
        for t in db.scalars(select(EmailThread).where(EmailThread.mailbox_id == mailbox.id, EmailThread.status == "open",
                                                      EmailThread.contact_id == (contact.id if contact else None))):
            first = db.scalar(select(EmailMessage).where(EmailMessage.thread_id == t.id).order_by(EmailMessage.created_at))
            if first and sender in (first.address.lower(), first.from_address.lower()) and _subject_key(t.subject) == _subject_key(subject):
                thread = t
                break
    if thread is None:
        thread = EmailThread(mailbox_id=mailbox.id, contact_id=contact.id if contact else None, subject=subject)
        db.add(thread)
        db.flush()
    thread.unread, thread.status, thread.last_at = True, "open", utcnow()
    cc = [a.lower() for _, a in getaddresses([str(msg.get("Cc", ""))]) if ADDRESS.match(a) and len(a) <= 200][:20]
    m = EmailMessage(thread_id=thread.id, direction="in", contact_id=thread.contact_id, from_address=sender, address=mailbox.address,
                     cc=cc, subject=subject, body=_plain(msg) or "(no text)", status="received", message_id=message_id,
                     in_reply_to=references[0][:300] if references else "", idempotency_key=key)
    db.add(m)
    db.flush()
    kept = skipped = 0
    for part in msg.iter_attachments():
        try:
            if kept >= MAX_ATTACHMENTS:
                raise ValueError
            store_attachment(db, m.id, part.get_filename() or "file", part.get_payload(decode=True) or b"")
            kept += 1
        except ValueError:
            skipped += 1
    if skipped:
        m.error = f"{skipped} attachment(s) were not kept (type, size or number)"
    owners = [thread.assigned_user_id] if thread.assigned_user_id else staff_with(db, "conversations.reply", mailbox.department_id)
    for uid in owners:
        notify(db, uid, "email", "New email", f"{mailbox.name}: {subject}"[:200], link=f"/email?thread={thread.id}",
               entity_type="email_thread", entity_id=thread.id)
    return "received"


class ImapSource:
    """Unseen messages from one IMAP inbox over TLS. A message is marked seen only after it has been filed."""

    def __init__(self, host: str, port: int, user: str, password: str, factory=imaplib.IMAP4_SSL):
        secure = {"ssl_context": ssl.create_default_context()} if factory is imaplib.IMAP4_SSL else {}
        self.conn = factory(host, port, **secure)
        self.conn.login(user, password)
        self.conn.select("INBOX")

    def fetch(self, limit: int = 50):
        _, found = self.conn.search(None, "UNSEEN")
        for number in (found[0] or b"").split()[:limit]:
            _, data = self.conn.fetch(number, "(BODY.PEEK[])")
            yield number, data[0][1]

    def done(self, number) -> None:
        self.conn.store(number, "+FLAGS", "\\Seen")

    def close(self) -> None:
        self.conn.logout()


def poll(db: Session, mailbox: Mailbox, source) -> dict:
    counts: dict[str, int] = {}
    for number, raw in source.fetch():
        try:
            outcome = receive(db, mailbox, raw)
            db.commit()
        except Exception:  # noqa: BLE001 - leave it unseen and carry on with the next
            db.rollback()
            outcome = "failed"
        else:
            source.done(number)
        counts[outcome] = counts.get(outcome, 0) + 1
    return counts


def run_incoming(db: Session) -> dict:
    """Read the configured IMAP inbox, if there is one. Never in demo mode."""
    s = get_settings()
    if s.app_mode == "demo" or not (s.imap_host and s.imap_user):
        return {"received": 0}
    mailbox = db.scalar(select(Mailbox).where(Mailbox.address == s.imap_address.lower(), Mailbox.is_active.is_(True)))
    if mailbox is None:
        return {"received": 0}
    source = ImapSource(s.imap_host, s.imap_port, s.imap_user, s.imap_password)
    try:
        return {"received": poll(db, mailbox, source).get("received", 0)}
    finally:
        source.close()
