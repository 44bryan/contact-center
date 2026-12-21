"""One-time-code identity verification primitives (storage-agnostic, unit-tested).

A WhatsApp number on its own is never proof of identity. The code must be delivered through an
approved out-of-band mechanism to the number registered in the hospital record (SMS or portal).
"""
from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta

OTP_TTL = timedelta(minutes=5)
MAX_ATTEMPTS = 3
VERIFIED_SESSION_TTL = timedelta(minutes=15)


def new_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def new_salt() -> str:
    return secrets.token_hex(8)


def hash_code(code: str, salt: str) -> str:
    return hashlib.sha256(f"{salt}:{code}".encode()).hexdigest()


def evaluate_attempt(*, code_hash: str, salt: str, expires_at: datetime, attempts: int, status: str,
                     code: str, now: datetime, max_attempts: int = MAX_ATTEMPTS) -> tuple[str, int]:
    """Return (outcome, new_attempt_count). Outcome: ok | invalid | locked | expired."""
    if status != "pending":
        return ("locked" if status == "locked" else "expired"), attempts
    if now > expires_at:
        return "expired", attempts
    if attempts >= max_attempts:
        return "locked", attempts
    attempts += 1
    if hmac.compare_digest(hash_code(code.strip(), salt), code_hash):
        return "ok", attempts
    return ("locked" if attempts >= max_attempts else "invalid"), attempts
