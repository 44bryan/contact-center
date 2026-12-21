"""Encryption at rest for short secrets (two-step sign-in secrets).

Fernet: AES-128-CBC with HMAC-SHA256, so a changed or wrongly-keyed value is refused.

Keys come from MFA_ENCRYPTION_KEY, comma-separated, newest first. The first key encrypts; all of them decrypt, which
is what makes rotation possible. Values written before this setting existed used a key derived from JWT_SECRET; that
key is still accepted for reading, so nobody has to enrol again. Run the migration (or scripts.rotate_secrets) BEFORE
changing JWT_SECRET. Losing every key means those users must set up two-step sign-in again.
"""
from __future__ import annotations

import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken, MultiFernet
from sqlalchemy import text

from app.core.config import get_settings


def _keys() -> MultiFernet:
    settings = get_settings()
    legacy = base64.urlsafe_b64encode(hashlib.sha256(settings.jwt_secret.encode()).digest())
    configured = [Fernet(k.strip()) for k in settings.mfa_encryption_key.split(",") if k.strip()]
    return MultiFernet([*configured, Fernet(legacy)])


def encrypt_field(plaintext: str) -> str:
    return _keys().encrypt(plaintext.encode()).decode()


def decrypt_field(ciphertext: str) -> str:
    """Raises ValueError when no key can read the value."""
    try:
        return _keys().decrypt(ciphertext.encode()).decode()
    except InvalidToken as exc:
        raise ValueError("Could not decrypt field: wrong key or corrupted data") from exc


def is_encrypted(value: str) -> bool:
    return value.startswith("gAAAAA") and len(value) > 60


def reencrypt_secrets(connection) -> int:
    """Encrypt every stored two-step secret with the newest key. Safe to repeat. Raises before changing a bad value."""
    rows = connection.execute(text("SELECT id, mfa_secret FROM users WHERE mfa_secret IS NOT NULL")).fetchall()
    updates = [{"i": i, "s": encrypt_field(decrypt_field(s) if is_encrypted(s) else s)} for i, s in rows]
    for u in updates:
        connection.execute(text("UPDATE users SET mfa_secret = :s WHERE id = :i"), u)
    return len(updates)
