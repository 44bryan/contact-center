"""Waiting list for appointments. Safe on a database whose tables were created at start-up.

Revision ID: 0005_waiting_list
Revises: 0004_outbound
"""
from alembic import op

from app.db.models import WaitingEntry

revision = "0005_waiting_list"
down_revision = "0004_outbound"
branch_labels = None
depends_on = None


def upgrade() -> None:
    WaitingEntry.__table__.create(op.get_bind(), checkfirst=True)


def downgrade() -> None:
    op.drop_table("waiting_list")
