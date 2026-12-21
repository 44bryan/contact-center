"""Make room for encrypted two-step secrets and encrypt them with the current key.

The column held 64 characters; an encrypted secret is longer. SQLite ignores the limit, PostgreSQL does not.
Safe to run twice. Fails without changing data if a stored secret cannot be decrypted.

Revision ID: 0003_mfa_secret
Revises: 0002_quality_review
"""
import sqlalchemy as sa
from alembic import op

from app.core.crypto import reencrypt_secrets

revision = "0003_mfa_secret"
down_revision = "0002_quality_review"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("users") as users:
        users.alter_column("mfa_secret", type_=sa.Text(), existing_type=sa.String(64), existing_nullable=True)
    reencrypt_secrets(op.get_bind())


def downgrade() -> None:
    pass  # The wider column and the encrypted values are readable by the earlier version too.
