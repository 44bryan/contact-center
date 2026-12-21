"""Baseline schema (v0.1.0).

The baseline creates every table from the SQLAlchemy models. From here on, generate real
incremental migrations with:  alembic revision --autogenerate -m "describe change"

Revision ID: 0001_baseline
Revises:
"""
from alembic import op

from app.db.models import Base

revision = "0001_baseline"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    Base.metadata.create_all(op.get_bind())


def downgrade() -> None:
    Base.metadata.drop_all(op.get_bind())
