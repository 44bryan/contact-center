"""Newsletter studio: blocks, templates, suppression list and the test mailbox

Revision ID: 0014_newsletter_studio
Revises: 0013_patients_tasks
"""
import sqlalchemy as sa
from alembic import op

revision = "0014_newsletter_studio"
down_revision = "0013_patients_tasks"
branch_labels = depends_on = None


def upgrade() -> None:
    insp = sa.inspect(op.get_bind())
    have = {c["name"] for c in insp.get_columns("newsletters")}
    with op.batch_alter_table("newsletters") as t:
        if "blocks" not in have:
            t.add_column(sa.Column("blocks", sa.JSON(), nullable=False, server_default="[]"))
        if "design" not in have:
            t.add_column(sa.Column("design", sa.JSON(), nullable=False, server_default="{}"))
    tables = set(insp.get_table_names())
    if "newsletter_templates" not in tables:
        op.create_table("newsletter_templates", sa.Column("id", sa.String(32), primary_key=True), sa.Column("name", sa.String(120), nullable=False, unique=True),
                        sa.Column("description", sa.String(300), nullable=False, server_default=""), sa.Column("blocks", sa.JSON(), nullable=False),
                        sa.Column("design", sa.JSON(), nullable=False), sa.Column("created_by", sa.String(32), sa.ForeignKey("users.id"), nullable=True),
                        sa.Column("created_at", sa.DateTime(), nullable=False))
        op.create_index("ix_newsletter_templates_created_at", "newsletter_templates", ["created_at"])
    if "email_suppressions" not in tables:
        op.create_table("email_suppressions", sa.Column("id", sa.String(32), primary_key=True), sa.Column("email", sa.String(200), nullable=False),
                        sa.Column("reason", sa.String(20), nullable=False), sa.Column("source", sa.String(120), nullable=False, server_default=""),
                        sa.Column("created_by", sa.String(32), sa.ForeignKey("users.id"), nullable=True), sa.Column("created_at", sa.DateTime(), nullable=False))
        op.create_index("ix_email_suppressions_email", "email_suppressions", ["email"], unique=True)
        op.create_index("ix_email_suppressions_created_at", "email_suppressions", ["created_at"])
    if "sandbox_emails" not in tables:
        op.create_table("sandbox_emails", sa.Column("id", sa.String(32), primary_key=True), sa.Column("recipient", sa.String(200), nullable=False),
                        sa.Column("subject", sa.String(300), nullable=False), sa.Column("html", sa.Text(), nullable=False), sa.Column("text", sa.Text(), nullable=False),
                        sa.Column("newsletter_id", sa.String(32), sa.ForeignKey("newsletters.id"), nullable=True),
                        sa.Column("created_by", sa.String(32), sa.ForeignKey("users.id"), nullable=True), sa.Column("created_at", sa.DateTime(), nullable=False))
        op.create_index("ix_sandbox_emails_newsletter_id", "sandbox_emails", ["newsletter_id"])
        op.create_index("ix_sandbox_emails_created_at", "sandbox_emails", ["created_at"])


def downgrade() -> None:
    for table in ("sandbox_emails", "email_suppressions", "newsletter_templates"):
        op.drop_table(table)
    with op.batch_alter_table("newsletters") as t:
        t.drop_column("design")
        t.drop_column("blocks")
