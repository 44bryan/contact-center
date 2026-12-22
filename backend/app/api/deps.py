"""Authentication and authorisation dependencies. Permissions are enforced here, on the server, for every route."""
from fastapi import Depends, HTTPException, Query, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import decode_token, has_permission, session_mark
from app.db.models import User
from app.db.session import get_db

bearer = HTTPBearer(auto_error=False)


def user_from_token(db: Session, token: str | None) -> User | None:
    claims = decode_token(token, get_settings().jwt_secret) if token else None
    user = db.get(User, claims[0]) if claims else None
    return user if user and user.is_active and claims[1] == session_mark(user.password_hash) else None


CHANGE_FIRST_OK = ("/api/v1/auth/me", "/api/v1/auth/me/password")


def current_user(request: Request, creds: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)) -> User:
    user = user_from_token(db, creds.credentials if creds else None)
    if user is None:
        raise HTTPException(401, "Not authenticated")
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
