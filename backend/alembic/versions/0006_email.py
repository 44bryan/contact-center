"""Email templates, signatures and staff-written emails. Safe on a database whose tables were created at start-up.

Revision ID: 0006_email
Revises: 0005_waiting_list
"""
from alembic import op

from app.db.models import EmailMessage, EmailSignature, EmailTemplate

revision = "0006_email"
down_revision = "0005_waiting_list"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for model in (EmailTemplate, EmailSignature, EmailMessage):
        model.__table__.create(op.get_bind(), checkfirst=True)


def downgrade() -> None:
    for model in (EmailMessage, EmailSignature, EmailTemplate):
        op.drop_table(model.__tablename__)
