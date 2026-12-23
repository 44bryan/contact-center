"""Password hashing (scrypt, standard library), JWT access tokens and the RBAC permission catalogue."""
from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

import jwt

MAX_FAILED_LOGINS = 5
LOCKOUT = timedelta(minutes=15)
MIN_PASSWORD_LENGTH = 10


def utcnow() -> datetime:
    """Naive UTC timestamps are used everywhere so SQLite and PostgreSQL behave identically."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return f"scrypt${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, salt_hex, digest_hex = stored.split("$")
        if scheme != "scrypt":
            return False
        digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt_hex), n=2**14, r=8, p=1, dklen=32)
        return hmac.compare_digest(digest.hex(), digest_hex)
    except (ValueError, AttributeError):
        return False


def password_problem(password: str) -> str | None:
    if len(password) < MIN_PASSWORD_LENGTH:
        return f"Password must be at least {MIN_PASSWORD_LENGTH} characters"
    if password.lower() == password or not any(c.isdigit() for c in password):
        return "Password must contain an upper-case letter and a digit"
    return None


def create_token(user_id: str, sid: str, secret: str, ttl_minutes: int) -> str:
    """A short-lived access token. It names the server-side session (`sid`); the session row decides whether it still works."""
    now = datetime.now(timezone.utc)
    return jwt.encode({"sub": user_id, "sid": sid, "typ": "access", "iat": now, "exp": now + timedelta(minutes=ttl_minutes)}, secret, algorithm="HS256")


def decode_token(token: str, secret: str) -> tuple[str, str] | None:
    """(user id, session id) of a valid, unexpired access token, else None."""
    try:
        claims = jwt.decode(token, secret, algorithms=["HS256"], options={"require": ["exp", "sub", "sid"]})
        if claims.get("typ") != "access" or not claims.get("sub") or not claims.get("sid"):
            return None
        return claims["sub"], claims["sid"]
    except jwt.PyJWTError:
        return None


# ---------------------------------------------------------------- RBAC
PERMISSIONS = [
    "dashboard.view", "conversations.view", "conversations.reply", "contacts.view",
    "knowledge.view", "knowledge.manage", "knowledge.approve",
    "appointments.view", "appointments.manage", "services.view", "services.manage", "pricing.approve",
    "tickets.view", "tickets.manage", "ai.view", "ai.manage", "ai.playground", "governance.manage",
    "costs.view", "users.manage", "audit.view", "settings.manage", "health.view",
    "campaigns.view", "campaigns.manage", "referrals.view", "referrals.manage",
    "qa.view", "qa.manage", "workflows.manage", "reports.view", "reports.export",
    # Quality evaluations. `qa.manage` is the older name for everything below except approval.
    "qa.view_own", "qa.create", "qa.edit", "qa.submit", "qa.review", "qa.approve", "qa.delete", "qa.export",
    "sla.supervise",  # receives alerts about late replies and reads the results
    "contacts.manage", "contacts.merge", "tasks.view", "tasks.manage",
    "workforce.view", "workforce.manage",
    "whatsapp_templates.view", "whatsapp_templates.manage", "whatsapp_templates.submit",  # submit = send to Meta and sync from Meta
]

_VIEW_ALL = [p for p in PERMISSIONS if p.endswith(".view")]

_QA_STAFF = ["qa.view", "qa.view_own", "qa.create", "qa.edit", "qa.submit", "qa.review", "qa.export"]

DEFAULT_ROLES: dict[str, list[str]] = {
    "Super Administrator": ["*"],
    "IT Administrator": _VIEW_ALL + ["users.manage", "settings.manage", "ai.manage", "ai.playground", "whatsapp_templates.manage", "whatsapp_templates.submit"],
    "AI Administrator": ["dashboard.view", "ai.view", "ai.manage", "ai.playground", "governance.manage", "knowledge.view",
                         "conversations.view", "costs.view", "health.view", "qa.view"],
    "Contact Centre Manager": ["dashboard.view", "conversations.view", "conversations.reply", "contacts.view", "tickets.view",
                               "tickets.manage", "appointments.view", "appointments.manage", "services.view", "knowledge.view",
                               "ai.view", "ai.playground", "governance.manage", "costs.view", *_QA_STAFF, "qa.delete", "qa.approve",
                               "sla.supervise", "contacts.manage", "contacts.merge", "tasks.view", "tasks.manage", "workforce.view", "workforce.manage",
                               "whatsapp_templates.view", "whatsapp_templates.manage"],
    "Contact Centre Supervisor": ["dashboard.view", "conversations.view", "conversations.reply", "contacts.view", "tickets.view",
                                  "tickets.manage", "appointments.view", "appointments.manage", "services.view", "knowledge.view",
                                  *_QA_STAFF, "sla.supervise", "contacts.manage", "contacts.merge", "tasks.view", "tasks.manage", "workforce.view", "workforce.manage",
                                  "whatsapp_templates.view", "whatsapp_templates.manage"],
    "Contact Centre Agent": ["conversations.view", "conversations.reply", "contacts.view", "tickets.view", "tickets.manage",
                             "appointments.view", "appointments.manage", "services.view", "knowledge.view", "qa.view_own",
                             "contacts.manage", "tasks.view", "tasks.manage", "whatsapp_templates.view"],
    "Knowledge Base Manager": ["knowledge.view", "knowledge.manage", "ai.playground", "services.view"],
    "Knowledge Base Approver": ["knowledge.view", "knowledge.approve", "services.view", "pricing.approve"],
    "Appointment Officer": ["appointments.view", "appointments.manage", "contacts.view", "contacts.manage", "services.view", "tasks.view", "tasks.manage"],
    "Department Manager": ["dashboard.view", "appointments.view", "tickets.view", "tickets.manage", "services.view", "knowledge.view"],
    "Quality Assurance Officer": ["dashboard.view", "conversations.view", "tickets.view", "ai.view", "ai.playground", "knowledge.view", *_QA_STAFF, "qa.delete"],
    "Finance Manager": ["dashboard.view", "costs.view", "services.view", "services.manage", "pricing.approve"],
    "Auditor": _VIEW_ALL,
    "Read-only Executive": ["dashboard.view", "costs.view"],
    # Proposed approver roles for bulk messages. The hospital must confirm the titles; who may approve is set in Settings (campaign_approval).
    "Administrative Director": ["dashboard.view", "campaigns.view", "reports.view", "costs.view", "conversations.view"],
    "Deputy Administrative Director": ["dashboard.view", "campaigns.view", "reports.view", "costs.view", "conversations.view"],
}


def has_permission(granted: list[str] | set[str], needed: str) -> bool:
    return "*" in granted or needed in granted
