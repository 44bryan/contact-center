"""Data governance: retention policies, holds, data requests and controlled disposal runs

Revision ID: 0017_data_governance
Revises: 0016_workforce
"""
import sqlalchemy as sa
from alembic import op

revision = "0017_data_governance"
down_revision = "0016_workforce"
branch_labels = depends_on = None


def _user(name, nullable=True):
    return sa.Column(name, sa.String(32), sa.ForeignKey("users.id"), nullable=nullable)


def upgrade() -> None:
    have = set(sa.inspect(op.get_bind()).get_table_names())
    if "retention_policies" not in have:
        op.create_table("retention_policies", sa.Column("id", sa.String(32), primary_key=True), sa.Column("category", sa.String(30), nullable=False),
                        sa.Column("name", sa.String(160), nullable=False), sa.Column("retention_days", sa.Integer(), nullable=False), sa.Column("basis", sa.Text(), nullable=False),
                        sa.Column("status", sa.String(10), nullable=False), _user("created_by"), _user("approved_by"), sa.Column("approved_at", sa.DateTime(), nullable=True),
                        sa.Column("created_at", sa.DateTime(), nullable=False))
        for c in ("category", "status", "created_at"):
            op.create_index(f"ix_retention_policies_{c}", "retention_policies", [c])
    if "retention_holds" not in have:
        op.create_table("retention_holds", sa.Column("id", sa.String(32), primary_key=True), sa.Column("scope", sa.String(12), nullable=False),
                        sa.Column("subject_id", sa.String(32), nullable=False), sa.Column("reason", sa.String(300), nullable=False), sa.Column("active", sa.Boolean(), nullable=False),
                        _user("placed_by"), _user("released_by"), sa.Column("released_at", sa.DateTime(), nullable=True), sa.Column("created_at", sa.DateTime(), nullable=False))
        for c in ("subject_id", "active", "created_at"):
            op.create_index(f"ix_retention_holds_{c}", "retention_holds", [c])
    if "data_requests" not in have:
        op.create_table("data_requests", sa.Column("id", sa.String(32), primary_key=True), sa.Column("ref", sa.String(20), nullable=False),
                        sa.Column("kind", sa.String(12), nullable=False), sa.Column("contact_id", sa.String(32), sa.ForeignKey("contacts.id"), nullable=False),
                        sa.Column("status", sa.String(12), nullable=False), sa.Column("requester_note", sa.Text(), nullable=False, server_default=""),
                        sa.Column("correction", sa.JSON(), nullable=False), sa.Column("identity_method", sa.String(60), nullable=False, server_default=""),
                        _user("identity_checked_by"), sa.Column("identity_checked_at", sa.DateTime(), nullable=True), sa.Column("due_at", sa.DateTime(), nullable=True),
                        _user("created_by"), _user("decided_by"), sa.Column("decided_at", sa.DateTime(), nullable=True), sa.Column("decision_note", sa.Text(), nullable=False, server_default=""),
                        sa.Column("completed_at", sa.DateTime(), nullable=True), sa.Column("result", sa.JSON(), nullable=False), sa.Column("created_at", sa.DateTime(), nullable=False))
        for c in ("contact_id", "status", "due_at", "created_at"):
            op.create_index(f"ix_data_requests_{c}", "data_requests", [c])
        op.create_index("ix_data_requests_ref", "data_requests", ["ref"], unique=True)
    if "disposal_runs" not in have:
        op.create_table("disposal_runs", sa.Column("id", sa.String(32), primary_key=True), sa.Column("policy_id", sa.String(32), sa.ForeignKey("retention_policies.id"), nullable=False),
                        sa.Column("status", sa.String(10), nullable=False), sa.Column("preview", sa.JSON(), nullable=False), sa.Column("result", sa.JSON(), nullable=False),
                        _user("created_by"), _user("approved_by"), sa.Column("approved_at", sa.DateTime(), nullable=True), sa.Column("executed_at", sa.DateTime(), nullable=True),
                        sa.Column("created_at", sa.DateTime(), nullable=False))
        for c in ("policy_id", "status", "created_at"):
            op.create_index(f"ix_disposal_runs_{c}", "disposal_runs", [c])


def downgrade() -> None:
    for t in ("disposal_runs", "data_requests", "retention_holds", "retention_policies"):
        op.drop_table(t)
