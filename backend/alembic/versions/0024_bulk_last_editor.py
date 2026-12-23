"""Who last changed the content of a campaign, newsletter or broadcast, so that person can never be its reviewer or approver

Revision ID: 0024_bulk_last_editor
Revises: 0023_whatsapp_templates
"""
import sqlalchemy as sa
from alembic import op

revision = "0024_bulk_last_editor"
down_revision = "0023_whatsapp_templates"
branch_labels = depends_on = None

TABLES = ("campaigns", "newsletters", "whatsapp_broadcasts")


def upgrade() -> None:
    for t in TABLES:
        if "last_edited_by" not in {c["name"] for c in sa.inspect(op.get_bind()).get_columns(t)}:
            with op.batch_alter_table(t) as b:
                b.add_column(sa.Column("last_edited_by", sa.String(32), sa.ForeignKey("users.id", name=f"fk_{t}_last_edited_by"), nullable=True))


def downgrade() -> None:
    for t in TABLES:
        if "last_edited_by" in {c["name"] for c in sa.inspect(op.get_bind()).get_columns(t)}:
            with op.batch_alter_table(t) as b:
                b.drop_column("last_edited_by")
