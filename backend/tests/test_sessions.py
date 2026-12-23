"""Server-side sessions (SEC-02), persistent sign-in throttling (SEC-03) and one-time websocket tickets (SEC-04)."""
from datetime import datetime, timedelta, timezone

import jwt
import pytest

from tests.test_api import API, admin, client, fresh_login_limit, make_user  # noqa: F401

ADMIN_PASSWORD = "Test-Admin-2026"
AGENT_PASSWORD = "Agent-Pass-2026"


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def login(client, email, password=AGENT_PASSWORD, agent="pytest-browser/1.0"):
    from app.api.routes.auth_users import _login_limiter
    _login_limiter._events.clear()
    return client.post(f"{API}/auth/login", json={"email": email, "password": password}, headers={"User-Agent": agent})


def signed_in(client, email):
    """(access token, refresh token) of a new sign-in."""
    r = login(client, email)
    assert r.status_code == 200, r.text
    assert "refresh" not in r.text  # the refresh token is never in the JSON body, only in the httpOnly cookie
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie and "path=/api/v1/auth" in cookie
    refresh = r.cookies.get("micei_refresh")
    assert refresh
    client.cookies.clear()
    return r.json()["access_token"], refresh


def refresh_with(client, token):
    """What the browser does: send the refresh cookie to /auth/refresh (set by hand because the test host has no domain suffix)."""
    client.cookies.clear()
    r = client.post(f"{API}/auth/refresh", headers={"Cookie": f"micei_refresh={token}"} if token else {})
    client.cookies.clear()
    return r


def sid_of(token):
    return jwt.decode(token, options={"verify_signature": False})["sid"]


def me(client, token):
    return client.get(f"{API}/auth/me", headers=bearer(token)).status_code


def new_agent(client, admin, email):  # noqa: F811
    make_user(client, admin, "Contact Centre Agent", email)
    return email


def actions(entity_id=None):
    from app.db.models import AuditLog
    from app.db.session import SessionLocal
    with SessionLocal() as db:
        rows = db.query(AuditLog).all()
        return [(r.action, r.entity_id, r.detail) for r in rows if entity_id is None or r.entity_id == entity_id]


# ---------------------------------------------------------------- sign-out
def test_logout_revokes_the_session_and_its_refresh_token(client, admin):  # noqa: F811
    email = new_agent(client, admin, "out@sess.test")
    token, refresh = signed_in(client, email)
    assert me(client, token) == 200
    r = client.post(f"{API}/auth/logout", headers=bearer(token))
    assert r.status_code == 200
    assert me(client, token) == 401  # the old token is dead at once, though it has not expired
    assert refresh_with(client, refresh).status_code == 401
    assert ("session.logout", sid_of(token), {}) in actions(sid_of(token))
    assert any(a == "session.login" for a, _, _ in actions(sid_of(token)))


def test_logout_all_ends_every_device_of_the_person_only(client, admin):  # noqa: F811
    email = new_agent(client, admin, "all@sess.test")
    other = new_agent(client, admin, "all-other@sess.test")
    a, _ = signed_in(client, email)
    b, _ = signed_in(client, email)
    c, _ = signed_in(client, other)
    assert client.post(f"{API}/auth/logout-all", headers=bearer(a)).json()["revoked"] == 3  # the two above and the one make_user signed in with
    assert me(client, a) == 401 and me(client, b) == 401
    assert me(client, c) == 200  # somebody else is untouched


def test_my_sessions_list_marks_this_device_and_ends_one_of_mine_only(client, admin):  # noqa: F811
    email = new_agent(client, admin, "list@sess.test")
    other = new_agent(client, admin, "list-other@sess.test")
    phone, _ = signed_in(client, email)
    laptop = login(client, email, agent="Mozilla/5.0 (Windows NT 10.0) Chrome/120").json()["access_token"]
    stranger, _ = signed_in(client, other)
    items = client.get(f"{API}/auth/sessions", headers=bearer(laptop)).json()["items"]
    assert len(items) == 3 and [i["id"] for i in items if i["current"]] == [sid_of(laptop)]  # plus the sign-in make_user did
    assert any("Chrome" in i["user_agent"] for i in items) and all("refresh" not in str(i) for i in items)
    # another person's session answers 404, and nothing happens to it
    assert client.delete(f"{API}/auth/sessions/{sid_of(stranger)}", headers=bearer(laptop)).status_code == 404
    assert me(client, stranger) == 200
    assert client.delete(f"{API}/auth/sessions/{sid_of(phone)}", headers=bearer(laptop)).status_code == 200
    assert me(client, phone) == 401 and me(client, laptop) == 200
    assert any(a == "session.revoke" for a, _, _ in actions(sid_of(phone)))


