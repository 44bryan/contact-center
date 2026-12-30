"""Live telephone calls: provider call id to call record."""
import sqlalchemy as sa
from alembic import op

revision = "0033_voice_sessions"
down_revision = "0032_calendar_vip_memory"


def upgrade():
    if "voice_sessions" not in sa.inspect(op.get_bind()).get_table_names():
        op.create_table("voice_sessions", sa.Column("id", sa.String(32), primary_key=True), sa.Column("provider", sa.String(20), nullable=False),
                        sa.Column("call_sid", sa.String(64), nullable=False, unique=True, index=True), sa.Column("call_id", sa.String(32), sa.ForeignKey("call_records.id"), nullable=False, index=True),
                        sa.Column("silences", sa.Integer(), nullable=False, server_default="0"), sa.Column("last_key", sa.String(64), nullable=False, server_default=""),
                        sa.Column("last_reply", sa.Text(), nullable=False, server_default=""), sa.Column("last_language", sa.String(2), nullable=False, server_default="en"),
                        sa.Column("last_action", sa.String(10), nullable=False, server_default="listen"), sa.Column("created_at", sa.DateTime(), nullable=False))


def downgrade():
    op.drop_table("voice_sessions")
