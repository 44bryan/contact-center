"""Email address and email consent on contacts; one delivery table for bulk messages.

Safe on a database whose tables were created at start-up.

Revision ID: 0004_outbound
Revises: 0003_mfa_secret
"""
import sqlalchemy as sa
from alembic import op

from app.db.models import Delivery

revision = "0004_outbound"
down_revision = "0003_mfa_secret"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    have = {c["name"] for c in sa.inspect(bind).get_columns("contacts")}
    if "email" not in have:
        op.add_column("contacts", sa.Column("email", sa.String(200), nullable=True))
    if "email_consent" not in have:
        op.add_column("contacts", sa.Column("email_consent", sa.String(20), nullable=False, server_default="unknown"))
    Delivery.__table__.create(bind, checkfirst=True)


def downgrade() -> None:
    op.drop_table("deliveries")
    with op.batch_alter_table("contacts") as contacts:
        contacts.drop_column("email_consent")
        contacts.drop_column("email")
