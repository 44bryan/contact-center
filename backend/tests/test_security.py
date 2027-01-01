"""Two-step secret encryption, the migration that protects existing enrolments, and session ending."""
import base64
import hashlib
import os
import sqlite3
import subprocess
import sys

from cryptography.fernet import Fernet

from tests.test_api import API, admin, client, make_user  # noqa: F401  (also sets the test environment)

ADMIN_PASSWORD = "Test-Admin-2026"

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SECRET = "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"
JWT = "migration-test-jwt-secret-of-enough-length"


def run(env, *args):
    r = subprocess.run([sys.executable, *args], cwd=ROOT, env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return r


def test_migration_encrypts_existing_secrets_and_rotation_keeps_them_readable(tmp_path):
    db = tmp_path / "old.db"
    old, new = Fernet.generate_key().decode(), Fernet.generate_key().decode()
    env = {**os.environ, "DATABASE_URL": f"sqlite:///{db.as_posix()}", "JWT_SECRET": JWT, "MFA_ENCRYPTION_KEY": old}
    run(env, "-c", "from app.db.models import Base; from app.db.session import engine; Base.metadata.create_all(engine)")
    legacy = Fernet(base64.urlsafe_b64encode(hashlib.sha256(JWT.encode()).digest())).encrypt(SECRET.encode()).decode()
    con = sqlite3.connect(db)
    for i, value in (("plain", SECRET), ("legacy", legacy)):
        con.execute("insert into users (id,email,full_name,password_hash,role_id,is_active,availability,failed_logins,"
                    "mfa_secret,mfa_enabled,created_at) values (?,?,?,?,?,1,'offline',0,?,1,'2026-01-01')",
                    (i, f"{i}@x.test", i, "h", "r", value))
    con.commit()
    stored = lambda: dict(con.execute("select id, mfa_secret from users"))  # noqa: E731

    run(env, "-m", "alembic", "upgrade", "head")
    assert all(Fernet(old).decrypt(v.encode()).decode() == SECRET for v in stored().values())

    run({**env, "MFA_ENCRYPTION_KEY": f"{new},{old}"}, "-m", "scripts.rotate_secrets")
    assert all(Fernet(new).decrypt(v.encode()).decode() == SECRET for v in stored().values())

    # A wrong key changes nothing.
    before = stored()
    bad = subprocess.run([sys.executable, "-m", "scripts.rotate_secrets"], cwd=ROOT, capture_output=True, text=True,
                         env={**env, "MFA_ENCRYPTION_KEY": Fernet.generate_key().decode()})
    assert bad.returncode != 0 and stored() == before

    run(env, "-m", "scripts.reset_mfa", "plain@x.test")
    assert stored()["plain"] is None
    con.close()


def test_stored_secret_is_not_readable_and_password_reset_ends_sessions(client, admin):  # noqa: F811
    from app.db.models import User
    from app.db.session import SessionLocal

    head = make_user(client, admin, "Contact Centre Agent", "session@sec.test")
    secret = client.post(f"{API}/auth/mfa/setup", headers=head).json()["secret"]
    uid = client.get(f"{API}/auth/me", headers=head).json()["id"]
    with SessionLocal() as db:
        value = db.get(User, uid).mfa_secret
    assert secret not in value and value.startswith("gAAAAA")

    r = client.post(f"{API}/users/{uid}/reset-password", headers=admin, json={"acting_password": ADMIN_PASSWORD})
    assert r.status_code == 200, r.text
    assert client.get(f"{API}/auth/me", headers=head).status_code == 401
    assert client.post(f"{API}/auth/login", json={"email": "session@sec.test", "password": r.json()["temporary_password"]}).status_code == 200


PUBLIC = {"/api/v1/auth/login", "/api/v1/auth/refresh",  # refresh is authorised by its own httpOnly cookie, not a bearer token
           "/api/v1/health/live", "/api/v1/health/ready", "/api/v1/public/webchat/session",
          "/api/v1/public/webchat/message", "/api/v1/public/webchat/messages", "/webhooks/whatsapp", "/api/v1/voice/{provider_name}", "/",
          "/api/v1/public/unsubscribe", "/api/v1/public/email-events", "/api/v1/public/survey/{slug}", "/api/v1/public/newsletter-images/{name}"}


def test_no_endpoint_becomes_public_by_accident(client):  # noqa: F811
    """Every other endpoint must refuse a request that carries no sign-in."""
    checked = 0
    for path, operations in client.get("/openapi.json").json()["paths"].items():
        if path in PUBLIC:
            continue
        url = path
        while "{" in url:
            url = url[:url.index("{")] + "x" + url[url.index("}") + 1:]
        for method in operations:
            assert client.request(method.upper(), url).status_code in (401, 403), f"{method} {path}"
            checked += 1
    assert checked > 150
