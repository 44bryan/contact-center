"""Bulk sending for campaigns, newsletters and WhatsApp broadcasts.

Rules, in order:
- only people who opted in to that kind of channel are written to, checked again at the moment of sending;
- nothing leaves the computer unless OUTBOUND_BULK_ENABLED=true, the app is not in demo mode, the channel is
  configured and the contact is not synthetic. Otherwise the delivery is recorded as "simulated", never as "sent";
- one delivery per item and contact. A row is claimed before it is sent, so two workers cannot send it twice. A row
  left in "sending" after a crash is not retried automatically: it may have gone out.
"""
from __future__ import annotations

import re
from collections import Counter
from datetime import timedelta

import jwt
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.channels.voice import HttpSmsSender, SmtpEmailSender
from app.channels.whatsapp import WhatsAppCloudSender
from app.core.config import get_settings
from app.core.security import utcnow
from app.services import newsletter_studio as studio
from app.db.models import Campaign, Contact, Delivery, EmailSuppression, Newsletter, WhatsAppBroadcast

MODELS = {"campaign": Campaign, "newsletter": Newsletter, "broadcast": WhatsAppBroadcast}
RUNNING = {"campaign": "running", "newsletter": "sending", "broadcast": "sending"}
MAX_ATTEMPTS, BATCH = 3, 200
FILTERS = {"language", "tag"}


def channel_of(kind: str, item) -> str:
    return item.channel if kind == "campaign" else "email" if kind == "newsletter" else "whatsapp"


def filter_problem(audience: dict) -> str | None:
    """A misspelt filter must never widen the audience to everyone."""
    unknown = set(audience) - FILTERS
    if unknown:
        return f"Unknown audience filter: {', '.join(sorted(unknown))}"
    if audience.get("language") not in (None, "", "en", "fr"):
        return "Language must be en or fr"
    return None


def _refusal(contact: Contact, channel: str, suppressed: set | frozenset = frozenset()) -> str | None:
    """Why this person must not be written to, or None."""
    if channel == "email":
        address, consent = contact.email, contact.email_consent
        if address and address.lower() in suppressed:
            return "suppressed"
    else:
        address = contact.phone if contact.phone and not contact.phone.startswith(("web:", "pg:")) else None
        consent = contact.consent_status
    if not address:
        return "no_address"
    if consent == "opted_out":
        return "opted_out"
    return None if consent == "opted_in" else "no_consent"


def audience(db: Session, channel: str, filters: dict) -> tuple[list[Contact], Counter]:
    eligible, excluded = [], Counter()
    suppressed = frozenset(db.scalars(select(EmailSuppression.email))) if channel == "email" else frozenset()
    from app.db.models import ContactBlock
    blocked = frozenset(db.scalars(select(ContactBlock.contact_id)))
    for contact in db.scalars(select(Contact).where(Contact.merged_into_id.is_(None)).order_by(Contact.created_at, Contact.id)):
        if contact.id in blocked:
            excluded["blocked"] += 1
            continue
        if filters.get("language") and contact.preferred_language != filters["language"]:
            continue
        if filters.get("tag") and filters["tag"] not in (contact.tags or []):
            continue
        reason = _refusal(contact, channel, suppressed)
        if reason:
            excluded[reason] += 1
        else:
            eligible.append(contact)
    return eligible, excluded


def live_allowed() -> bool:
    s = get_settings()
    return s.outbound_bulk_enabled and s.app_mode != "demo"


def counts(db: Session, kind: str, item_id: str) -> dict[str, int]:
    return dict(db.execute(select(Delivery.status, func.count()).where(
        Delivery.kind == kind, Delivery.target_id == item_id).group_by(Delivery.status)).all())


def apply_receipt(db: Session, external_id: str, status: str) -> None:
    """A provider's later word on a bulk message. Receipts can repeat or arrive out of order."""
    row = db.scalar(select(Delivery).where(Delivery.external_id == external_id))
    if not row or status not in ("delivered", "read", "failed"):
        return
    if status == "failed":
        if row.receipt:  # it arrived; a late failure report does not undo that
            return
        row.status, row.error = "failed", "Reported as failed by the provider"
    elif row.receipt != "read":
        row.status, row.receipt, row.error = "sent", status, ""
    db.flush()
    item = db.get(WhatsAppBroadcast, row.target_id) if row.kind == "broadcast" else None
    if item:
        c = counts(db, row.kind, item.id)
        item.sent_count, item.failed_count = c.get("sent", 0), c.get("failed", 0)
        got = dict(db.execute(select(Delivery.receipt, func.count()).where(
            Delivery.kind == row.kind, Delivery.target_id == item.id).group_by(Delivery.receipt)).all())
        item.delivered_count, item.read_count = got.get("delivered", 0) + got.get("read", 0), got.get("read", 0)


