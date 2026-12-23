"""Record which AI task each model call belonged to

Revision ID: 0019_ai_usage_task
Revises: 0018_conversation_summaries
"""
import sqlalchemy as sa
from alembic import op

revision = "0019_ai_usage_task"
down_revision = "0018_conversation_summaries"
branch_labels = depends_on = None


def upgrade() -> None:
    cols = {c["name"] for c in sa.inspect(op.get_bind()).get_columns("ai_usage_records")}
    if "task" not in cols:
        with op.batch_alter_table("ai_usage_records") as b:
            b.add_column(sa.Column("task", sa.String(20), nullable=False, server_default="chatbot"))
        op.create_index("ix_ai_usage_records_task", "ai_usage_records", ["task"])


def downgrade() -> None:
    op.drop_index("ix_ai_usage_records_task", table_name="ai_usage_records")
    with op.batch_alter_table("ai_usage_records") as b:
        b.drop_column("task")
