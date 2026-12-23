"""Force a new password after an administrator's reset

Revision ID: 0011_password_reset
Revises: 0010_appearance
"""
import sqlalchemy as sa
from alembic import op

revision = "0011_password_reset"
down_revision = "0010_appearance"
branch_labels = depends_on = None


def upgrade() -> None:
    if "must_change_password" not in {c["name"] for c in sa.inspect(op.get_bind()).get_columns("users")}:
        op.add_column("users", sa.Column("must_change_password", sa.Boolean(), nullable=False, server_default=sa.false()))


def downgrade() -> None:
    with op.batch_alter_table("users") as users:
        users.drop_column("must_change_password")
