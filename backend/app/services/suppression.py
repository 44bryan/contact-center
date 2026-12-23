"""The list of addresses that must not receive bulk email."""
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import EmailSuppression

ADDRESS = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def suppress(db: Session, email: str, reason: str, source: str = "", user_id: str | None = None) -> EmailSuppression | None:
    """Add an address once. A bounce or complaint is never downgraded to a plain unsubscribe. The caller commits."""
    email = (email or "").strip().lower()
    if not ADDRESS.match(email) or len(email) > 200:
        return None
    row = db.scalar(select(EmailSuppression).where(EmailSuppression.email == email))
    if row is None:
        row = EmailSuppression(email=email, reason=reason, source=source[:120], created_by=user_id)
        db.add(row)
    elif reason in ("bounced", "complaint") and row.reason in ("unsubscribed", "manual"):
        row.reason, row.source = reason, source[:120]
    return row
