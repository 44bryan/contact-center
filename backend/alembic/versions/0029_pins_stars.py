"""Pinned conversations and starred messages."""
import sqlalchemy as sa
from alembic import op

revision = "0029_pins_stars"
down_revision = "0028_chat_state"


def upgrade():
    names = sa.inspect(op.get_bind()).get_table_names()
    if "conversation_pins" not in names:
        op.create_table("conversation_pins", sa.Column("id", sa.String(32), primary_key=True),
                        sa.Column("conversation_id", sa.String(32), sa.ForeignKey("conversations.id"), nullable=False, index=True),
                        sa.Column("user_id", sa.String(32), sa.ForeignKey("users.id"), nullable=False, index=True),
                        sa.Column("created_at", sa.DateTime, nullable=False), sa.UniqueConstraint("conversation_id", "user_id", name="uq_conversation_pin"))
    if "message_stars" not in names:
        op.create_table("message_stars", sa.Column("id", sa.String(32), primary_key=True),
                        sa.Column("message_id", sa.String(32), sa.ForeignKey("messages.id"), nullable=False, index=True),
                        sa.Column("user_id", sa.String(32), sa.ForeignKey("users.id"), nullable=False, index=True),
                        sa.Column("created_at", sa.DateTime, nullable=False), sa.UniqueConstraint("message_id", "user_id", name="uq_message_star"))


def downgrade():
    op.drop_table("message_stars")
    op.drop_table("conversation_pins")
