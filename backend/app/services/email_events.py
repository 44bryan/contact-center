"""What the e-mail company (Brevo) reports after it has accepted a message: delivered, bounced, marked as spam."""
from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Campaign, Delivery, EmailMessage, EmailThread, Newsletter
from app.services.suppression import suppress

BOUNCED = ("hard_bounce", "invalid_email")  # the address itself does not work
REFUSED = ("blocked", "error")              # this message was not delivered; the address may be fine
STOP = {"spam": "complaint", "unsubscribed": "unsubscribed"}


def apply_event(db: Session, event: str, email: str, message_id: str) -> None:
    """One report. Reports can repeat or arrive out of order. The caller commits."""
    if event in BOUNCED:
        suppress(db, email, "bounced", "mail service report")
    elif event in STOP:
        suppress(db, email, STOP[event], "mail service report")
    if not message_id or event not in ("delivered", *BOUNCED, *REFUSED):
        return
    _bulk(db, event, message_id)
    _staff_email(db, event, message_id)


def _bulk(db: Session, event: str, message_id: str) -> None:
    row = db.scalar(select(Delivery).where(Delivery.external_id == message_id, Delivery.channel == "email"))
    if row is None or row.receipt:  # unknown, or it already arrived
        return
    if event == "delivered":
        row.status, row.receipt, row.error = "sent", "delivered", ""
    else:
        row.status = "failed"
        row.error = "Bounced: the address does not accept mail" if event in BOUNCED else "The mail service could not deliver it"
    db.flush()
    item = db.get({"newsletter": Newsletter, "campaign": Campaign}.get(row.kind, Newsletter), row.target_id)
    if item is None:
        return
    mine = (Delivery.kind == row.kind, Delivery.target_id == row.target_id)
    count = lambda *where: db.scalar(select(func.count()).select_from(Delivery).where(*mine, *where)) or 0  # noqa: E731
    item.sent_count = count(Delivery.status == "sent")
    if row.kind == "campaign":
        item.failed_count = count(Delivery.status == "failed")
    else:
        item.bounced_count = count(Delivery.error.like("Bounced%"))


def _staff_email(db: Session, event: str, message_id: str) -> None:
    sent = db.scalar(select(EmailMessage).where(EmailMessage.message_id == message_id, EmailMessage.direction == "out"))
    if sent is None or event == "delivered" or sent.status == "bounced":
        return
    sent.status = "bounced" if event in BOUNCED else "failed"
    sent.error = "The mail service reports this message was not delivered"
    thread = db.get(EmailThread, sent.thread_id) if sent.thread_id else None
    if thread:
        thread.unread, thread.status = True, "open"
