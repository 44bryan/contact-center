"""Who may create and manage which accounts.

Super Administrators manage everything, including roles. Anyone else with `users.manage` (an IT Administrator) can only
create and manage accounts whose role a Super Administrator has delegated, and never a role that holds an administrative
permission. These rules are enforced here, on the server, whatever the screens show.
"""
from __future__ import annotations

import secrets

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.automation import SlidingWindowLimiter
from app.core.security import hash_password, password_problem, verify_password
from app.db.models import Role, User
from app.services.common import get_setting

ELEVATED = {"*", "users.manage", "settings.manage", "ai.manage", "governance.manage"}
DEFAULT_DELEGATED = ["Contact Centre Agent"]
_confirm_limiter = SlidingWindowLimiter(5, 300)


def is_super(user: User) -> bool:
    return "*" in (user.role.permissions or [])


def delegated_names(db: Session) -> list[str]:
    return list(get_setting(db, "delegated_roles") or DEFAULT_DELEGATED)


def delegation_problem(db: Session, names) -> str | None:
    """Why this list may not be delegated, or None."""
    if not isinstance(names, list) or not all(isinstance(n, str) for n in names):
        return "Give a list of role names"
    roles = {r.name: r for r in db.query(Role).all()}
    for n in names:
        if n not in roles:
            return f"Unknown role: {n}"
        if set(roles[n].permissions or []) & ELEVATED:
            return f"{n} holds administrative permissions and cannot be delegated"
    return None


def may_assign(db: Session, actor: User, role: Role) -> bool:
    if is_super(actor):
        return True
    return role.name in delegated_names(db) and not (set(role.permissions or []) & ELEVATED)


def may_manage(db: Session, actor: User, target: User) -> bool:
    if is_super(actor):
        return True
    return target.id != actor.id and may_assign(db, actor, target.role)


def require_manage(db: Session, actor: User, target: User) -> None:
    if not may_manage(db, actor, target):
        raise HTTPException(403, "You cannot manage this account")


def require_assign(db: Session, actor: User, role: Role) -> None:
    if not may_assign(db, actor, role):
        raise HTTPException(403, "You cannot give this role")


def confirm_identity(actor: User, password: str | None) -> None:
    """Sensitive actions need the administrator's own password again, so a left-open session is not enough."""
    if _confirm_limiter.blocked(actor.id):
        raise HTTPException(429, "Too many wrong passwords. Wait a few minutes.")
    if not password or not verify_password(password, actor.password_hash):
        _confirm_limiter.allow(actor.id)
        raise HTTPException(403, "Enter your own password to confirm this action")


def temporary_password() -> str:
    while True:
        p = secrets.token_urlsafe(12) + "-Aa7"
        if not password_problem(p):
            return p


def apply_reset(target: User) -> str:
    """Set a random one-time password. The person must choose their own at the next sign-in."""
    p = temporary_password()
    target.password_hash, target.must_change_password = hash_password(p), True
    target.locked_until, target.failed_logins = None, 0
    return p
