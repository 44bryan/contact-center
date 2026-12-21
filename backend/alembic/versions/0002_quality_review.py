"""Record who reviewed and who approved a quality evaluation.

Adds four empty columns to `qa_scorecards`. No existing value is changed. Safe to run on a database whose tables were
created at start-up instead of by Alembic, and safe to run twice.

Revision ID: 0002_quality_review
Revises: 0001_baseline
"""
import sqlalchemy as sa
from alembic import op

revision = "0002_quality_review"
down_revision = "0001_baseline"
branch_labels = None
depends_on = None

COLUMNS = {"reviewed_by": sa.String(32), "reviewed_at": sa.DateTime(), "approved_by": sa.String(32), "approved_at": sa.DateTime()}


def _present() -> set[str]:
    return {c["name"] for c in sa.inspect(op.get_bind()).get_columns("qa_scorecards")}


def upgrade() -> None:
    have = _present()
    for name, kind in COLUMNS.items():
        if name not in have:
            op.add_column("qa_scorecards", sa.Column(name, kind, nullable=True))


def downgrade() -> None:
    have = _present()
    for name in COLUMNS:
        if name in have:
            op.drop_column("qa_scorecards", name)
