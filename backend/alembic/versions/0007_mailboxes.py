"""Shared mailboxes, threads, attachments, and the extra columns on email messages.

Keeps every existing message and gives each its own thread. Safe to run on a database whose new tables were already
created at start-up, and safe to run twice.

Revision ID: 0007_mailboxes
Revises: 0006_email
"""
import sqlalchemy as sa
from alembic import op

from app.db.models import EmailAttachment, EmailThread, Mailbox

revision = "0007_mailboxes"
down_revision = "0006_email"
branch_labels = None
depends_on = None

NEW = [
    sa.Column("thread_id", sa.String(32), nullable=True), sa.Column("direction", sa.String(3), nullable=False, server_default="out"),
    sa.Column("from_address", sa.String(200), nullable=False, server_default=""), sa.Column("cc", sa.JSON(), nullable=False, server_default="[]"),
    sa.Column("bcc", sa.JSON(), nullable=False, server_default="[]"), sa.Column("message_id", sa.String(300), nullable=False, server_default=""),
    sa.Column("in_reply_to", sa.String(300), nullable=False, server_default=""), sa.Column("schedule_at", sa.DateTime(), nullable=True),
    sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"), sa.Column("sent_at", sa.DateTime(), nullable=True),
]


def upgrade() -> None:
    bind = op.get_bind()
    for model in (Mailbox, EmailThread, EmailAttachment):
        model.__table__.create(bind, checkfirst=True)
    columns = {c["name"]: c for c in sa.inspect(bind).get_columns("email_messages")}
    with op.batch_alter_table("email_messages") as table:
        for column in NEW:
            if column.name not in columns:
                table.add_column(column.copy())
        if not columns["contact_id"]["nullable"]:
            table.alter_column("contact_id", existing_type=sa.String(32), nullable=True)
        if not columns["created_by"]["nullable"]:
            table.alter_column("created_by", existing_type=sa.String(32), nullable=True)
    bind.execute(sa.text(
        "INSERT INTO email_threads (id, contact_id, subject, status, category, tags, unread, last_at, created_by, created_at) "
        "SELECT id, contact_id, subject, 'open', '', '[]', :no, created_at, created_by, created_at FROM email_messages "
        "WHERE thread_id IS NULL"), {"no": False})
    bind.execute(sa.text("UPDATE email_messages SET thread_id = id WHERE thread_id IS NULL"))


def downgrade() -> None:
    op.drop_table("email_attachments")  # threads and columns are left: dropping them would lose messages
