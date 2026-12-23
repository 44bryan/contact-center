"""Who may create and manage which accounts. Every rule is checked through the API, as a direct caller would."""
from sqlalchemy import select

from tests.test_api import API, admin, client, make_user  # noqa: F401  (also sets the test environment)

ADMIN_PW = "Test-Admin-2026"
AGENT_PW = "Agent-Pass-2026"


def roles(client, headers):  # noqa: F811
    return {r["name"]: r for r in client.get(f"{API}/roles", headers=headers).json()["items"]}


def new_user(client, headers, role, email, status=200):  # noqa: F811
    r = client.post(f"{API}/users", headers=headers, json={"email": email, "full_name": "Test Person", "password": AGENT_PW,
                                                           "role_id": roles(client, headers)[role]["id"]})
    assert r.status_code == status, (role, r.text)
    return r.json()


def test_it_administrator_creates_only_delegated_accounts(client, admin):  # noqa: F811
    it = make_user(client, admin, "IT Administrator", "it.a@auth.test")
    assert new_user(client, it, "Contact Centre Agent", "agent.a@auth.test")["role"] == "Contact Centre Agent"
    for role in ("Super Administrator", "IT Administrator", "Contact Centre Manager", "Contact Centre Supervisor",
                 "AI Administrator", "Auditor", "Finance Manager"):
        new_user(client, it, role, f"no.{role[:6].replace(' ', '')}@auth.test", status=403)


def test_roles_belong_to_super_administrators(client, admin):  # noqa: F811
    it = make_user(client, admin, "IT Administrator", "it.b@auth.test")
    body = {"name": "Wide", "permissions": ["conversations.view"], "acting_password": "x"}
    assert client.post(f"{API}/roles", headers=it, json=body).status_code == 403
    assert client.post(f"{API}/roles", headers=admin, json={**body, "acting_password": "wrong"}).status_code == 403
    assert client.post(f"{API}/roles", headers=admin, json={**body, "acting_password": ADMIN_PW}).status_code == 200
    listed = roles(client, it)
    assert listed["Wide"]["assignable"] is False and listed["Contact Centre Agent"]["assignable"] is True
    assert listed["Super Administrator"]["assignable"] is False
    new_user(client, it, "Wide", "wide@auth.test", status=403)  # not delegated


def test_an_elevated_custom_role_can_never_be_delegated(client, admin):  # noqa: F811
    it = make_user(client, admin, "IT Administrator", "it.c@auth.test")
    client.post(f"{API}/roles", headers=admin, json={"name": "Elevated", "permissions": ["users.manage"], "acting_password": ADMIN_PW})
    assert client.put(f"{API}/settings/delegated_roles", headers=it, json={"value": ["Contact Centre Agent", "Elevated"]}).status_code == 403
    r = client.put(f"{API}/settings/delegated_roles", headers=admin, json={"value": ["Contact Centre Agent", "Elevated"]})
    assert r.status_code == 422 and "cannot be delegated" in r.json()["detail"]
    assert client.put(f"{API}/settings/delegated_roles", headers=admin, json={"value": ["Nonexistent"]}).status_code == 422
    new_user(client, it, "Elevated", "elev@auth.test", status=403)


def test_a_super_administrator_can_widen_the_delegation(client, admin):  # noqa: F811
    it = make_user(client, admin, "IT Administrator", "it.d@auth.test")
    new_user(client, it, "Appointment Officer", "officer.d@auth.test", status=403)
    assert client.put(f"{API}/settings/delegated_roles", headers=admin, json={"value": ["Contact Centre Agent", "Appointment Officer"]}).status_code == 200
    try:
        new_user(client, it, "Appointment Officer", "officer.d2@auth.test")
    finally:
        client.put(f"{API}/settings/delegated_roles", headers=admin, json={"value": ["Contact Centre Agent"]})


