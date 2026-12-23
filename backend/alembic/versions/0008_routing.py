"""Agent languages and skills, and when routing assigned a conversation.

Revision ID: 0008_routing
Revises: 0007_mailboxes
"""
import sqlalchemy as sa
from alembic import op

revision = "0008_routing"
down_revision = "0007_mailboxes"
branch_labels = None
depends_on = None

NEW = [("users", sa.Column("languages", sa.JSON(), nullable=False, server_default="[]")),
       ("users", sa.Column("skills", sa.JSON(), nullable=False, server_default="[]")),
       ("conversations", sa.Column("assigned_at", sa.DateTime(), nullable=True))]


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    for table_name, column in NEW:
        if column.name not in {c["name"] for c in inspector.get_columns(table_name)}:
            with op.batch_alter_table(table_name) as table:
                table.add_column(column.copy())


def downgrade() -> None:
    for table_name, column in NEW:
        with op.batch_alter_table(table_name) as table:
            table.drop_column(column.name)