# ---------------------------------------------------------------- automatic revocation
def test_an_administrator_can_see_and_force_sign_out(client, admin):  # noqa: F811
    email = new_agent(client, admin, "forced@sess.test")
    token, refresh = signed_in(client, email)
    uid = client.get(f"{API}/auth/me", headers=bearer(token)).json()["id"]
    listed = client.get(f"{API}/users/{uid}/sessions", headers=admin).json()["items"]
    assert sid_of(token) in [i["id"] for i in listed] and len(listed) == 2  # this one and the sign-in make_user did
    assert client.get(f"{API}/users/{uid}/sessions", headers=bearer(token)).status_code == 403  # an agent cannot
    assert client.post(f"{API}/users/{uid}/sessions/revoke", headers=bearer(token)).status_code == 403
    assert me(client, token) == 200
    assert client.post(f"{API}/users/{uid}/sessions/revoke", headers=admin).json()["revoked"] == 2
    assert me(client, token) == 401 and refresh_with(client, refresh).status_code == 401
    assert any(a == "session.revoke_all" and d.get("reason") == "admin_forced_logout" for a, _, d in actions(uid))
    assert login(client, email).status_code == 200  # the account itself still works


def test_deactivation_password_reset_and_role_change_end_sessions(client, admin):  # noqa: F811
    roles = {r["name"]: r["id"] for r in client.get(f"{API}/roles", headers=admin).json()["items"]}
    for kind, email in (("deactivate", "d1@sess.test"), ("reset", "d2@sess.test"), ("role", "d3@sess.test")):
        new_agent(client, admin, email)
        token, refresh = signed_in(client, email)
        uid = client.get(f"{API}/auth/me", headers=bearer(token)).json()["id"]
        if kind == "deactivate":
            r = client.patch(f"{API}/users/{uid}", headers=admin, json={"is_active": False, "acting_password": ADMIN_PASSWORD})
        elif kind == "reset":
            r = client.post(f"{API}/users/{uid}/reset-password", headers=admin, json={"acting_password": ADMIN_PASSWORD})
        else:
            r = client.patch(f"{API}/users/{uid}", headers=admin, json={"role_id": roles["Finance Manager"], "acting_password": ADMIN_PASSWORD})
        assert r.status_code == 200, r.text
        assert me(client, token) == 401, kind
        assert refresh_with(client, refresh).status_code == 401, kind
        assert any(a == "session.revoke_all" for a, _, _ in actions(uid)), kind
    # reactivating does not bring an old session back
    client.patch(f"{API}/users/{uid}", headers=admin, json={"is_active": True, "acting_password": ADMIN_PASSWORD})
    assert me(client, token) == 401


def test_password_change_ends_all_other_sessions_and_issues_a_working_one(client, admin):  # noqa: F811
    email = new_agent(client, admin, "pw@sess.test")
    here, here_refresh = signed_in(client, email)
    elsewhere, _ = signed_in(client, email)
    r = client.post(f"{API}/auth/me/password", headers=bearer(here), json={"current_password": AGENT_PASSWORD, "new_password": "Another-Pass-2031"})
    assert r.status_code == 200
    assert me(client, here) == 401 and me(client, elsewhere) == 401
    assert refresh_with(client, here_refresh).status_code == 401
    assert me(client, r.json()["access_token"]) == 200
    assert r.cookies.get("micei_refresh")


def test_changing_the_permissions_of_a_role_ends_the_sessions_of_everyone_holding_it(client, admin):  # noqa: F811
    from app.db.models import Role, User
    from app.db.session import SessionLocal
    from app.services import sessions
    new_agent(client, admin, "roleperm@sess.test")
    token, _ = signed_in(client, "roleperm@sess.test")
    bystander, _ = signed_in(client, new_agent(client, admin, "bystander@sess.test"))
    with SessionLocal() as db:
        role_id = db.query(User).filter_by(email="roleperm@sess.test").one().role_id
        assert sessions.revoke_role(db, role_id, None, "role_permissions_changed") >= 2  # the agent role has both people
        db.commit()
    assert me(client, token) == 401 and me(client, bystander) == 401
    with SessionLocal() as db:
        assert db.get(Role, role_id) is not None


