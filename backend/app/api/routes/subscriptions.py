"""What a patient has agreed to receive, and the public unsubscribe page linked from emails."""
from __future__ import annotations

import base64
import hmac
from html import escape

from fastapi import APIRouter, Depends, Header, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_or_404, require
from app.core.config import get_settings
from app.db.models import Contact, User
from app.db.session import get_db
from app.services.common import audit
from app.services.outbound import unsubscribe_contact_id

router = APIRouter(tags=["subscriptions"])
CONSENT = "^(unknown|opted_in|opted_out)$"


class SubscriptionIn(BaseModel):
    email: str | None = Field(default=None, max_length=200, pattern=r"^$|^[^@\s,;<>]+@[^@\s,;<>]+\.[^@\s,;<>]+$")
    email_consent: str | None = Field(default=None, pattern=CONSENT)
    consent_status: str | None = Field(default=None, pattern=CONSENT)  # WhatsApp and SMS


def _out(c: Contact) -> dict:
    return {"email": c.email, "email_consent": c.email_consent, "consent_status": c.consent_status}


@router.get("/contacts/{contact_id}/subscription")
def subscription(contact_id: str, _: User = Depends(require("contacts.view")), db: Session = Depends(get_db)):
    return _out(get_or_404(db, Contact, contact_id))


@router.put("/contacts/{contact_id}/subscription")
def set_subscription(contact_id: str, body: SubscriptionIn,
                     user: User = Depends(require("conversations.reply", "appointments.manage")),
                     db: Session = Depends(get_db)):
    """Staff record what the patient asked for. Each change is audited, without the address itself."""
    c = get_or_404(db, Contact, contact_id)
    changes = body.model_dump(exclude_unset=True, exclude_none=True)
    if "email" in changes:
        email = changes["email"].strip().lower() or None
        if email != c.email:  # consent belongs to the address it was given for
            c.email, c.email_consent = email, "unknown"
    for key in ("email_consent", "consent_status"):
        if key in changes:
            setattr(c, key, changes[key])
    audit(db, user, "contact.subscription", "contact", c.id,
          {k: v for k, v in changes.items() if k != "email"} | ({"email": "changed"} if "email" in changes else {}))
    db.commit()
    return _out(c)


def _page(text_en: str, text_fr: str, form: str = "") -> HTMLResponse:
    return HTMLResponse(
        '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
        '<meta name="referrer" content="no-referrer"><title>MICEI email subscription</title>'
        '<body style="font-family:sans-serif;max-width:32rem;margin:3rem auto;padding:0 1rem">'
        f'<p>{text_en}</p><p lang="fr">{text_fr}</p>{form}</body></html>',
        headers={"Cache-Control": "no-store"})


@router.get("/public/unsubscribe", response_class=HTMLResponse)
def unsubscribe_page(token: str):
    """Only shows a button: mail scanners open links, and that must not unsubscribe anyone."""
    if not unsubscribe_contact_id(token):
        return _page("This link is not valid.", "Ce lien n’est pas valide.")
    return _page("Stop receiving emails from the hospital?", "Ne plus recevoir les e-mails de l’hôpital ?",
                 f'<form method="post" action="unsubscribe?token={escape(token)}"><button>Unsubscribe / Se désabonner</button></form>')


@router.post("/public/unsubscribe", response_class=HTMLResponse)
def unsubscribe(token: str, db: Session = Depends(get_db)):
    contact_id = unsubscribe_contact_id(token)
    contact = db.get(Contact, contact_id) if contact_id else None
    if contact is None:
        return _page("This link is not valid.", "Ce lien n’est pas valide.")
    contact.email_consent = "opted_out"
    if contact.email:
        from app.services.suppression import suppress
        suppress(db, contact.email, "unsubscribed", "unsubscribe link")
    audit(db, None, "contact.unsubscribe", "contact", contact.id, {"channel": "email"})
    db.commit()
    return _page("You will not receive further emails.", "Vous ne recevrez plus d’e-mails.")


def _webhook_allowed(authorization: str) -> bool:
    """The shared secret, as a Bearer token or as the password in https://brevo:SECRET@host/..."""
    secret = get_settings().email_webhook_secret
    scheme, _, value = authorization.partition(" ")
    if scheme.lower() == "basic":
        try:
            value = base64.b64decode(value, validate=True).decode().partition(":")[2]
        except (ValueError, UnicodeDecodeError):
            return False
    elif scheme.lower() != "bearer":
        return False
    return bool(secret) and hmac.compare_digest(value.encode(), secret.encode())


@router.post("/public/email-events")
def email_events(body: dict | list[dict], authorization: str = Header(default=""), db: Session = Depends(get_db)):
    """Brevo's delivery reports. Off (404) until EMAIL_WEBHOOK_SECRET is set."""
    if len(get_settings().email_webhook_secret) < 16:
        raise HTTPException(404, "Not found")
    if not _webhook_allowed(authorization):
        raise HTTPException(401, "Not allowed")
    from app.services.email_events import apply_event
    events = body if isinstance(body, list) else [body]
    for e in events[:500]:
        apply_event(db, str(e.get("event", "")), str(e.get("email", ""))[:200], str(e.get("message-id", ""))[:200])
        db.flush()
    db.commit()
    return {"received": len(events[:500])}
