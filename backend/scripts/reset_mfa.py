"""Recovery: turn two-step sign-in off for one account, from the server, when the phone or the key is lost.

    cd backend && DATABASE_URL=... python -m scripts.reset_mfa person@example.org

Confirm who is asking before running this. The person signs in with their password and sets it up again.
"""
import sys

from sqlalchemy import select

from app.db.models import User
from app.db.session import SessionLocal
from app.services.common import audit


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print("Usage: python -m scripts.reset_mfa EMAIL", file=sys.stderr)
        return 2
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == argv[0].strip().lower()))
        if not user:
            print("No such account", file=sys.stderr)
            return 1
        user.mfa_enabled, user.mfa_secret = False, None
        audit(db, None, "auth.mfa_reset", "user", user.id, {"by": "server command"})
        db.commit()
    print("Two-step sign-in is off for this account")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