def unsubscribe_token(contact_id: str) -> str:
    return jwt.encode({"cid": contact_id, "use": "unsubscribe"}, get_settings().jwt_secret, algorithm="HS256")


def unsubscribe_contact_id(token: str) -> str | None:
    try:
        claims = jwt.decode(token, get_settings().jwt_secret, algorithms=["HS256"])
    except jwt.PyJWTError:
        return None
    return claims.get("cid") if claims.get("use") == "unsubscribe" else None


def message_for(kind: str, item, contact: Contact) -> tuple[str, str]:
    """(subject, body) in the contact's language where one was written. An empty body means nothing to send."""
    french = contact.preferred_language == "fr"
    stop = "\n\nPour ne plus recevoir ces messages, répondez STOP." if french else "\n\nReply STOP to stop these messages."
    if kind == "newsletter":
        subject = studio.fill_subject((item.subject_fr if french else "") or item.subject, item.design, studio_ctx(contact))
        if not item.text_content.strip():
            return subject, ""
        link = f"{get_settings().public_base_url.rstrip('/')}/api/v1/public/unsubscribe?token={unsubscribe_token(contact.id)}"
        if item.blocks:  # designed in the studio: the plain-text part comes from the same blocks
            return subject, studio.render(item.blocks, item.design, studio_ctx(contact), subject=subject, preheader=item.preheader, unsubscribe_url=link, french=french)[1]
        return subject, f"{item.text_content}\n\n{'Se désabonner' if french else 'Unsubscribe'}: {link}"
    if kind == "broadcast":
        template = item.template
        if not template or template.status.upper() != "APPROVED":
            return "", ""
        return "", re.sub(r"\{\{(\w+)\}\}", lambda m: str(item.variables.get(m[1], m[0])), template.body_text)
    content = item.content or {}
    body = ((content.get("text_fr") if french else "") or content.get("text") or "").strip()
    if not body:
        return "", ""
    if item.channel == "email":
        link = f"{get_settings().public_base_url.rstrip('/')}/api/v1/public/unsubscribe?token={unsubscribe_token(contact.id)}"
        return item.name, f"{body}\n\n{'Se désabonner' if french else 'Unsubscribe'}: {link}"
    return "", body + stop


def studio_ctx(contact: Contact) -> dict:
    name = (contact.display_name or "").strip()
    return {"name": name, "first_name": name.split()[0] if name else ""}


def html_for(kind: str, item, contact: Contact) -> str | None:
    """The designed version of a newsletter for this person, or None for a plain message."""
    if kind != "newsletter" or not item.blocks:
        return None
    french = contact.preferred_language == "fr"
    subject = (item.subject_fr if french else "") or item.subject
    link = f"{get_settings().public_base_url.rstrip('/')}/api/v1/public/unsubscribe?token={unsubscribe_token(contact.id)}"
    return studio.render(item.blocks, item.design, studio_ctx(contact), subject=subject, preheader=item.preheader, unsubscribe_url=link, french=french)[0]


def transmit(channel: str, contact: Contact, subject: str, body: str, kind: str, item) -> dict:
    """The only place that can reach a real provider. Returns {status: simulated|sent|failed, external_id?, error?}."""
    if not live_allowed() or contact.is_synthetic:
        return {"status": "simulated"}
    from app.core import pilot
    if not pilot.recipient_ok(channel, contact):  # pilot mode: only the test list is ever written to
        return {"status": "simulated", "error": "pilot mode: not on the test list"}
    s = get_settings()
    try:
        if channel == "email":
            r = SmtpEmailSender(s.smtp_host, s.smtp_port, s.smtp_user, s.smtp_password, s.smtp_from).send(contact.email, subject, body, html=html_for(kind, item, contact))
        elif channel == "sms":
            r = HttpSmsSender(s.sms_api_url, s.sms_api_token).send_text(contact.phone, body)
        else:
            if not s.whatsapp_live_enabled:
                return {"status": "failed", "error": "WhatsApp is not connected"}
            if kind != "broadcast":  # proactive WhatsApp messages must use a template approved by Meta
                return {"status": "failed", "error": "Use a WhatsApp broadcast with an approved template"}
            if item.variables or "{{" in item.template.body_text:
                return {"status": "failed", "error": "Variable broadcasts disabled pending provider validation"}
            r = WhatsAppCloudSender(s.whatsapp_access_token, s.whatsapp_phone_number_id, s.whatsapp_graph_version).send_template(
                contact.phone, item.template.name, item.template.language)
    except ValueError as exc:  # the channel is not configured
        return {"status": "failed", "error": str(exc)[:300]}
    return {"status": "sent" if r.get("ok") else r.get("status", "unknown"), "external_id": r.get("external_id"), "error": r.get("error", "")}


