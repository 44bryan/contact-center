from __future__ import annotations

import os

from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

_url = get_settings().database_url
_kwargs: dict = {"pool_pre_ping": True}
if _url.startswith("sqlite"):
    _kwargs["connect_args"] = {"check_same_thread": False}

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
