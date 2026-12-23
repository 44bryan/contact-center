"""Typed-in costs: supplier invoices and estimates, kept apart

Revision ID: 0020_cost_entries
Revises: 0019_ai_usage_task
"""
import sqlalchemy as sa
from alembic import op

revision = "0020_cost_entries"
down_revision = "0019_ai_usage_task"
branch_labels = depends_on = None


def upgrade() -> None:
    if "cost_entries" in set(sa.inspect(op.get_bind()).get_table_names()):
        return
    op.create_table("cost_entries", sa.Column("id", sa.String(32), primary_key=True), sa.Column("category", sa.String(16), nullable=False),
                    sa.Column("period", sa.String(7), nullable=False), sa.Column("kind", sa.String(8), nullable=False), sa.Column("amount", sa.Float(), nullable=False),
                    sa.Column("currency", sa.String(3), nullable=False, server_default="USD"), sa.Column("reference", sa.String(80), nullable=False, server_default=""),
                    sa.Column("note", sa.String(300), nullable=False, server_default=""), sa.Column("created_by", sa.String(32), sa.ForeignKey("users.id"), nullable=True),
                    sa.Column("created_at", sa.DateTime(), nullable=False))
    for c in ("category", "period", "created_at"):
        op.create_index(f"ix_cost_entries_{c}", "cost_entries", [c])


def downgrade() -> None:
    op.drop_table("cost_entries")
