"""Durable claim before template delivery."""
import sqlalchemy as sa
from alembic import op

revision = "0025_template_claims"
down_revision = "0024_bulk_last_editor"


def upgrade():
    if not sa.inspect(op.get_bind()).has_table("outgoing_send_claims"):
        op.create_table("outgoing_send_claims",
                        sa.Column("key", sa.String(64), primary_key=True),
                        sa.Column("payload", sa.String(64), nullable=False),
                        sa.Column("message_id", sa.String(32)),
                        sa.Column("created_at", sa.DateTime(), nullable=False))


def downgrade():
    op.drop_table("outgoing_send_claims")
