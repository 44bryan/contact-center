"""Saved, versioned conversation summaries

Revision ID: 0018_conversation_summaries
Revises: 0017_data_governance
"""
import sqlalchemy as sa
from alembic import op

revision = "0018_conversation_summaries"
down_revision = "0017_data_governance"
branch_labels = depends_on = None


def upgrade() -> None:
    if "conversation_summaries" in set(sa.inspect(op.get_bind()).get_table_names()):
        return
    op.create_table("conversation_summaries", sa.Column("id", sa.String(32), primary_key=True),
                    sa.Column("conversation_id", sa.String(32), sa.ForeignKey("conversations.id"), nullable=False),
                    sa.Column("version", sa.Integer(), nullable=False), sa.Column("trigger", sa.String(12), nullable=False),
                    sa.Column("generated_by", sa.String(10), nullable=False), sa.Column("provider", sa.String(40), nullable=False, server_default=""),
                    sa.Column("model", sa.String(80), nullable=False, server_default=""), sa.Column("sections", sa.JSON(), nullable=False),
                    sa.Column("narrative", sa.Text(), nullable=False, server_default=""), sa.Column("message_count", sa.Integer(), nullable=False, server_default="0"),
                    sa.Column("created_by", sa.String(32), sa.ForeignKey("users.id"), nullable=True),
                    sa.Column("created_at", sa.DateTime(), nullable=False), sa.Column("updated_at", sa.DateTime(), nullable=False),
                    sa.UniqueConstraint("conversation_id", "version", name="uq_summary_version"))
    op.create_index("ix_conversation_summaries_conversation_id", "conversation_summaries", ["conversation_id"])
    op.create_index("ix_conversation_summaries_created_at", "conversation_summaries", ["created_at"])


def downgrade() -> None:
    op.drop_table("conversation_summaries")
