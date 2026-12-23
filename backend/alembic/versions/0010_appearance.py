"""Each person's theme and light or dark choice; delivery receipts

Revision ID: 0010_appearance
Revises: 0009_ai_feedback
"""
import sqlalchemy as sa
from alembic import op

revision = "0010_appearance"
down_revision = "0009_ai_feedback"
branch_labels = depends_on = None


def upgrade() -> None:
    have = {c["name"] for c in sa.inspect(op.get_bind()).get_columns("users")}
    if "theme" not in have:
        op.add_column("users", sa.Column("theme", sa.String(20), nullable=False, server_default=""))
    if "color_mode" not in have:
        op.add_column("users", sa.Column("color_mode", sa.String(10), nullable=False, server_default=""))
    if "receipt" not in {c["name"] for c in sa.inspect(op.get_bind()).get_columns("deliveries")}:
        op.add_column("deliveries", sa.Column("receipt", sa.String(12), nullable=False, server_default=""))


def downgrade() -> None:
    with op.batch_alter_table("deliveries") as deliveries:
        deliveries.drop_column("receipt")
    with op.batch_alter_table("users") as users:
        users.drop_column("color_mode")
        users.drop_column("theme")
