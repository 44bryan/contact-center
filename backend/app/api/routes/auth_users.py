from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import Page, client_ip, current_user, get_or_404, require
from app.core import pilot
from app.core.config import get_settings
from app.core.security import LOCKOUT, PERMISSIONS, hash_password, password_problem, utcnow, verify_password
from app.db.models import AuthSession, Department, Role, User
from app.db.session import get_db
from app.core.automation import new_totp_secret, totp_uri, verify_totp
from app.core.crypto import decrypt_field, encrypt_field, is_encrypted
from app.services import accounts, sessions
from app.services.common import THEME_IDS, audit, get_setting


def _mfa_plaintext(user: User) -> str:
    """Return the MFA secret in plaintext, transparently decrypting if stored encrypted."""
    raw = user.mfa_secret or ""
    try:
        return decrypt_field(raw) if is_encrypted(raw) else raw
    except ValueError:
        raise HTTPException(503, "Two-step sign-in cannot be checked. Ask your administrator.") from None

router = APIRouter()

# Sign-in limits live in the database (services/sessions.py): 10 failures per address per 5 minutes, 5 per account per 15.
# The name is kept because the tests clear it between runs.
_login_limiter = sessions.DbLoginLimiter()
REFRESH_COOKIE = "micei_refresh"


def set_refresh_cookie(response: Response, refresh: str, db: Session) -> None:
    """The refresh token is only ever in an httpOnly cookie, so a script in the page cannot read it. It is sent to /auth only,
    and SameSite=Strict keeps other sites from using it. (The browser reaches the API through the same origin proxy.)"""
    absolute, _ = sessions.policy(db)
    response.set_cookie(REFRESH_COOKIE, refresh, max_age=int(absolute.total_seconds()), path="/api/v1/auth", httponly=True,
                        samesite="strict", secure=get_settings().public_base_url.lower().startswith("https://"))


def clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(REFRESH_COOKIE, path="/api/v1/auth")


def _agent(request: Request) -> str:
    return request.headers.get("user-agent", "")[:200]


