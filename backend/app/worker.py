"""Standalone automation worker:  python -m app.worker

Run this as its own process/container (with RUN_SCHEDULER=false on the API) once you scale the API
beyond one replica. Reminders are idempotent, so running both by mistake does not double-send.
"""
import logging
import os
import time

from app.db.session import SessionLocal
from app.services.automation import run_automation

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"), format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("micei.worker")


def main() -> None:
    interval = int(os.getenv("WORKER_INTERVAL_SECONDS", "60"))
    log.info("automation worker started (every %ss)", interval)
    while True:
        db = SessionLocal()
        try:
            result = run_automation(db)
            if result["reminders"] or result["skipped"]:
                log.info("run: %s", result)
        except Exception:  # noqa: BLE001
            log.exception("automation run failed")
        finally:
            db.close()
        time.sleep(interval)


if __name__ == "__main__":
    main()
