"""Authentication and authorisation dependencies. Permissions are enforced here, on the server, for every route."""
from fastapi import Depends, HTTPException, Query, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import has_permission
from app.db.models import User
from app.db.session import get_db
from app.services import sessions

bearer = HTTPBearer(auto_error=False)


def user_from_token(db: Session, token: str | None) -> User | None:
    """The user behind an access token whose session is still valid in the database, else None."""
    found = sessions.authenticate(db, token)
    return found[0] if found else None


CHANGE_FIRST_OK = ("/api/v1/auth/me", "/api/v1/auth/me/password", "/api/v1/auth/logout")


def patient_scope(user):
    import os
    from app.core import pilot
    if not pilot.controlled():
        return "demo"
    role = user.role.name
    if user.id in {x.strip() for x in os.getenv("PILOT_AGGREGATE_ONLY_USERS", "").split(",")}:
        return "aggregate"
    if role == "Contact Centre Agent":
        return "assigned"
    if role == "Contact Centre Supervisor" and user.department_id:
        return "department"
    if role == "Super Administrator" and (os.getenv("PILOT_BREAK_GLASS_USER") == user.id or get_settings().app_mode == "sandbox"):  # sandbox rehearsals only, never production
        return "all"
    return "aggregate"


def visible_threads(user):
    from app.db.models import Conversation
    scope = patient_scope(user)
    if scope == "assigned":
        return Conversation.assigned_user_id == user.id
    if scope == "department":
        return Conversation.department_id == user.department_id
    return scope in ("demo", "all")


def enforce_scope(db, request, user):
    from sqlalchemy import select
    from app.db.models import Conversation, Message, MessageMedia
    scope = patient_scope(user)
    if scope in ("demo", "all"):
        return
    path = request.url.path.removeprefix("/api/v1")
    if path.startswith("/auth/") or path == "/analytics/dashboard":
        return
    if path == "/delivery-reconciliation" or path.startswith("/delivery-reconciliation/"):
        if user.role.name in ("Super Administrator", "IT Administrator"):
            return
    if scope != "aggregate":
        if path in ("/conversations", "/staff", "/departments", "/saved-replies") and request.method == "GET":
            return
        params = request.path_params
        thread = params.get("conv_id")
        if thread and path in {f"/conversations/{thread}{suffix}" for suffix in
                               ("", "/assist", "/assist/draft", "/messages", "/read", "/resolve", "/takeover", "/template-send", "/template-check", "/whatsapp-window", "/template-options")}:
            if db.scalar(select(Conversation.id).where(Conversation.id == thread, visible_threads(user))):
                return
        media = params.get("media_id")
        if media and path == f"/media/{media}" and request.method == "GET":
            if db.scalar(select(Conversation.id).join(Message, Message.conversation_id == Conversation.id)
                         .join(MessageMedia, MessageMedia.message_id == Message.id)
                         .where(MessageMedia.id == media, visible_threads(user))):
                return
    raise HTTPException(403, "Outside the authorized pilot scope")


def current_user(request: Request, creds: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)) -> User:
    found = sessions.authenticate(db, creds.credentials if creds else None)
    if found is None:
        raise HTTPException(401, "Not authenticated")
    user = found[0]
    enforce_scope(db, request, user)
    request.state.session_id = found[1].id
    if user.must_change_password and request.url.path not in CHANGE_FIRST_OK:
        raise HTTPException(403, "password_change_required")
    return user


def require(*permissions: str):
    """Allow the request when the user's role holds at least one of the given permissions."""
    def dependency(user: User = Depends(current_user)) -> User:
        granted = user.role.permissions or []
        if not any(has_permission(granted, p) for p in permissions):
            raise HTTPException(403, "You do not have permission to perform this action")
        return user
    return dependency


class Page:
    def __init__(self, limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0)):
        self.limit, self.offset = limit, offset


def client_ip(request: Request) -> str:
    return request.client.host if request.client else ""


def get_or_404(db: Session, model, obj_id: str):
    obj = db.get(model, obj_id)
    if obj is None:
        raise HTTPException(404, f"{model.__name__} not found")
    return obj
