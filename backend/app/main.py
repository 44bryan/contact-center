"""MICEI Intelligent Contact Centre — API application."""
import logging
import os
import threading
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.api.routes import voice as voice_routes
from app.api.routes import admin, ai, attendance, auth_users, email, campaigns, conversations, extras, knowledge, operations, newsletter_studio, engagement, optical, surgery as surgery_routes, quality, patients, referrals, sla, subscriptions, surveys, tasks, workspace, wallboard, workflows, workforce, governance, costs_usage, whatsapp_templates
from app.core.config import get_settings
from app.core.ratelimit import RateLimitMiddleware
from app.db.models import Base
from app.db.session import SessionLocal, engine
from app.services.automation import start_scheduler, stop_scheduler
from app.services.seed import seed_demo, seed_reference

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"), format="%(asctime)s %(levelname)s %(name)s %(message)s")
settings = get_settings()


def _refresh_search() -> None:
    from app.services.hospital import refresh_search_index
    try:
        with SessionLocal() as db:
            logging.getLogger("micei.search").info("search index updated for %s documents", refresh_search_index(db))
    except Exception:  # noqa: BLE001 - search still works by words
        logging.getLogger("micei.search").exception("could not update the search index")


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Demo/sandbox convenience. In production run `alembic upgrade head` instead (AUTO_CREATE_TABLES=false).
    if os.getenv("AUTO_CREATE_TABLES", "false" if settings.is_production else "true").lower() == "true":
        Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed_reference(db)
        if settings.seed_demo_data:
            seed_demo(db)
        from app.services import hospital_facts
        hospital_facts.apply(db)
    if settings.voyage_api_key:  # in the background: the site must not wait for an outside service to start
        threading.Thread(target=_refresh_search, daemon=True).start()
    if settings.run_scheduler:
        start_scheduler()
    yield
    stop_scheduler()


app = FastAPI(
    title="MICEI Intelligent Contact Centre API", version="0.2.0", lifespan=lifespan,
    description=f"Mode: **{settings.app_mode}**. Simulated integrations are never presented as live.",
    docs_url=None if settings.is_production else "/docs", redoc_url=None,
    openapi_url=None if settings.is_production else "/openapi.json")

app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=False,
                   allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"], allow_headers=["Authorization", "Content-Type"])


app.add_middleware(RateLimitMiddleware)  # SEC-07: a general per-person request limit (see app/core/ratelimit.py)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    return response


for module in (auth_users, patients, newsletter_studio, engagement, optical, surgery_routes, conversations, ai, knowledge, operations, admin, extras, sla, quality, referrals, campaigns, subscriptions, workspace, attendance, email, wallboard, tasks, workflows, workforce, governance, costs_usage, whatsapp_templates, surveys):
    app.include_router(module.router, prefix="/api/v1")
app.include_router(extras.public_router, prefix="/api/v1")
app.include_router(newsletter_studio.public_router, prefix="/api/v1")  # newsletter pictures for email programs (random names only)
app.include_router(surveys.public_router, prefix="/api/v1")  # survey answers (no staff login, one answer page per link, rate-limited)  # website chat (no staff login, rate-limited)
app.include_router(voice_routes.public_router, prefix="/api/v1")  # live calls: the provider's web requests, checked by signature
app.include_router(conversations.webhook_router)  # /webhooks/whatsapp and /ws


# ---------- Serve built frontend (Render / production) ----------
def site_file(root: Path, requested: str) -> Path | None:
    """The file to serve for a path, or None. Never a file outside the built site, whatever ".." or encoding the request carries."""
    base = root.resolve()
    try:
        file = (base / requested).resolve()
    except (OSError, ValueError):
        return None
    return file if file.is_relative_to(base) and file.is_file() else None



_static = Path(__file__).resolve().parent.parent / "static"
if _static.is_dir():
    app.mount("/assets", StaticFiles(directory=_static / "assets"), name="frontend-assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa_fallback(full_path: str):
        # Never intercept API, webhook or WebSocket paths
        if full_path.startswith(("api/", "ws", "webhooks/", "docs", "openapi.json")):
            return {"detail": "Not Found"}
        file = site_file(_static, full_path)
        if file:
            return FileResponse(file)
        return FileResponse(_static / "index.html")
else:
    @app.get("/", include_in_schema=False)
    def root():
        return {"service": "MICEI Intelligent Contact Centre API", "mode": settings.app_mode, "docs": "/docs"}
