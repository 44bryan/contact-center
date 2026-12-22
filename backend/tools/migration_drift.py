"""Compare the database schema with the models. Prints the differences and exits 1 if there are any.

Usage: DATABASE_URL=... python tools/migration_drift.py
"""
import sys

from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext

from app.db import models  # noqa: F401  (registers every table)
from app.db.models import Base
from app.db.session import engine

with engine.connect() as conn:
    diffs = compare_metadata(MigrationContext.configure(conn, opts={"compare_type": False}), Base.metadata)
for d in diffs:
    print(d)
print(f"{len(diffs)} differences")
sys.exit(1 if diffs else 0)
