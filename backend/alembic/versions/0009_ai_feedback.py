"""Staff ratings of AI replies.

Revision ID: 0009_ai_feedback
Revises: 0008_routing
"""
from alembic import op

from app.db.models import AIFeedback

revision = "0009_ai_feedback"
down_revision = "0008_routing"
branch_labels = None
depends_on = None


def upgrade() -> None:
    AIFeedback.__table__.create(op.get_bind(), checkfirst=True)


def downgrade() -> None:
    op.drop_table("ai_feedback")
