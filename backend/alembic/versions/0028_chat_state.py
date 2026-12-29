"""Blocked contacts and archived conversations."""
import sqlalchemy as sa
from alembic import op

revision = "0028_chat_state"
down_revision = "0027_contact_points"


def upgrade():
    names = sa.inspect(op.get_bind()).get_table_names()
    if "contact_blocks" not in names:
        op.create_table("contact_blocks", sa.Column("id", sa.String(32), primary_key=True),
                        sa.Column("contact_id", sa.String(32), sa.ForeignKey("contacts.id"), nullable=False, unique=True, index=True),
                        sa.Column("reason", sa.String(300), nullable=False, server_default=""), sa.Column("blocked_by", sa.String(32)),
                        sa.Column("created_at", sa.DateTime, nullable=False))
    if "conversation_archives" not in names:
        op.create_table("conversation_archives", sa.Column("id", sa.String(32), primary_key=True),
                        sa.Column("conversation_id", sa.String(32), sa.ForeignKey("conversations.id"), nullable=False, unique=True, index=True),
                        sa.Column("archived_by", sa.String(32)), sa.Column("created_at", sa.DateTime, nullable=False))


def downgrade():
    op.drop_table("conversation_archives")
    op.drop_table("contact_blocks")
