"""Images, documents and voice notes on messages

Revision ID: 0012_message_media
Revises: 0011_password_reset
"""
import sqlalchemy as sa
from alembic import op

revision = "0012_message_media"
down_revision = "0011_password_reset"
branch_labels = depends_on = None


def upgrade() -> None:
    if "message_media" in sa.inspect(op.get_bind()).get_table_names():
        return
    op.create_table(
        "message_media",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("message_id", sa.String(32), sa.ForeignKey("messages.id"), nullable=False, index=True),
        sa.Column("kind", sa.String(10), nullable=False),
        sa.Column("filename", sa.String(160), nullable=False),
        sa.Column("content_type", sa.String(100), nullable=False),
        sa.Column("size", sa.Integer(), nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False, server_default=""),
        sa.Column("duration_ms", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("waveform", sa.JSON(), nullable=False),
        sa.Column("transcript", sa.Text(), nullable=False, server_default=""),
        sa.Column("transcript_status", sa.String(12), nullable=False, server_default="none"),
        sa.Column("external_media_id", sa.String(200), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_message_media_created_at", "message_media", ["created_at"])


def downgrade() -> None:
    op.drop_table("message_media")
