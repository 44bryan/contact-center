"""Server-side sessions, refresh-token rotation, one-time websocket tickets and persistent sign-in throttling

Revision ID: 0022_sessions
Revises: 0021_campaign_approvals
"""
import sqlalchemy as sa
from alembic import op

revision = "0022_sessions"
down_revision = "0021_campaign_approvals"
branch_labels = depends_on = None


def upgrade() -> None:
    insp = sa.inspect(op.get_bind())
    tables = set(insp.get_table_names())
    if "users" in tables and "auth_version" not in {c["name"] for c in insp.get_columns("users")}:
        op.add_column("users", sa.Column("auth_version", sa.Integer(), nullable=False, server_default="0"))
    if "sessions" not in tables:
        op.create_table(
            "sessions", sa.Column("id", sa.String(48), primary_key=True),
            sa.Column("user_id", sa.String(32), sa.ForeignKey("users.id"), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False), sa.Column("last_seen_at", sa.DateTime(), nullable=False),
            sa.Column("expires_at", sa.DateTime(), nullable=False),
            sa.Column("ip", sa.String(64), nullable=False, server_default=""), sa.Column("user_agent", sa.String(200), nullable=False, server_default=""),
            sa.Column("revoked_at", sa.DateTime(), nullable=True), sa.Column("revoked_by", sa.String(32), nullable=True),
            sa.Column("revoke_reason", sa.String(60), nullable=False, server_default=""),
            sa.Column("mfa_verified", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("auth_version", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("refresh_hash", sa.String(64), nullable=False, server_default=""),
            sa.Column("prev_refresh_hash", sa.String(64), nullable=False, server_default=""),
            sa.Column("refresh_rotated_at", sa.DateTime(), nullable=True))
        op.create_index("ix_sessions_user_id", "sessions", ["user_id"])
        op.create_index("ix_sessions_revoked_at", "sessions", ["revoked_at"])
    if "login_attempts" not in tables:
        op.create_table("login_attempts", sa.Column("id", sa.String(32), primary_key=True), sa.Column("kind", sa.String(8), nullable=False),
                        sa.Column("key", sa.String(64), nullable=False), sa.Column("created_at", sa.DateTime(), nullable=False))
        op.create_index("ix_login_attempts_kind_key_created", "login_attempts", ["kind", "key", "created_at"])
    if "ws_tickets" not in tables:
        op.create_table("ws_tickets", sa.Column("id", sa.String(64), primary_key=True), sa.Column("session_id", sa.String(48), nullable=False),
                        sa.Column("expires_at", sa.DateTime(), nullable=False), sa.Column("used_at", sa.DateTime(), nullable=True))
        op.create_index("ix_ws_tickets_session_id", "ws_tickets", ["session_id"])


def downgrade() -> None:
    for t in ("ws_tickets", "login_attempts", "sessions"):
        op.drop_table(t)
    op.drop_column("users", "auth_version")