def test_enabling_two_step_sign_in_keeps_this_device_and_ends_the_others(client, admin):  # noqa: F811
    from app.core.automation import totp_code
    email = new_agent(client, admin, "mfa@sess.test")
    here, _ = signed_in(client, email)
    elsewhere, _ = signed_in(client, email)
    secret = client.post(f"{API}/auth/mfa/setup", headers=bearer(here)).json()["secret"]
    assert client.post(f"{API}/auth/mfa/enable", headers=bearer(here), json={"code": totp_code(secret)}).status_code == 200
    assert me(client, here) == 200 and me(client, elsewhere) == 401
    r = client.post(f"{API}/auth/login", json={"email": email, "password": AGENT_PASSWORD, "otp": totp_code(secret)})
    assert r.status_code == 200
    items = client.get(f"{API}/auth/sessions", headers=bearer(r.json()["access_token"])).json()["items"]
    assert any(i["mfa_verified"] for i in items)


# ---------------------------------------------------------------- lifetimes
def test_an_expired_access_token_is_refused_but_the_session_can_renew_it(client, admin):  # noqa: F811
    from app.core.config import get_settings
    email = new_agent(client, admin, "expiry@sess.test")
    token, refresh = signed_in(client, email)
    now = datetime.now(timezone.utc)
    claims = jwt.decode(token, options={"verify_signature": False})
    stale = jwt.encode({**claims, "iat": now - timedelta(minutes=20), "exp": now - timedelta(minutes=5)}, get_settings().jwt_secret, algorithm="HS256")
    assert me(client, stale) == 401
    assert get_settings().jwt_ttl_minutes == 15 and (claims["exp"] - claims["iat"]) == 15 * 60
    renewed = refresh_with(client, refresh)
    assert renewed.status_code == 200 and me(client, renewed.json()["access_token"]) == 200


def test_idle_and_absolute_limits_end_a_session(client, admin):  # noqa: F811
    from app.core.security import utcnow
    from app.db.models import AuthSession
    from app.db.session import SessionLocal
    email = new_agent(client, admin, "idle@sess.test")
    idle, idle_refresh = signed_in(client, email)
    old, _ = signed_in(client, email)
    with SessionLocal() as db:
        db.get(AuthSession, sid_of(idle)).last_seen_at = utcnow() - timedelta(minutes=31)  # default idle timeout is 30 minutes
        db.get(AuthSession, sid_of(old)).expires_at = utcnow() - timedelta(seconds=1)      # default absolute life is 8 hours
        db.commit()
    assert me(client, idle) == 401 and me(client, old) == 401
    assert refresh_with(client, idle_refresh).status_code == 401  # a refresh does not revive an idle session
    # inside the limit the session works, and activity is recorded at most once a minute
    live, _ = signed_in(client, email)
    with SessionLocal() as db:
        row = db.get(AuthSession, sid_of(live))
        first, life = row.last_seen_at, row.expires_at - row.created_at
    assert life == timedelta(hours=8)
    for _ in range(3):
        assert me(client, live) == 200
    with SessionLocal() as db:
        assert db.get(AuthSession, sid_of(live)).last_seen_at == first
        db.get(AuthSession, sid_of(live)).last_seen_at = utcnow() - timedelta(minutes=29)
        db.commit()
    assert me(client, live) == 200  # 29 idle minutes is still fine, and it is touched now
    with SessionLocal() as db:
        assert db.get(AuthSession, sid_of(live)).last_seen_at > utcnow() - timedelta(seconds=30)


def test_the_hospital_can_set_the_lifetimes_and_bad_values_are_refused(client, admin):  # noqa: F811
    from app.db.models import AuthSession
    from app.db.session import SessionLocal
    email = new_agent(client, admin, "policy@sess.test")
    for bad in ({"absolute_hours": 0, "idle_minutes": 30}, {"absolute_hours": 8, "idle_minutes": 2}, {"absolute_hours": 1, "idle_minutes": 90},
                {"absolute_hours": 8}, "8h"):
        assert client.put(f"{API}/settings/session_policy", headers=admin, json={"value": bad}).status_code == 422, bad
    assert client.put(f"{API}/settings/session_policy", headers=admin, json={"value": {"absolute_hours": 4, "idle_minutes": 10}}).status_code == 200
    try:
        token, _ = signed_in(client, email)
        with SessionLocal() as db:
            s = db.get(AuthSession, sid_of(token))
            assert s.expires_at - s.created_at == timedelta(hours=4)
    finally:
        client.put(f"{API}/settings/session_policy", headers=admin, json={"value": {"absolute_hours": 8, "idle_minutes": 30}})


