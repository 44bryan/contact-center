"""Patient records that can be edited and merged, and follow-up tasks

Revision ID: 0013_patients_tasks
Revises: 0012_message_media
"""
import sqlalchemy as sa
from alembic import op

revision = "0013_patients_tasks"
down_revision = "0012_message_media"
branch_labels = depends_on = None


def upgrade() -> None:
    insp = sa.inspect(op.get_bind())
    have = {c["name"] for c in insp.get_columns("contacts")}
    with op.batch_alter_table("contacts") as t:
        if "preferred_channel" not in have:
            t.add_column(sa.Column("preferred_channel", sa.String(12), nullable=False, server_default=""))
        if "notes" not in have:
            t.add_column(sa.Column("notes", sa.Text(), nullable=False, server_default=""))
        if "merged_into_id" not in have:
            t.add_column(sa.Column("merged_into_id", sa.String(32), nullable=True))
            t.create_foreign_key("fk_contacts_merged_into", "contacts", ["merged_into_id"], ["id"])
            t.create_index("ix_contacts_merged_into_id", ["merged_into_id"])
        if "merged_phone" not in have:
            t.add_column(sa.Column("merged_phone", sa.String(40), nullable=True))
            t.create_index("ix_contacts_merged_phone", ["merged_phone"])
        if "merge_snapshot" not in have:
            t.add_column(sa.Column("merge_snapshot", sa.JSON(), nullable=False, server_default="{}"))
    if "follow_up_tasks" in insp.get_table_names():
        return
    op.create_table(
        "follow_up_tasks",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("detail", sa.Text(), nullable=False, server_default=""),
        sa.Column("kind", sa.String(20), nullable=False, server_default="follow_up"),
        sa.Column("status", sa.String(12), nullable=False, server_default="open"),
        sa.Column("priority", sa.String(10), nullable=False, server_default="normal"),
        sa.Column("due_at", sa.DateTime(), nullable=True),
        sa.Column("remind_at", sa.DateTime(), nullable=True),
        sa.Column("reminded_at", sa.DateTime(), nullable=True),
        sa.Column("escalated_at", sa.DateTime(), nullable=True),
        sa.Column("recurrence", sa.String(10), nullable=False, server_default="none"),
        sa.Column("recur_until", sa.DateTime(), nullable=True),
        sa.Column("parent_id", sa.String(32), nullable=True),
        sa.Column("assigned_user_id", sa.String(32), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_by", sa.String(32), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("department_id", sa.String(32), sa.ForeignKey("departments.id"), nullable=True),
        sa.Column("contact_id", sa.String(32), sa.ForeignKey("contacts.id"), nullable=True),
        sa.Column("conversation_id", sa.String(32), sa.ForeignKey("conversations.id"), nullable=True),
        sa.Column("appointment_id", sa.String(32), sa.ForeignKey("appointments.id"), nullable=True, unique=True),
        sa.Column("ticket_id", sa.String(32), sa.ForeignKey("tickets.id"), nullable=True),
        sa.Column("outcome", sa.Text(), nullable=False, server_default=""),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.Column("completed_by", sa.String(32), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("history", sa.JSON(), nullable=False),
        sa.Column("is_synthetic", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    for col in ("status", "due_at", "parent_id", "assigned_user_id", "contact_id", "conversation_id", "created_at"):
        op.create_index(f"ix_follow_up_tasks_{col}", "follow_up_tasks", [col])


def downgrade() -> None:
    op.drop_table("follow_up_tasks")
    existing = {i["name"] for i in sa.inspect(op.get_bind()).get_indexes("contacts")}
    with op.batch_alter_table("contacts") as t:
        for name in ("ix_contacts_merged_phone", "ix_contacts_merged_into_id"):
            if name in existing:
                t.drop_index(name)
    with op.batch_alter_table("contacts") as t:
        for col in ("merge_snapshot", "merged_phone", "merged_into_id", "notes", "preferred_channel"):
            t.drop_column(col)
