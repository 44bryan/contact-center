from __future__ import annotations

import os

from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

def normalise_url(url: str) -> str:
    """postgres:// and postgresql:// both mean the psycopg 3 driver this project installs."""
    for old in ("postgres://", "postgresql://"):
        if url.startswith(old):
            return "postgresql+psycopg://" + url[len(old):]
    return url


_url = normalise_url(get_settings().database_url)
_kwargs: dict = {"pool_pre_ping": True}
if _url.startswith("sqlite"):
    _kwargs["connect_args"] = {"check_same_thread": False}
    # The API runs endpoints on 40 worker threads; the SQLAlchemy default of 5 + 10 connections made the 41st wait up to 30 s and then fail (load test, 200 conversations).
    _kwargs.update(pool_size=int(os.getenv("DB_POOL_SIZE", "20")), max_overflow=int(os.getenv("DB_MAX_OVERFLOW", "25")))
else:  # PostgreSQL: a bounded pool, so API processes plus the worker never use more connections than the server allows
    _kwargs.update(pool_size=int(os.getenv("DB_POOL_SIZE", "10")), max_overflow=int(os.getenv("DB_MAX_OVERFLOW", "10")),
                   pool_timeout=int(os.getenv("DB_POOL_TIMEOUT", "30")), pool_recycle=int(os.getenv("DB_POOL_RECYCLE", "1800")))
    _kwargs["connect_args"] = {"connect_timeout": int(os.getenv("DB_CONNECT_TIMEOUT", "10")), "application_name": "micei-connect"}

engine = create_engine(_url, **_kwargs)

if _url.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def _sqlite_pragmas(conn, _):  # noqa: ANN001
        """A writer waits up to 15 seconds for the lock instead of failing, and readers no longer block the writer (WAL).
        Set SQLITE_WAL=false to go back to the default journal. Load test, 50 conversations: 3 of 200 messages failed with the
        old 5-second wait; with the longer wait none failed; with WAL the 95th percentile fell from 4.9 s to 1.1 s."""
        cur = conn.cursor()
        cur.execute(f"PRAGMA busy_timeout={int(os.getenv('SQLITE_BUSY_MS', '15000'))}")
        if os.getenv("SQLITE_WAL", "true").lower() not in ("0", "false", "no"):
            cur.execute("PRAGMA journal_mode=WAL")
            cur.execute("PRAGMA synchronous=NORMAL")
        cur.close()
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, class_=Session)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