# ---------------------------------------------------------------- refresh rotation
def test_refresh_token_rotates_and_reuse_of_an_old_one_ends_the_session(client, admin):  # noqa: F811
    from app.core.security import utcnow
    from app.db.models import AuthSession
    from app.db.session import SessionLocal
    email = new_agent(client, admin, "rotate@sess.test")
    access, r1 = signed_in(client, email)
    second = refresh_with(client, r1)
    assert second.status_code == 200
    r2 = second.cookies.get("micei_refresh")
    assert r2 and r2 != r1
    assert me(client, second.json()["access_token"]) == 200
    with SessionLocal() as db:
        row = db.get(AuthSession, sid_of(access))
        assert r1 not in (row.refresh_hash, row.prev_refresh_hash) and r2 not in (row.refresh_hash, row.prev_refresh_hash)  # only hashes are stored
        row.refresh_rotated_at = utcnow() - timedelta(seconds=60)  # past the short grace window for two tabs refreshing together
        db.commit()
    stolen = refresh_with(client, r1)  # an attacker (or a stale copy) shows the replaced token
    assert stolen.status_code == 401
    assert me(client, access) == 401 and me(client, second.json()["access_token"]) == 401  # the whole session is gone
    assert refresh_with(client, r2).status_code == 401  # even the legitimate holder's newest token
    assert any(a == "session.refresh_reuse" for a, _, _ in actions(sid_of(access)))
    with SessionLocal() as db:
        assert db.get(AuthSession, sid_of(access)).revoke_reason == "refresh_reuse"


def test_two_tabs_refreshing_together_are_not_mistaken_for_theft(client, admin):  # noqa: F811
    email = new_agent(client, admin, "tabs@sess.test")
    access, r1 = signed_in(client, email)
    assert refresh_with(client, r1).status_code == 200
    again = refresh_with(client, r1)  # the second tab, a moment later, with the token the first tab just replaced
    assert again.status_code == 200 and "micei_refresh" not in again.headers.get("set-cookie", "")
    assert me(client, access) == 200


def test_refresh_without_or_with_a_wrong_cookie_is_refused(client):  # noqa: F811
    assert refresh_with(client, None).status_code == 401
    assert refresh_with(client, "not-a-real-token").status_code == 401


# ---------------------------------------------------------------- websocket tickets (SEC-04)
def ticket_for(client, token):
    r = client.post(f"{API}/auth/ws-ticket", headers=bearer(token))
    assert r.status_code == 200 and r.json()["expires_in"] == 30
    return r.json()["ticket"]


def test_a_websocket_ticket_is_single_use_short_lived_and_needs_a_sign_in(client, admin):  # noqa: F811
    from starlette.websockets import WebSocketDisconnect

    from app.core.security import utcnow
    from app.db.models import WsTicket
    from app.db.session import SessionLocal
    assert client.post(f"{API}/auth/ws-ticket").status_code == 401
    token, _ = signed_in(client, new_agent(client, admin, "ticket@sess.test"))
    ticket = ticket_for(client, token)
    with client.websocket_connect("/ws", subprotocols=["bearer", ticket]) as ws:
        assert ws.accepted_subprotocol == "bearer"
    with pytest.raises(WebSocketDisconnect) as used:  # the same ticket a second time
        with client.websocket_connect("/ws", subprotocols=["bearer", ticket]) as ws:
            ws.receive_text()
    assert used.value.code == 4401
    late = ticket_for(client, token)
    with SessionLocal() as db:
        assert db.query(WsTicket).filter(WsTicket.id == late).count() == 0  # the ticket itself is not stored, only its hash
        for t in db.query(WsTicket).filter(WsTicket.used_at.is_(None)).all():
            t.expires_at = utcnow() - timedelta(seconds=1)
        db.commit()
    with pytest.raises(WebSocketDisconnect) as expired:
        with client.websocket_connect("/ws", subprotocols=["bearer", late]) as ws:
            ws.receive_text()
    assert expired.value.code == 4401


