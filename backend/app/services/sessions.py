"""Server-side sessions: sign-in, silent refresh, revocation, one-time websocket tickets and sign-in throttling.

The access token (15 minutes) names a session row. Every request reads that row, so ending a session takes effect at once in
every API process and in the worker. A refresh token (opaque, stored only as a sha256 hash) renews the access token and is
replaced each time it is used. Presenting an old one again means it was copied, so the whole session is ended.
"""
from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta

from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import create_token, decode_token, utcnow
from app.db.models import AuthSession, LoginAttempt, Role, User, WsTicket
from app.services.common import audit, get_setting

TOUCH_EVERY = timedelta(seconds=60)      # last_seen_at is written at most this often
REFRESH_GRACE = timedelta(seconds=10)    # two tabs may refresh at once; the loser is not treated as a thief
WS_TICKET_TTL = timedelta(seconds=30)
IP_FAILURES, IP_WINDOW = 10, timedelta(minutes=5)
ACCOUNT_FAILURES, ACCOUNT_WINDOW = 5, timedelta(minutes=15)


def _hash(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


# ---------------------------------------------------------------- policy
def policy(db: Session) -> tuple[timedelta, timedelta]:
    """(absolute lifetime, idle timeout). Hospital settings first, then the environment defaults."""
    s, row = get_settings(), get_setting(db, "session_policy") or {}
    hours = row.get("absolute_hours") or s.session_absolute_hours
    minutes = row.get("idle_minutes") or s.session_idle_minutes
    return timedelta(hours=hours), timedelta(minutes=minutes)


def is_live(sess: AuthSession, db: Session, now: datetime | None = None) -> bool:
    now = now or utcnow()
    _, idle = policy(db)
    return sess.revoked_at is None and sess.expires_at > now and sess.last_seen_at + idle > now


# ---------------------------------------------------------------- create / authenticate
def create_session(db: Session, user: User, ip: str, user_agent: str, mfa_verified: bool) -> tuple[AuthSession, str, str]:
    """Returns (session row, access token, refresh token). The caller commits."""
    absolute, _ = policy(db)
    now, refresh = utcnow(), secrets.token_urlsafe(32)
    sess = AuthSession(id=secrets.token_urlsafe(24), user_id=user.id, created_at=now, last_seen_at=now, expires_at=now + absolute,
                       ip=(ip or "")[:64], user_agent=(user_agent or "")[:200], mfa_verified=mfa_verified,
                       auth_version=user.auth_version or 0, refresh_hash=_hash(refresh))
    db.add(sess)
    db.flush()
    return sess, access_token(sess), refresh


def access_token(sess: AuthSession) -> str:
    s = get_settings()
    return create_token(sess.user_id, sess.id, s.jwt_secret, s.jwt_ttl_minutes)


def session_user(db: Session, sid: str, user_id: str, touch: bool = True) -> tuple[User, AuthSession] | None:
    """The user and session behind a (user id, sid) pair when the session is still good, else None."""
    sess = db.get(AuthSession, sid)
    if sess is None or sess.user_id != user_id or not is_live(sess, db):
        return None
    user = db.get(User, user_id)
    if user is None or not user.is_active or sess.auth_version != (user.auth_version or 0):
        return None
    now = utcnow()
    if touch and now - sess.last_seen_at >= TOUCH_EVERY:
        sess.last_seen_at = now
        db.commit()
    return user, sess


def authenticate(db: Session, token: str | None) -> tuple[User, AuthSession] | None:
    claims = decode_token(token, get_settings().jwt_secret) if token else None
    return session_user(db, claims[1], claims[0]) if claims else None


# ---------------------------------------------------------------- refresh
def rotate_refresh(db: Session, presented: str | None, ip: str, user_agent: str) -> tuple[User, AuthSession, str, str | None] | str | None:
    """Exchange a refresh token. Returns (user, session, access token, new refresh token or None when inside the grace window),
    the string 'reuse' when a replaced token was shown again (the session is now revoked), or None when it is simply not valid."""
    if not presented:
        return None
    digest = _hash(presented)
    sess = db.scalar(select(AuthSession).where((AuthSession.refresh_hash == digest) | (AuthSession.prev_refresh_hash == digest)))
    if sess is None:
        return None
    now = utcnow()
    if sess.revoked_at is not None:
        return None
    if sess.refresh_hash != digest:  # an old token
        if sess.refresh_rotated_at and now - sess.refresh_rotated_at <= REFRESH_GRACE:
            found = session_user(db, sess.id, sess.user_id)
            return (found[0], sess, access_token(sess), None) if found else None
        user = db.get(User, sess.user_id)
        revoke(db, sess, None, "refresh_reuse")
        audit(db, user, "session.refresh_reuse", "session", sess.id, {"ip": ip, "user_agent": (user_agent or "")[:200]}, ip=ip)
        db.commit()
        return "reuse"
    found = session_user(db, sess.id, sess.user_id, touch=False)
    if found is None:
        return None
    new = secrets.token_urlsafe(32)
    # Compare-and-swap: only one of two simultaneous requests carrying the same token can rotate it. The other falls back to the grace window.
    won = db.execute(update(AuthSession).where(AuthSession.id == sess.id, AuthSession.refresh_hash == digest, AuthSession.revoked_at.is_(None))
                     .values(prev_refresh_hash=digest, refresh_hash=_hash(new), refresh_rotated_at=now, last_seen_at=now)).rowcount
    db.commit()
    db.refresh(sess)
    if not won:
        again = session_user(db, sess.id, sess.user_id)
        return (again[0], sess, access_token(sess), None) if again and sess.prev_refresh_hash == digest else None
    return found[0], sess, access_token(sess), new


# ---------------------------------------------------------------- revoke
def revoke(db: Session, sess: AuthSession, by: User | None, reason: str) -> None:
    if sess.revoked_at is None:
        sess.revoked_at, sess.revoked_by, sess.revoke_reason = utcnow(), by.id if by else None, reason[:60]


def revoke_user(db: Session, user_id: str, by: User | None, reason: str, keep: str | None = None) -> int:
    """End every live session of a user (except `keep`), and raise auth_version so nothing issued earlier can come back.
    The caller commits, and writes the audit record that says why."""
    now = utcnow()
    q = update(AuthSession).where(AuthSession.user_id == user_id, AuthSession.revoked_at.is_(None))
    if keep:
        q = q.where(AuthSession.id != keep)
    n = db.execute(q.values(revoked_at=now, revoked_by=by.id if by else None, revoke_reason=reason[:60])).rowcount or 0
    user = db.get(User, user_id)
    if user is not None:
        user.auth_version = (user.auth_version or 0) + 1
        if keep:  # the session we kept belongs to the new version
            db.execute(update(AuthSession).where(AuthSession.id == keep).values(auth_version=user.auth_version))
    return n


def revoke_role(db: Session, role_id: str, by: User | None, reason: str) -> int:
    """A role's permissions changed: everyone holding it signs in again."""
    total = 0
    for uid_ in db.scalars(select(User.id).where(User.role_id == role_id)).all():
        total += revoke_user(db, uid_, by, reason)
    return total


def active_sessions(db: Session, user_id: str) -> list[AuthSession]:
    rows = db.scalars(select(AuthSession).where(AuthSession.user_id == user_id, AuthSession.revoked_at.is_(None))
                      .order_by(AuthSession.last_seen_at.desc())).all()
    return [r for r in rows if is_live(r, db)]


def session_out(sess: AuthSession, current_id: str | None = None) -> dict:
    return {"id": sess.id, "created_at": sess.created_at.isoformat(), "last_seen_at": sess.last_seen_at.isoformat(),
            "expires_at": sess.expires_at.isoformat(), "ip": sess.ip, "user_agent": sess.user_agent, "mfa_verified": sess.mfa_verified,
            "current": sess.id == current_id}


# ---------------------------------------------------------------- websocket tickets
def issue_ws_ticket(db: Session, sess: AuthSession) -> str:
    ticket = secrets.token_urlsafe(32)
    now = utcnow()
    db.execute(delete(WsTicket).where(WsTicket.expires_at < now - timedelta(minutes=10)))  # housekeeping
    db.add(WsTicket(id=_hash(ticket), session_id=sess.id, expires_at=now + WS_TICKET_TTL))
    db.commit()
    return ticket


def redeem_ws_ticket(db: Session, ticket: str | None) -> tuple[User, AuthSession] | None:
    """Single use: the UPDATE only succeeds for the first caller, in whichever process."""
    if not ticket:
        return None
    now = utcnow()
    hit = db.execute(update(WsTicket).where(WsTicket.id == _hash(ticket), WsTicket.used_at.is_(None), WsTicket.expires_at > now)
                     .values(used_at=now)).rowcount
    db.commit()
    if not hit:
        return None
    row = db.get(WsTicket, _hash(ticket))
    sess = db.get(AuthSession, row.session_id) if row else None
    return session_user(db, sess.id, sess.user_id, touch=False) if sess else None


# ---------------------------------------------------------------- sign-in throttling (database, so restarts and replicas share it)
def _key(kind: str, value: str) -> str:
    return _hash(f"{kind}:{value.strip().lower()}")


def _count(db: Session, kind: str, value: str, window: timedelta) -> int:
    return db.scalar(select(func.count()).select_from(LoginAttempt).where(
        LoginAttempt.kind == kind, LoginAttempt.key == _key(kind, value), LoginAttempt.created_at > utcnow() - window)) or 0


def ip_blocked(db: Session, ip: str) -> bool:
    return _count(db, "ip", ip, IP_WINDOW) >= IP_FAILURES


def account_blocked(db: Session, email: str) -> bool:
    """True for any address, real or not, so a locked answer reveals nothing."""
    return _count(db, "account", email, ACCOUNT_WINDOW) >= ACCOUNT_FAILURES


def record_failure(db: Session, ip: str, email: str | None = None) -> int:
    """Count a failed sign-in against the address and (when given) the account. Returns the account's failures in the window."""
    db.add(LoginAttempt(kind="ip", key=_key("ip", ip)))
    if email is not None:
        db.add(LoginAttempt(kind="account", key=_key("account", email)))
    db.flush()
    db.execute(delete(LoginAttempt).where(LoginAttempt.created_at < utcnow() - timedelta(hours=2)))  # housekeeping
    return _count(db, "account", email, ACCOUNT_WINDOW) if email is not None else 0


def clear_account(db: Session, email: str) -> None:
    db.execute(delete(LoginAttempt).where(LoginAttempt.kind == "account", LoginAttempt.key == _key("account", email)))


class _Events:
    def clear(self) -> None:  # test helper kept from the in-memory limiter this replaced
        from app.db.session import SessionLocal
        try:
            with SessionLocal() as db:
                db.execute(delete(LoginAttempt).where(LoginAttempt.kind == "ip"))  # per-address counters only; account locks stay, as they always did
                db.commit()
        except Exception:  # noqa: BLE001 - the table does not exist yet (nothing has started the app)
            pass


class DbLoginLimiter:
    _events = _Events()