def _start(db: Session, kind: str, item, now) -> None:
    from app.services import approvals
    item = approvals.locked(db, type(item), item.id)
    if item.status != "scheduled" or not item.schedule_at or item.schedule_at > now:
        db.rollback()
        return
    problem = approvals.send_problem(kind, item, db)  # the last check before anything is sent: valid approval, from someone else, for this exact content
    if problem:
        approvals.invalidate(db, kind, item, None, "Not started: " + problem)
        db.commit()
        return
    claimed = db.execute(update(type(item)).where(type(item).id == item.id, type(item).status == "scheduled")
                         .values(status=RUNNING[kind])).rowcount
    if not claimed:
        db.rollback()
        return
    eligible, _ = audience(db, channel_of(kind, item), item.audience_filter or {})
    for contact in eligible:
        db.add(Delivery(kind=kind, target_id=item.id, contact_id=contact.id, channel=channel_of(kind, item)))
    item.total_recipients = len(eligible)
    if kind == "campaign":
        item.started_at = now
    db.commit()


def _deliver(db: Session, kind: str, item, row: Delivery, now) -> None:
    claimed = db.execute(update(Delivery).where(Delivery.id == row.id, Delivery.status == "pending")
                         .values(status="sending", attempts=Delivery.attempts + 1)).rowcount
    db.commit()
    if not claimed:
        return
    db.refresh(row)
    contact = db.get(Contact, row.contact_id)
    suppressed = frozenset(db.scalars(select(EmailSuppression.email))) if row.channel == "email" else frozenset()
    refused = _refusal(contact, row.channel, suppressed) if contact else "no_address"
    subject, body = ("", "") if refused else message_for(kind, item, contact)
    if refused or not body:
        row.status, row.error = "skipped", refused or "no_content"
    else:
        try:
            result = transmit(row.channel, contact, subject, body, kind, item)
        except Exception as exc:  # noqa: BLE001 - one bad address must not stop the rest
            result = {"status": "unknown", "error": type(exc).__name__}
        if "timeout" in str(result.get("error", "")).lower():
            result["status"] = "unknown"
        row.error, row.external_id = (result.get("error") or "")[:300], result.get("external_id")
        if result["status"] == "failed" and result.get("safe_to_retry") is True and row.attempts < MAX_ATTEMPTS:
            row.status, row.next_attempt_at = "pending", now + timedelta(minutes=5 * 2 ** (row.attempts - 1))
        else:
            row.status = result["status"]
            row.sent_at = now if row.status == "sent" else None
            if row.status == "sent" and kind == "campaign" and (item.content or {}).get("kind") == "feedback":  # a reply of 1 to 5 now counts as feedback
                from app.db.models import FeedbackRequest
                db.add(FeedbackRequest(campaign_id=item.id, contact_id=contact.id))
    db.commit()


def _finish(db: Session, kind: str, item, now) -> None:
    c = counts(db, kind, item.id)
    item.sent_count, item.failed_count = c.get("sent", 0), c.get("failed", 0)
    if not c.get("pending") and not c.get("sending") and not c.get("unknown"):
        if not c.get("sent") and not c.get("simulated"):
            item.status = "failed"
        elif kind == "campaign":
            item.status = "completed"
        else:
            item.status = "sent" if c.get("sent") else "simulated"
        if kind == "campaign":
            item.completed_at = now
        else:
            item.sent_at = now
    db.commit()


def run_outbound(db: Session) -> dict:
    """Start what is due and work through pending deliveries. Safe to call as often as you like."""
    from app.services import approvals

    now, done = utcnow(), 0
    for kind, model in MODELS.items():
        for item in db.scalars(select(model).where(model.status == "scheduled", model.schedule_at <= now)).all():
            _start(db, kind, item, now)
        for item in db.scalars(select(model).where(model.status == RUNNING[kind])).all():
            rows = db.scalars(select(Delivery).where(
                Delivery.kind == kind, Delivery.target_id == item.id, Delivery.status == "pending",
                (Delivery.next_attempt_at.is_(None)) | (Delivery.next_attempt_at <= now)).limit(BATCH - done)).all() if done < BATCH else []
            for row in rows:
                db.refresh(item)
                if item.status != RUNNING[kind]:  # cancelled while sending
                    break
                if approvals.send_problem(kind, item, db):
                    break
                _deliver(db, kind, item, row, now)
                done += 1
            db.refresh(item)
            if item.status == RUNNING[kind]:
                _finish(db, kind, item, now)
    return {"deliveries": done}
