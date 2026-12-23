"""Maker-checker approval for bulk messages: who submitted, reviewed, approved and scheduled, the approved content fingerprint, and a history table

Revision ID: 0021_campaign_approvals
Revises: 0020_cost_entries

Data change: newsletters waiting in "review" become "pending_approval", and anything "approved" or "scheduled" (not yet running) goes back to
"pending_approval" so that no earlier single-person approval can send a message. Nothing is deleted.
"""
import sqlalchemy as sa
from alembic import op

revision = "0021_campaign_approvals"
down_revision = "0020_cost_entries"
branch_labels = depends_on = None

TABLES = ("campaigns", "newsletters", "whatsapp_broadcasts")


def _cols(table: str) -> set[str]:
    return {c["name"] for c in sa.inspect(op.get_bind()).get_columns(table)}


def upgrade() -> None:
    insp = sa.inspect(op.get_bind())
    for t in TABLES:
        have = _cols(t)
        for name in ("submitted_by", "reviewed_by", "scheduled_by"):
            if name not in have:
                with op.batch_alter_table(t) as b:
                    b.add_column(sa.Column(name, sa.String(32), sa.ForeignKey("users.id", name=f"fk_{t}_{name}"), nullable=True))
        if "approved_at" not in have:
            op.add_column(t, sa.Column("approved_at", sa.DateTime(), nullable=True))
        if "approved_hash" not in have:
            op.add_column(t, sa.Column("approved_hash", sa.String(64), nullable=False, server_default=""))
        if "rejection_comment" not in have:
            op.add_column(t, sa.Column("rejection_comment", sa.Text(), nullable=False, server_default=""))
    if "last_edited_by" not in _cols("workflow_definitions"):
        with op.batch_alter_table("workflow_definitions") as b:
            b.add_column(sa.Column("last_edited_by", sa.String(32), sa.ForeignKey("users.id", name="fk_workflow_definitions_last_edited_by"), nullable=True))
    if "approval_events" not in set(insp.get_table_names()):
        op.create_table("approval_events", sa.Column("id", sa.String(32), primary_key=True), sa.Column("entity_type", sa.String(20), nullable=False),
                        sa.Column("entity_id", sa.String(32), nullable=False), sa.Column("action", sa.String(30), nullable=False),
                        sa.Column("actor_id", sa.String(32), sa.ForeignKey("users.id"), nullable=True), sa.Column("comment", sa.Text(), nullable=False, server_default=""),
                        sa.Column("content_hash", sa.String(64), nullable=False, server_default=""), sa.Column("from_status", sa.String(30), nullable=False, server_default=""),
                        sa.Column("to_status", sa.String(30), nullable=False, server_default=""), sa.Column("created_at", sa.DateTime(), nullable=False))
        for c in ("entity_type", "entity_id", "created_at"):
            op.create_index(f"ix_approval_events_{c}", "approval_events", [c])
    op.execute("UPDATE newsletters SET status = 'pending_approval' WHERE status = 'review'")
    for t in TABLES:
        op.execute(f"UPDATE {t} SET status = 'pending_approval' WHERE status IN ('approved', 'scheduled') AND (approved_hash = '' OR approved_hash IS NULL)")


def downgrade() -> None:
    op.drop_table("approval_events")
    with op.batch_alter_table("workflow_definitions") as b:
        b.drop_column("last_edited_by")
    for t in TABLES:
        with op.batch_alter_table(t) as b:
            for name in ("rejection_comment", "approved_hash", "approved_at", "scheduled_by", "reviewed_by", "submitted_by"):
                b.drop_column(name)
