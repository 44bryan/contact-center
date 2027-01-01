"""A general request limit for the API (SEC-07). Sign-in, website chat and one-time codes keep their own, stricter limits.

Each signed-in person (or, without a token, each address) may make API_RATE_LIMIT_PER_MINUTE requests a minute (default 600; 0 turns it off).
It is counted in this process only: with several workers each has its own count, so the real ceiling is the number of workers times the limit.
The reverse proxy (see deploy/nginx) is the place for the shared, per-address limit. Webhooks, health checks and the live socket are not limited here.
"""
from __future__ import annotations

import hashlib
import os

from fastapi.responses import JSONResponse

from app.core.automation import SlidingWindowLimiter

EXEMPT = ("/api/v1/health", "/webhooks/", "/ws", "/api/v1/public/email-events")  # delivery reports arrive in bursts and carry their own secret


def limit_per_minute() -> int:
    try:
        return max(0, int(os.getenv("API_RATE_LIMIT_PER_MINUTE", "600")))
    except ValueError:
        return 600


_limiter = SlidingWindowLimiter(limit_per_minute() or 1, 60)
_ip_limiter = SlidingWindowLimiter((limit_per_minute() or 1) * 5, 60)  # one address, however many (or invalid) tokens it sends


def reset(per_minute: int | None = None) -> None:
    global _limiter
    global _ip_limiter
    n = (limit_per_minute() if per_minute is None else per_minute) or 1
    _limiter, _ip_limiter = SlidingWindowLimiter(n, 60), SlidingWindowLimiter(n * 5, 60)


def key_of(headers: dict[str, str], host: str) -> str:
    auth = headers.get("authorization", "")
    if auth.lower().startswith("bearer "):
        return "t:" + hashlib.sha256(auth[7:].encode()).hexdigest()[:24]
    return "ip:" + host


class RateLimitMiddleware:
    """Plain ASGI middleware (not BaseHTTPMiddleware), so it adds no extra task per request and cannot hold a database connection open."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or limit_per_minute() == 0:
            return await self.app(scope, receive, send)
        path = scope.get("path", "")
        if not path.startswith("/api/v1/") or path.startswith(EXEMPT) or scope.get("method") == "OPTIONS":
            return await self.app(scope, receive, send)
        headers = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope.get("headers", [])}
        host = (scope.get("client") or ("?", 0))[0]
        if not _ip_limiter.allow("ip:" + host) or not _limiter.allow(key_of(headers, host)):
            resp = JSONResponse({"detail": "Too many requests. Wait a minute and try again."}, status_code=429, headers={"Retry-After": "30"})
            return await resp(scope, receive, send)
        return await self.app(scope, receive, send)