def test_it_administrator_cannot_touch_higher_accounts(client, admin):  # noqa: F811
    it = make_user(client, admin, "IT Administrator", "it.e@auth.test")
    other_it = make_user(client, admin, "IT Administrator", "it.f@auth.test")
    manager = make_user(client, admin, "Contact Centre Manager", "mgr.e@auth.test")
    ids = {e: client.get(f"{API}/auth/me", headers=h).json()["id"] for e, h in
           (("it", other_it), ("mgr", manager), ("me", it))}
    super_id = next(u["id"] for u in client.get(f"{API}/users?limit=200", headers=admin).json()["items"] if u["email"] == "admin@test.local")
    for target in (super_id, ids["it"], ids["mgr"], ids["me"]):
        for call in (lambda t: client.patch(f"{API}/users/{t}", headers=it, json={"full_name": "Renamed Person"}) if t != ids["me"] else None,
                     lambda t: client.post(f"{API}/users/{t}/reset-password", headers=it, json={"acting_password": AGENT_PW}),
                     lambda t: client.patch(f"{API}/users/{t}", headers=it, json={"is_active": False, "acting_password": AGENT_PW})):
            r = call(target)
            if r is not None:
                assert r.status_code == 403, (target, r.status_code, r.text)
    assert client.get(f"{API}/auth/me", headers=manager).status_code == 200  # nothing happened to them
    flags = {u["email"]: u["can_manage"] for u in client.get(f"{API}/users?limit=200", headers=it).json()["items"]}
    assert flags["admin@test.local"] is False and flags["mgr.e@auth.test"] is False and flags["it.e@auth.test"] is False


def test_it_administrator_can_manage_an_agent_with_confirmation(client, admin):  # noqa: F811
    it = make_user(client, admin, "IT Administrator", "it.g@auth.test")
    agent = new_user(client, it, "Contact Centre Agent", "agent.g@auth.test")
    url = f"{API}/users/{agent['id']}"
    assert client.patch(url, headers=it, json={"languages": ["fr"]}).status_code == 200  # routing needs no confirmation
    assert client.patch(url, headers=it, json={"is_active": False}).status_code == 403  # no password
    assert client.patch(url, headers=it, json={"is_active": False, "acting_password": "wrong"}).status_code == 403
    assert client.patch(url, headers=it, json={"is_active": False, "acting_password": AGENT_PW}).status_code == 200
    token = client.post(f"{API}/auth/login", json={"email": "agent.g@auth.test", "password": AGENT_PW})
    assert token.status_code == 401  # deactivated
    assert client.patch(url, headers=it, json={"is_active": True, "acting_password": AGENT_PW}).status_code == 200
    manager_role = roles(client, it)["Contact Centre Manager"]["id"]
    assert client.patch(url, headers=it, json={"role_id": manager_role, "acting_password": AGENT_PW}).status_code == 403


def test_nobody_changes_their_own_role_or_status(client, admin):  # noqa: F811
    it = make_user(client, admin, "IT Administrator", "it.h@auth.test")
    me = client.get(f"{API}/auth/me", headers=it).json()["id"]
    agent_role = roles(client, it)["Contact Centre Agent"]["id"]
    assert client.patch(f"{API}/users/{me}", headers=it, json={"role_id": agent_role, "acting_password": AGENT_PW}).status_code == 403
    assert client.patch(f"{API}/users/{me}", headers=it, json={"is_active": False, "acting_password": AGENT_PW}).status_code == 403
    assert client.post(f"{API}/users/{me}/reset-password", headers=it, json={"acting_password": AGENT_PW}).status_code == 403
    admin_id = client.get(f"{API}/auth/me", headers=admin).json()["id"]
    assert client.patch(f"{API}/users/{admin_id}", headers=admin, json={"role_id": agent_role, "acting_password": ADMIN_PW}).status_code == 403


def test_a_password_cannot_be_set_through_the_update_call(client, admin):  # noqa: F811
    agent = make_user(client, admin, "Contact Centre Agent", "agent.i@auth.test")
    uid = client.get(f"{API}/auth/me", headers=agent).json()["id"]
    assert client.patch(f"{API}/users/{uid}", headers=admin, json={"password": "Changed-Pass-2026"}).status_code == 422


def test_wrong_confirmation_passwords_are_limited(client, admin):  # noqa: F811
    from app.services.accounts import _confirm_limiter

    it = make_user(client, admin, "IT Administrator", "it.j@auth.test")
    agent = new_user(client, it, "Contact Centre Agent", "agent.j@auth.test")
    _confirm_limiter._events.clear()
    codes = [client.post(f"{API}/users/{agent['id']}/reset-password", headers=it, json={"acting_password": f"guess{i}"}).status_code for i in range(8)]
    assert codes[:5] == [403] * 5 and 429 in codes[5:]
    assert client.post(f"{API}/users/{agent['id']}/reset-password", headers=it, json={"acting_password": AGENT_PW}).status_code == 429
    _confirm_limiter._events.clear()


