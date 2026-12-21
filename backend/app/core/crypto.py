"""Symmetric encryption for sensitive at-rest data (MFA secrets, API tokens).

Uses Fernet (AES-128-CBC + HMAC-SHA256) with a key derived from the JWT secret.
This is *application-level encryption*; the DB column stores the ciphertext.
"""
from __future__ import annotations

import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import get_settings

_fernet: Fernet | None = None


def _get_fernet() -> Fernet:
    global _fernet
    if _fernet is None:
        secret = get_settings().jwt_secret.encode()
        key = base64.urlsafe_b64encode(hashlib.sha256(secret).digest()[:32])
        _fernet = Fernet(key)
    return _fernet


def encrypt_field(plaintext: str) -> str:
    """Encrypt a short string; returns URL-safe base64 ciphertext."""
    return _get_fernet().encrypt(plaintext.encode()).decode()


def decrypt_field(ciphertext: str) -> str:
    """Decrypt a Fernet token back to plaintext. Raises ValueError on bad data."""
    try:
        return _get_fernet().decrypt(ciphertext.encode()).decode()
    except InvalidToken as exc:
        raise ValueError("Could not decrypt field — wrong key or corrupted data") from exc


def is_encrypted(value: str) -> bool:
    """Heuristic: Fernet tokens are base64 and start with 'gAAAAA'."""
    return value.startswith("gAAAAA") and len(value) > 60