def user_out(u: User) -> dict:
    return {"id": u.id, "email": u.email, "full_name": u.full_name, "role": u.role.name, "role_id": u.role_id,
            "permissions": u.role.permissions or [], "is_active": u.is_active, "must_change_password": bool(u.must_change_password), "availability": u.availability,
            "department_id": u.department_id, "languages": u.languages or [], "skills": u.skills or [], "mfa_enabled": bool(u.mfa_enabled), "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None}


class LoginIn(BaseModel):
    email: str = Field(max_length=200)
    password: str = Field(max_length=200)
    otp: str | None = Field(default=None, max_length=12)


@router.post("/auth/login")
def login(body: LoginIn, request: Request, response: Response, db: Session = Depends(get_db)):
    ip = client_ip(request)
    if sessions.ip_blocked(db, ip):
        raise HTTPException(429, "Too many login attempts. Please try again later.")
    email = body.email.strip().lower()
    user = db.scalar(select(User).where(User.email == email))
    generic = HTTPException(401, "Invalid email or password")  # the one answer for unknown address, wrong password and locked account
    if user is None:
        verify_password(body.password, "scrypt$00$00")  # keep timing similar for unknown accounts
        sessions.record_failure(db, ip, email)
        db.commit()
        raise generic
    if sessions.account_blocked(db, email):
        verify_password(body.password, "scrypt$00$00")
        audit(db, user, "auth.login_blocked", "user", user.id, ip=ip)  # the audit trail says what the caller is not told
        db.commit()
        raise generic
    if not user.is_active or not verify_password(body.password, user.password_hash):
        user.failed_logins = (user.failed_logins or 0) + 1
        if sessions.record_failure(db, ip, email) >= sessions.ACCOUNT_FAILURES:
            user.locked_until, user.failed_logins = utcnow() + LOCKOUT, 0
            audit(db, user, "auth.lockout", "user", user.id, ip=ip)
        audit(db, user, "auth.login_failed", "user", user.id, ip=ip)
        db.commit()
        raise generic
    if user.mfa_enabled:
        if not body.otp:
            sessions.record_failure(db, ip)
            db.commit()
            raise HTTPException(401, "mfa_required")  # password was correct; the client now asks for the code
        if not verify_totp(_mfa_plaintext(user), body.otp):
            user.failed_logins = (user.failed_logins or 0) + 1
            if sessions.record_failure(db, ip, email) >= sessions.ACCOUNT_FAILURES:
                user.locked_until, user.failed_logins = utcnow() + LOCKOUT, 0
                audit(db, user, "auth.lockout", "user", user.id, ip=ip)
            audit(db, user, "auth.mfa_failed", "user", user.id, ip=ip)
            db.commit()
            raise HTTPException(401, "Invalid authentication code")
    user.failed_logins, user.locked_until, user.last_login_at = 0, None, utcnow()
    sessions.clear_account(db, email)
    if user.availability == "offline":
        user.availability = "available"
    sess, access, refresh = sessions.create_session(db, user, ip, _agent(request), mfa_verified=bool(user.mfa_enabled))
    audit(db, user, "auth.login", "user", user.id, ip=ip)
    audit(db, user, "session.login", "session", sess.id, {"mfa": bool(user.mfa_enabled), "user_agent": sess.user_agent}, ip=ip)
    db.commit()
    set_refresh_cookie(response, refresh, db)
    return {"access_token": access, "token_type": "bearer", "expires_in": get_settings().jwt_ttl_minutes * 60, "user": user_out(user)}


@router.post("/auth/refresh")
def refresh_session(request: Request, response: Response, db: Session = Depends(get_db)):
    """Public on purpose: it is authenticated by the httpOnly refresh cookie, which is replaced on every use."""
    result = sessions.rotate_refresh(db, request.cookies.get(REFRESH_COOKIE), client_ip(request), _agent(request))
    if not isinstance(result, tuple):
        clear_refresh_cookie(response)
        response.status_code = 401
        return {"detail": "Session expired" if result is None else "Session ended"}
    user, sess, access, new_refresh = result
    if new_refresh:
        set_refresh_cookie(response, new_refresh, db)
    return {"access_token": access, "token_type": "bearer", "expires_in": get_settings().jwt_ttl_minutes * 60, "user": user_out(user)}


@router.post("/auth/logout")
def logout(request: Request, response: Response, user: User = Depends(current_user), db: Session = Depends(get_db)):
    sess = db.get(AuthSession, request.state.session_id)
    sessions.revoke(db, sess, user, "logout")
    audit(db, user, "session.logout", "session", sess.id, ip=client_ip(request))
    db.commit()
    clear_refresh_cookie(response)
    return {"signed_out": True}


@router.post("/auth/logout-all")
def logout_all(request: Request, response: Response, user: User = Depends(current_user), db: Session = Depends(get_db)):
    n = sessions.revoke_user(db, user.id, user, "logout_all")
    audit(db, user, "session.revoke_all", "user", user.id, {"count": n, "reason": "logout_all"}, ip=client_ip(request))
    db.commit()
    clear_refresh_cookie(response)
    return {"revoked": n}


@router.get("/auth/sessions")
def my_sessions(request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return {"items": [sessions.session_out(x, request.state.session_id) for x in sessions.active_sessions(db, user.id)]}


@router.delete("/auth/sessions/{session_id}")
def end_my_session(session_id: str, request: Request, response: Response, user: User = Depends(current_user), db: Session = Depends(get_db)):
    sess = db.get(AuthSession, session_id)
    if sess is None or sess.user_id != user.id:  # somebody else's session looks like no session
        raise HTTPException(404, "Session not found")
    sessions.revoke(db, sess, user, "revoked_by_user")
    audit(db, user, "session.revoke", "session", sess.id, {"own": True}, ip=client_ip(request))
    db.commit()
    if sess.id == request.state.session_id:
        clear_refresh_cookie(response)
    return {"revoked": True}


@router.post("/auth/ws-ticket")
def ws_ticket(request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """A 30-second, single-use pass for the live feed, so the long-lived token never appears in a URL or a proxy log."""
    sess = db.get(AuthSession, request.state.session_id)
    return {"ticket": sessions.issue_ws_ticket(db, sess), "expires_in": int(sessions.WS_TICKET_TTL.total_seconds())}


@router.get("/auth/me")
def me(user: User = Depends(current_user), db: Session = Depends(get_db)):
    s = get_settings()
    from app.api.deps import patient_scope
    scope = patient_scope(user)
    profile = user_out(user)
    if scope not in ("demo", "all"):
        visible = {"dashboard.view"}
        if scope in ("assigned", "department"):
            visible.update(("conversations.view", "conversations.reply"))
        profile["permissions"] = sorted(p for p in visible if "*" in profile["permissions"] or p in profile["permissions"])
    return {**profile, "patient_scope": scope, "app_mode": s.app_mode, "hospital_name": s.hospital_name,
            "whatsapp_live": s.whatsapp_live_enabled, "theme": user.theme, "color_mode": user.color_mode,
            "default_theme": get_setting(db, "default_theme"), "pilot": pilot.status()}


class AppearanceIn(BaseModel):
    theme: str | None = Field(default=None, max_length=20)
    color_mode: str | None = Field(default=None, max_length=10)


@router.put("/auth/me/appearance")
def set_appearance(body: AppearanceIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """The signed-in person's own look. An empty value goes back to the hospital default."""
    if body.theme is not None:
        if body.theme not in ("", *THEME_IDS):
            raise HTTPException(422, "Unknown theme")
        user.theme = body.theme
    if body.color_mode is not None:
        if body.color_mode not in ("", "light", "dark", "system"):
            raise HTTPException(422, "Unknown light or dark choice")
        user.color_mode = body.color_mode
    db.commit()
    return {"theme": user.theme, "color_mode": user.color_mode}


class CodeIn(BaseModel):
    code: str = Field(max_length=12)


class PasswordIn(BaseModel):
    password: str = Field(max_length=200)


@router.post("/auth/mfa/setup")
def mfa_setup(user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Step 1: create a secret to scan into an authenticator app. MFA stays off until a code is confirmed."""
    if user.mfa_enabled:
        raise HTTPException(409, "Multi-factor authentication is already enabled")
    secret = new_totp_secret()
    user.mfa_secret = encrypt_field(secret)  # stored encrypted at rest
    db.commit()
    return {"secret": secret, "uri": totp_uri(secret, user.email, f"{get_settings().hospital_name} Contact Centre")}


@router.post("/auth/mfa/enable")
def mfa_enable(body: CodeIn, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not user.mfa_secret or not verify_totp(_mfa_plaintext(user), body.code):
        raise HTTPException(422, "That code is not valid. Check the time on your phone and try again.")
    user.mfa_enabled = True
    sessions.revoke_user(db, user.id, user, "mfa_changed", keep=request.state.session_id)
    audit(db, user, "auth.mfa_enabled", "user", user.id, ip=client_ip(request))
    db.commit()
    return user_out(user)


@router.post("/auth/mfa/disable")
def mfa_disable(body: PasswordIn, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not verify_password(body.password, user.password_hash):
        raise HTTPException(403, "Password is incorrect")
    user.mfa_enabled, user.mfa_secret = False, None
    sessions.revoke_user(db, user.id, user, "mfa_changed", keep=request.state.session_id)
    audit(db, user, "auth.mfa_disabled", "user", user.id, ip=client_ip(request))
    db.commit()
    return user_out(user)


class AvailabilityIn(BaseModel):
    availability: str = Field(pattern="^(available|busy|away|offline|in_call)$")


@router.put("/auth/me/availability")
def set_availability(body: AvailabilityIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    user.availability = body.availability
    db.commit()
    return user_out(user)


@router.get("/roles")
def roles(user: User = Depends(require("users.manage")), db: Session = Depends(get_db)):
    rows = db.scalars(select(Role).order_by(Role.name)).all()
    return {"permissions": PERMISSIONS, "delegated": accounts.delegated_names(db), "can_edit_roles": accounts.is_super(user),
            "items": [{"id": r.id, "name": r.name, "permissions": r.permissions, "is_system": r.is_system,
                       "assignable": accounts.may_assign(db, user, r)} for r in rows]}


class RoleIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    permissions: list[str]
    acting_password: str = Field(default="", max_length=200)


@router.post("/roles")
def create_role(body: RoleIn, user: User = Depends(require("users.manage")), db: Session = Depends(get_db)):
    unknown = [p for p in body.permissions if p not in PERMISSIONS]
    if unknown:
        raise HTTPException(422, f"Unknown permissions: {', '.join(unknown)}")
    if not accounts.is_super(user):
        raise HTTPException(403, "Only a Super Administrator can create roles")
    accounts.confirm_identity(user, body.acting_password)
    if db.scalar(select(Role).where(Role.name == body.name)):
        raise HTTPException(409, "A role with this name already exists")
    role = Role(name=body.name, permissions=body.permissions)
    db.add(role)
    audit(db, user, "role.create", "role", "", {"name": body.name, "permissions": body.permissions})
    db.commit()
    return {"id": role.id, "name": role.name, "permissions": role.permissions, "is_system": False}


@router.get("/staff")
def staff_names(_: User = Depends(require("conversations.view", "tickets.view", "qa.view", "qa.view_own", "users.manage")), db: Session = Depends(get_db)):
    """Names of staff, so that records do not show internal codes. No email, role or status."""
    return {"items": [{"id": i, "full_name": n, "is_active": a} for i, n, a in db.execute(
        select(User.id, User.full_name, User.is_active).order_by(User.full_name)).all()]}


@router.get("/users")
def list_users(page: Page = Depends(), user: User = Depends(require("users.manage")), db: Session = Depends(get_db)):
    rows = db.scalars(select(User).order_by(User.full_name).limit(page.limit).offset(page.offset)).all()
    return {"items": [{**user_out(u), "can_manage": accounts.may_manage(db, user, u)} for u in rows]}


class UserIn(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=200)
    full_name: str = Field(min_length=2, max_length=160)
    password: str = Field(max_length=200)
    role_id: str


@router.post("/users")
def create_user(body: UserIn, user: User = Depends(require("users.manage")), db: Session = Depends(get_db)):
    problem = password_problem(body.password)
    if problem:
        raise HTTPException(422, problem)
    email = body.email.strip().lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "A user with this email already exists")
    role = get_or_404(db, Role, body.role_id)
    accounts.require_assign(db, user, role)
    new = User(email=email, full_name=body.full_name, password_hash=hash_password(body.password), role_id=role.id)
    db.add(new)
    db.flush()
    audit(db, user, "user.create", "user", new.id, {"email": email, "role": role.name})
    db.commit()
    db.refresh(new)
    return user_out(new)


class UserPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")  # a password cannot be set here: use the reset procedure
    acting_password: str = Field(default="", max_length=200)  # needed to change a role or switch an account on or off
    full_name: str | None = Field(default=None, min_length=2, max_length=160)
    role_id: str | None = None
    is_active: bool | None = None
    department_id: str | None = None  # send null to remove
    languages: list[Literal["en", "fr"]] | None = None
    skills: list[str] | None = Field(default=None, max_length=20)


@router.patch("/users/{user_id}")
def update_user(user_id: str, body: UserPatch, user: User = Depends(require("users.manage")), db: Session = Depends(get_db)):
    target = get_or_404(db, User, user_id)
    if target.id == user.id:
        if body.role_id is not None or body.is_active is not None:
            raise HTTPException(403, "You cannot change your own role or status")
    else:
        accounts.require_manage(db, user, target)
    if body.role_id is not None and body.role_id != target.role_id or body.is_active is not None and body.is_active != target.is_active:
        accounts.confirm_identity(user, body.acting_password)
    changes = {}
    if body.full_name is not None:
        target.full_name = changes["full_name"] = body.full_name
    if body.role_id is not None and body.role_id != target.role_id:
        role = get_or_404(db, Role, body.role_id)
        accounts.require_assign(db, user, role)
        changes["role"] = {"from": target.role.name, "to": role.name}
        target.role_id = role.id
    if body.is_active is not None:
        if target.id == user.id and not body.is_active:
            raise HTTPException(409, "You cannot deactivate your own account")
        changes["is_active"] = body.is_active
        target.is_active = body.is_active
    if "department_id" in body.model_fields_set:
        if body.department_id:
            get_or_404(db, Department, body.department_id)
        target.department_id = changes["department_id"] = body.department_id or None
    if body.languages is not None:
        target.languages = changes["languages"] = sorted(set(body.languages))
    if body.skills is not None:
        target.skills = changes["skills"] = list(dict.fromkeys(x.strip().lower()[:40] for x in body.skills if x.strip()))
    audit(db, user, "user.update", "user", target.id, changes)
    if "role" in changes or changes.get("is_active") is False:  # rights changed or account switched off: sign in again
        n = sessions.revoke_user(db, target.id, user, "deactivated" if changes.get("is_active") is False else "role_changed")
        audit(db, user, "session.revoke_all", "user", target.id, {"count": n, "reason": "deactivated" if changes.get("is_active") is False else "role_changed"})
    db.commit()
    db.refresh(target)
    return user_out(target)


class ResetIn(BaseModel):
    acting_password: str = Field(default="", max_length=200)


@router.post("/users/{user_id}/reset-password")
def reset_password(user_id: str, body: ResetIn, user: User = Depends(require("users.manage")), db: Session = Depends(get_db)):
    """A random one-time password, shown once. The person must choose their own when they next sign in."""
    target = get_or_404(db, User, user_id)
    if target.id == user.id:
        raise HTTPException(403, "Change your own password from My Account")
    accounts.require_manage(db, user, target)
    accounts.confirm_identity(user, body.acting_password)
    temporary = accounts.apply_reset(target)
    sessions.clear_account(db, target.email)
    n = sessions.revoke_user(db, target.id, user, "password_reset")
    audit(db, user, "user.password_reset", "user", target.id, {"email": target.email, "must_change": True})
    audit(db, user, "session.revoke_all", "user", target.id, {"count": n, "reason": "password_reset"})
    db.commit()
    return {"temporary_password": temporary, "must_change": True}


class PasswordChangeIn(BaseModel):
    current_password: str = Field(max_length=200)
    new_password: str = Field(max_length=200)


@router.post("/auth/me/password")
def change_own_password(body: PasswordChangeIn, request: Request, response: Response, user: User = Depends(current_user), db: Session = Depends(get_db)):
    accounts.confirm_identity(user, body.current_password)
    problem = password_problem(body.new_password)
    if problem:
        raise HTTPException(422, problem)
    if body.new_password == body.current_password:
        raise HTTPException(422, "Choose a password that is different from the current one")
    user.password_hash, user.must_change_password = hash_password(body.new_password), False
    n = sessions.revoke_user(db, user.id, user, "password_changed")  # every session, this one included; a new one follows
    sess, access, refresh = sessions.create_session(db, user, client_ip(request), _agent(request), mfa_verified=bool(user.mfa_enabled))
    audit(db, user, "auth.password_changed", "user", user.id)
    audit(db, user, "session.revoke_all", "user", user.id, {"count": n, "reason": "password_changed"})
    audit(db, user, "session.login", "session", sess.id, {"after": "password_change"}, ip=client_ip(request))
    db.commit()
    set_refresh_cookie(response, refresh, db)
    return {"access_token": access, "token_type": "bearer", "expires_in": get_settings().jwt_ttl_minutes * 60}


@router.get("/users/{user_id}/sessions")
def user_sessions(user_id: str, user: User = Depends(require("users.manage")), db: Session = Depends(get_db)):
    target = get_or_404(db, User, user_id)
    accounts.require_manage(db, user, target)
    return {"items": [sessions.session_out(x) for x in sessions.active_sessions(db, target.id)]}


@router.post("/users/{user_id}/sessions/revoke")
def revoke_user_sessions(user_id: str, request: Request, user: User = Depends(require("users.manage")), db: Session = Depends(get_db)):
    """Forced sign-out of every device of one person (a lost phone, a suspected misuse)."""
    target = get_or_404(db, User, user_id)
    accounts.require_manage(db, user, target)
    n = sessions.revoke_user(db, target.id, user, "admin_forced_logout")
    audit(db, user, "session.revoke_all", "user", target.id, {"count": n, "reason": "admin_forced_logout"}, ip=client_ip(request))
    db.commit()
    return {"revoked": n}
