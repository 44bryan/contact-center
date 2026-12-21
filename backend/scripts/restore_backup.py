"""Restore an encrypted backup into an EMPTY database (administrator-run, never automatic).

    cd backend
    BACKUP_KEY=... DATABASE_URL=... python -m scripts.restore_backup data/backups/micei-backup-XXXX.json.enc [--sha256 HEX]

The target database must have no users (a fresh database). Tables are created if missing.
Practise this on a test database first and record the result: an untested backup is not a backup.
"""
import argparse
import json
import os
import sys
from datetime import date, datetime

from sqlalchemy import Date, DateTime, func, select

from app.core.reports import BackupError, decrypt_backup
from app.db.models import Base, User
from app.db.session import SessionLocal, engine


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("file")
    parser.add_argument("--sha256", default=None, help="expected checksum shown on the Backups screen")
    args = parser.parse_args()
    key = os.getenv("BACKUP_KEY", "")
    if not key:
        print("BACKUP_KEY is not set", file=sys.stderr)
        return 2
    try:
        with open(args.file, "rb") as fh:
            payload = json.loads(decrypt_backup(fh.read(), key, args.sha256))
    except (OSError, BackupError, ValueError) as exc:
        print(f"Cannot read backup: {exc}", file=sys.stderr)
        return 2
    if payload.get("format") != "micei-backup-1":
        print("Unknown backup format", file=sys.stderr)
        return 2
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        if db.scalar(select(func.count()).select_from(User)):
            print("Refusing to restore: the target database is not empty.", file=sys.stderr)
            return 3
        total = 0
        for table in Base.metadata.sorted_tables:  # parents before children
            rows = payload["tables"].get(table.name, [])
            for row in rows:
                for col in table.columns:
                    value = row.get(col.name)
                    if isinstance(value, str) and isinstance(col.type, DateTime):
                        row[col.name] = datetime.fromisoformat(value)
                    elif isinstance(value, str) and isinstance(col.type, Date):
                        row[col.name] = date.fromisoformat(value)
            if rows:
                db.execute(table.insert(), [{c.name: r.get(c.name) for c in table.columns} for r in rows])
                total += len(rows)
            print(f"{table.name}: {len(rows)} rows")
        db.commit()
    print(f"Restore complete: {total} rows. Created at {payload.get('created_at')} UTC.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