def test_a_revoked_session_cannot_use_a_ticket_and_its_open_socket_closes(client, admin, monkeypatch):  # noqa: F811
    from starlette.websockets import WebSocketDisconnect

    from app.api.routes import conversations
    monkeypatch.setattr(conversations, "WS_RECHECK_SECONDS", 0.2)
    email = new_agent(client, admin, "socket@sess.test")
    token, _ = signed_in(client, email)
    uid = client.get(f"{API}/auth/me", headers=bearer(token)).json()["id"]
    spare = ticket_for(client, token)  # issued while the session was good
    with pytest.raises(WebSocketDisconnect) as closed:
        with client.websocket_connect("/ws", subprotocols=["bearer", ticket_for(client, token)]) as ws:
            assert client.post(f"{API}/users/{uid}/sessions/revoke", headers=admin).status_code == 200
            ws.receive_text()  # blocks until the server notices the revoked session and closes the socket
    assert closed.value.code == 4401
    with pytest.raises(WebSocketDisconnect) as after:  # a ticket obtained earlier is worthless once the session is revoked
        with client.websocket_connect("/ws", subprotocols=["bearer", spare]) as ws:
            ws.receive_text()
    assert after.value.code == 4401
    assert client.post(f"{API}/auth/ws-ticket", headers=bearer(token)).status_code == 401


# ---------------------------------------------------------------- throttling (SEC-03)
def test_lockout_is_stored_in_the_database_and_looks_like_a_wrong_password(client, admin):  # noqa: F811
    from app.api.routes.auth_users import _login_limiter
    from app.db.models import LoginAttempt
    from app.db.session import SessionLocal
    email = new_agent(client, admin, "lock@sess.test")
    for _ in range(5):
        assert login(client, email, "Wrong-Password-1").status_code == 401
    wrong = login(client, email, "Wrong-Password-1")
    right = login(client, email, AGENT_PASSWORD)  # the correct password is refused while locked
    unknown = login(client, "ghost-account@sess.test", "Wrong-Password-1")
    assert wrong.status_code == right.status_code == unknown.status_code == 401
    assert wrong.json() == right.json() == unknown.json() == {"detail": "Invalid email or password"}
    assert any(a == "auth.login_blocked" for a, _, _ in actions())  # the audit trail still records it
    # persistence: nothing is held in this process. A new database session (a restarted or second process) sees the same lock.
    _login_limiter._events.clear()
    with SessionLocal() as other_process:
        assert other_process.query(LoginAttempt).filter_by(kind="account").count() >= 5
    assert login(client, email, AGENT_PASSWORD).status_code == 401
    # an address that does not exist is limited in just the same way, so the limit proves nothing about accounts
    for _ in range(5):
        login(client, "ghost-two@sess.test", "Wrong-Password-1")
    assert login(client, "ghost-two@sess.test", AGENT_PASSWORD).status_code == 401
    # after the window the account works again
    with SessionLocal() as db:
        for row in db.query(LoginAttempt).all():
            row.created_at = row.created_at - timedelta(minutes=20)
        db.commit()
    assert login(client, email, AGENT_PASSWORD).status_code == 200


def test_the_address_limit_is_stored_in_the_database_too(client, admin):  # noqa: F811
    from app.db.models import LoginAttempt
    from app.db.session import SessionLocal
    from app.services import sessions
    from app.api.routes.auth_users import _login_limiter
    _login_limiter._events.clear()  # the per-address counters
    codes = [client.post(f"{API}/auth/login", json={"email": f"n{i}@sess.test", "password": "Whatever-123"}).status_code for i in range(12)]
    assert codes[:10] == [401] * 10 and codes[10:] == [429, 429]
    with SessionLocal() as other_process:
        assert sessions.ip_blocked(other_process, "testclient")
        assert other_process.query(LoginAttempt).filter_by(kind="ip").count() >= 10
        assert "testclient" not in str([(r.kind, r.key) for r in other_process.query(LoginAttempt).all()])  # only hashes are kept
    assert client.post(f"{API}/auth/login", json={"email": "agent@sess.test", "password": AGENT_PASSWORD}).status_code == 429
    _login_limiter._events.clear()


# ---------------------------------------------------------------- two processes
def test_two_database_sessions_agree_about_a_revocation(client, admin):  # noqa: F811
    from app.db.models import User
    from app.db.session import SessionLocal
    from app.services import sessions
    email = new_agent(client, admin, "twoproc@sess.test")
    token, _ = signed_in(client, email)
    with SessionLocal() as api_process, SessionLocal() as worker:
        assert sessions.authenticate(api_process, token) and sessions.authenticate(worker, token)
        user = api_process.query(User).filter_by(email=email).one()
        sessions.revoke_user(api_process, user.id, None, "test")
        api_process.commit()
        assert sessions.authenticate(worker, token) is None  # the other process sees it on its next request
    newer, _ = signed_in(client, email)
    with SessionLocal() as a, SessionLocal() as b:
        sess = sessions.authenticate(a, newer)[1]
        sessions.revoke(a, sess, None, "test")
        a.commit()
        assert sessions.authenticate(b, newer) is None