def test_reset_gives_a_one_time_password_that_must_be_replaced(client, admin):  # noqa: F811
    from app.api.routes.auth_users import _login_limiter

    it = make_user(client, admin, "IT Administrator", "it.k@auth.test")
    agent = new_user(client, it, "Contact Centre Agent", "agent.k@auth.test")
    _login_limiter._events.clear()
    old = {"Authorization": "Bearer " + client.post(f"{API}/auth/login", json={"email": "agent.k@auth.test", "password": AGENT_PW}).json()["access_token"]}
    reset = client.post(f"{API}/users/{agent['id']}/reset-password", headers=it, json={"acting_password": AGENT_PW})
    assert reset.status_code == 200 and reset.json()["must_change"] is True
    temp = reset.json()["temporary_password"]
    assert temp != AGENT_PW and len(temp) >= 14
    assert client.get(f"{API}/auth/me", headers=old).status_code == 401  # the earlier session ended
    assert client.post(f"{API}/auth/login", json={"email": "agent.k@auth.test", "password": AGENT_PW}).status_code == 401
    fresh = {"Authorization": "Bearer " + client.post(f"{API}/auth/login", json={"email": "agent.k@auth.test", "password": temp}).json()["access_token"]}
    me = client.get(f"{API}/auth/me", headers=fresh)
    assert me.status_code == 200 and me.json()["must_change_password"] is True
    for path in ("/conversations", "/contacts", "/notifications", "/appointments"):
        r = client.get(f"{API}{path}", headers=fresh)
        assert r.status_code == 403 and r.json()["detail"] == "password_change_required", path
    assert client.post(f"{API}/auth/me/password", headers=fresh, json={"current_password": temp, "new_password": temp}).status_code in (422,)
    assert client.post(f"{API}/auth/me/password", headers=fresh, json={"current_password": "wrong", "new_password": "Brand-New-Pass-77"}).status_code == 403
    done = client.post(f"{API}/auth/me/password", headers=fresh, json={"current_password": temp, "new_password": "Brand-New-Pass-77"})
    assert done.status_code == 200
    after = {"Authorization": "Bearer " + done.json()["access_token"]}
    assert client.get(f"{API}/conversations", headers=after).status_code == 200
    assert client.get(f"{API}/auth/me", headers=fresh).status_code == 401  # the temporary session ended too
    assert client.post(f"{API}/auth/login", json={"email": "agent.k@auth.test", "password": temp}).status_code == 401


def test_every_account_action_is_audited_without_passwords(client, admin):  # noqa: F811
    from app.db.models import AuditLog
    from app.db.session import SessionLocal

    it = make_user(client, admin, "IT Administrator", "it.l@auth.test")
    agent = new_user(client, it, "Contact Centre Agent", "agent.l@auth.test")
    client.patch(f"{API}/users/{agent['id']}", headers=it, json={"is_active": False, "acting_password": AGENT_PW})
    client.post(f"{API}/users/{agent['id']}/reset-password", headers=it, json={"acting_password": AGENT_PW})
    client.post(f"{API}/roles", headers=admin, json={"name": "Audited", "permissions": ["conversations.view"], "acting_password": ADMIN_PW})
    with SessionLocal() as db:
        rows = db.scalars(select(AuditLog).where(AuditLog.actor.in_(("it.l@auth.test", "admin@test.local")))).all()
        actions = {(a.actor, a.action) for a in rows}
        assert ("it.l@auth.test", "user.create") in actions and ("it.l@auth.test", "user.update") in actions
        assert ("it.l@auth.test", "user.password_reset") in actions and ("admin@test.local", "role.create") in actions
        blob = " ".join(str(a.detail) for a in rows)
        assert AGENT_PW not in blob and ADMIN_PW not in blob and "temporary" not in blob


def test_only_people_with_user_management_reach_these_calls(client, admin):  # noqa: F811
    agent = make_user(client, admin, "Contact Centre Agent", "agent.m@auth.test")
    uid = client.get(f"{API}/auth/me", headers=agent).json()["id"]
    assert client.get(f"{API}/users", headers=agent).status_code == 403
    assert client.get(f"{API}/roles", headers=agent).status_code == 403
    assert client.post(f"{API}/users/{uid}/reset-password", headers=agent, json={"acting_password": AGENT_PW}).status_code == 403
    assert client.put(f"{API}/settings/delegated_roles", headers=agent, json={"value": []}).status_code == 403
