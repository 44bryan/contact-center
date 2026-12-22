"""Copy every row of one MICEI database into another empty one, then check the counts. Built for SQLite -> PostgreSQL.

    python tools/copy_database.py --source sqlite:///micei_dev.db --target postgresql://user:pass@host/db [--dry-run]

Safe by design: it only reads the source; it refuses a target that already holds rows; it never drops or truncates anything. The target must
already be at the same migration head (run `alembic upgrade head` against it first). Tables are copied in foreign-key order inside one
transaction, so a failure leaves the target empty. Afterwards it compares row counts table by table and exits non-zero on any difference.
"""
from __future__ import annotations

import argparse
import sys

from sqlalchemy import MetaData, create_engine, func, select

sys.path.insert(0, ".")
from app.db.session import normalise_url  # noqa: E402

CHUNK = 500


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", required=True)
    ap.add_argument("--target", required=True)
    ap.add_argument("--dry-run", action="store_true", help="only count what would be copied")
    a = ap.parse_args()
    src, dst = create_engine(normalise_url(a.source)), create_engine(normalise_url(a.target))
    sm, dm = MetaData(), MetaData()
    sm.reflect(src)
    dm.reflect(dst)
    missing = sorted(set(sm.tables) - set(dm.tables))
    if missing:
        print("The target is missing tables (run alembic upgrade head on it first):", ", ".join(missing))
        return 2
    order = [t for t in dm.sorted_tables if t.name in sm.tables and t.name != "alembic_version"]
    with src.connect() as s, dst.connect() as d:
        have = {t.name: d.execute(select(func.count()).select_from(t)).scalar() for t in order}
        full = {k: v for k, v in have.items() if v}
        if full:
            print("Refusing to copy: the target already has rows in", full)
            return 3
        want = {t.name: s.execute(select(func.count()).select_from(sm.tables[t.name])).scalar() for t in order}
        print(f"{sum(want.values())} rows in {len(order)} tables to copy")
        if a.dry_run:
            return 0
        d.rollback()  # end the read transaction, then copy everything in one new one
        with d.begin():
            for t in order:
                cols = [c.name for c in t.columns if c.name in sm.tables[t.name].columns]
                rows = s.execute(select(*[sm.tables[t.name].c[c] for c in cols])).mappings()
                batch = []
                for r in rows:
                    batch.append(dict(r))
                    if len(batch) >= CHUNK:
                        d.execute(t.insert(), batch)
                        batch = []
                if batch:
                    d.execute(t.insert(), batch)
        bad = 0
        for t in order:
            got = d.execute(select(func.count()).select_from(t)).scalar()
            flag = "ok" if got == want[t.name] else "DIFFERENT"
            bad += flag != "ok"
            if want[t.name] or flag != "ok":
                print(f"  {t.name:32} source {want[t.name]:7}  target {got:7}  {flag}")
        print("All row counts match." if not bad else f"{bad} tables differ. Do not use this copy.")
        return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
