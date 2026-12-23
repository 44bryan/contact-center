"""Re-encrypt two-step sign-in secrets with the first key in MFA_ENCRYPTION_KEY.

    cd backend
    MFA_ENCRYPTION_KEY=NEW,OLD DATABASE_URL=... python -m scripts.rotate_secrets

Take a backup first. When it has run, OLD can be removed from the setting.
"""
from app.core.crypto import reencrypt_secrets
from app.db.session import engine

if __name__ == "__main__":
    with engine.begin() as connection:
        print(f"Re-encrypted {reencrypt_secrets(connection)} secrets")
