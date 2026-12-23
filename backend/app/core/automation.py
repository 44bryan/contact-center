"""Pure helpers for communication automation, opt-out handling, rate limiting and one-time passwords (TOTP)."""
from __future__ import annotations

import base64
import hashlib
import hmac
import re
import secrets
import struct
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta
from urllib.parse import quote

from app.ai.textutil import normalize

_OPT_OUT = re.compile(r"^(stop|arret|arreter|unsubscribe|desabonner|desinscrire|stop reminders?|stop rappels?)[\s!.]*$")
_OPT_IN = re.compile(r"^(start|subscribe|reprendre|reabonner)[\s!.]*$")


def consent_command(text: str) -> str | None:
    """Return 'opt_out', 'opt_in' or None. Only an exact keyword counts, so normal sentences are unaffected."""
    t = normalize(text)
    if _OPT_OUT.match(t):
        return "opt_out"
    if _OPT_IN.match(t):
        return "opt_in"
    return None


def due_reminders(appointments: list[dict], now: datetime, offsets_hours: list[int], already_sent: set[tuple[str, int]],
                  grace: timedelta = timedelta(hours=1)) -> list[tuple[dict, int]]:
    """Which (appointment, offset) reminders should go out now.

    A reminder with offset H is due when the appointment starts within H hours, was not sent before, and the
    appointment has not started. Reminders more than `grace` late for the *smallest* useful window are still sent
    once (better late than never) as long as the appointment is in the future.
    `appointments`: dicts with ref, start_at (datetime, hospital local time), status.
    """
    out: list[tuple[dict, int]] = []
    for a in appointments:
        if a.get("status") != "booked" or a["start_at"] <= now:
            continue
        remaining = a["start_at"] - now
        # send only the tightest matching offset so a late-created booking does not get two reminders at once
        matching = sorted(h for h in offsets_hours if remaining <= timedelta(hours=h))
        if not matching:
            continue
        h = matching[0]
        if (a["ref"], h) in already_sent:
            continue
        out.append((a, h))
    return out


class SlidingWindowLimiter:
    """In-memory per-key rate limiter (single process). Use Redis for multi-replica deployments."""

    def __init__(self, max_events: int, window_seconds: float):
        self.max, self.window = max_events, window_seconds
        self._events: dict[str, deque] = defaultdict(deque)

    def blocked(self, key: str, now: float | None = None) -> bool:
        """Has this key used up its events? Records nothing."""
        now = time.monotonic() if now is None else now
        return sum(1 for t in self._events.get(key, ()) if now - t <= self.window) >= self.max

    def allow(self, key: str, now: float | None = None) -> bool:
        now = time.monotonic() if now is None else now
        q = self._events[key]
        while q and now - q[0] > self.window:
            q.popleft()
        if len(q) >= self.max:
            return False
        q.append(now)
        if len(self._events) > 50_000:  # bound memory under abuse
            self._events.clear()
        return True


# ---------------------------------------------------------------- TOTP (RFC 6238) for staff multi-factor authentication
def new_totp_secret() -> str:
    return base64.b32encode(secrets.token_bytes(20)).decode().rstrip("=")


def totp_code(secret_b32: str, at: float | None = None, step: int = 30, digits: int = 6) -> str:
    key = base64.b32decode(secret_b32 + "=" * (-len(secret_b32) % 8), casefold=True)
    counter = int((time.time() if at is None else at) // step)
    digest = hmac.new(key, struct.pack(">Q", counter), hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    value = struct.unpack(">I", digest[offset:offset + 4])[0] & 0x7FFFFFFF
    return str(value % 10 ** digits).zfill(digits)


def verify_totp(secret_b32: str, code: str, at: float | None = None, window: int = 1) -> bool:
    """Accept the current step and `window` steps either side (clock drift)."""
    code = re.sub(r"\s", "", code or "")
    if not re.fullmatch(r"\d{6}", code):
        return False
    now = time.time() if at is None else at
    try:
        return any(hmac.compare_digest(totp_code(secret_b32, now + i * 30), code) for i in range(-window, window + 1))
    except (ValueError, TypeError):
        return False


def totp_uri(secret_b32: str, account: str, issuer: str) -> str:
    return f"otpauth://totp/{quote(issuer)}:{quote(account)}?secret={secret_b32}&issuer={quote(issuer)}&digits=6&period=30"
