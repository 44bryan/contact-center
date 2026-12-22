"""Workforce: shifts, leave and hospital holidays

Revision ID: 0016_workforce
Revises: 0015_workflow_engine
"""
import sqlalchemy as sa
from alembic import op

revision = "0016_workforce"
down_revision = "0015_workflow_engine"
branch_labels = depends_on = None


def upgrade() -> None:
    have = set(sa.inspect(op.get_bind()).get_table_names())
    if "shifts" not in have:
        op.create_table("shifts", sa.Column("id", sa.String(32), primary_key=True),
                        sa.Column("user_id", sa.String(32), sa.ForeignKey("users.id"), nullable=False),
                        sa.Column("start_at", sa.DateTime(), nullable=False), sa.Column("end_at", sa.DateTime(), nullable=False),
                        sa.Column("department_id", sa.String(32), sa.ForeignKey("departments.id"), nullable=True),
                        sa.Column("breaks", sa.JSON(), nullable=False), sa.Column("note", sa.String(200), nullable=False, server_default=""),
                        sa.Column("created_by", sa.String(32), sa.ForeignKey("users.id"), nullable=True), sa.Column("created_at", sa.DateTime(), nullable=False))
        for c in ("user_id", "start_at", "created_at"):
            op.create_index(f"ix_shifts_{c}", "shifts", [c])
    if "leaves" not in have:
        op.create_table("leaves", sa.Column("id", sa.String(32), primary_key=True),
                        sa.Column("user_id", sa.String(32), sa.ForeignKey("users.id"), nullable=False),
                        sa.Column("start_date", sa.Date(), nullable=False), sa.Column("end_date", sa.Date(), nullable=False),
                        sa.Column("kind", sa.String(12), nullable=False), sa.Column("status", sa.String(12), nullable=False),
                        sa.Column("note", sa.String(300), nullable=False, server_default=""),
                        sa.Column("decided_by", sa.String(32), sa.ForeignKey("users.id"), nullable=True), sa.Column("decided_at", sa.DateTime(), nullable=True),
                        sa.Column("created_at", sa.DateTime(), nullable=False))
        for c in ("user_id", "start_date", "status", "created_at"):
            op.create_index(f"ix_leaves_{c}", "leaves", [c])
    if "holidays" not in have:
        op.create_table("holidays", sa.Column("id", sa.String(32), primary_key=True), sa.Column("day", sa.Date(), nullable=False, unique=True),
                        sa.Column("name", sa.String(120), nullable=False), sa.Column("closed", sa.Boolean(), nullable=False),
                        sa.Column("created_at", sa.DateTime(), nullable=False))
        op.create_index("ix_holidays_created_at", "holidays", ["created_at"])


def downgrade() -> None:
    op.drop_table("holidays")
    op.drop_table("leaves")
    op.drop_table("shifts")
