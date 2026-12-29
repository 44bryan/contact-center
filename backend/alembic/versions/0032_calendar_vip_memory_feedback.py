"""Feedback requests, message calendar, VIP profiles, patient memory."""
import sqlalchemy as sa
from alembic import op

revision = "0032_calendar_vip_memory"
down_revision = "0031_surgery_status"


def upgrade():
    names = sa.inspect(op.get_bind()).get_table_names()
    if "feedback_requests" not in names:
        op.create_table("feedback_requests", sa.Column("id", sa.String(32), primary_key=True), sa.Column("campaign_id", sa.String(32), sa.ForeignKey("campaigns.id"), nullable=False, index=True),
                        sa.Column("contact_id", sa.String(32), sa.ForeignKey("contacts.id"), nullable=False, index=True), sa.Column("status", sa.String(10), nullable=False, server_default="pending", index=True),
                        sa.Column("rating", sa.Integer()), sa.Column("answered_at", sa.DateTime()), sa.Column("created_at", sa.DateTime(), nullable=False))
    if "message_occasions" not in names:
        op.create_table("message_occasions", sa.Column("id", sa.String(32), primary_key=True), sa.Column("occasion_date", sa.Date(), nullable=False, index=True), sa.Column("kind", sa.String(12), nullable=False),
                        sa.Column("title_en", sa.String(160), nullable=False), sa.Column("title_fr", sa.String(160), nullable=False, server_default=""), sa.Column("text_en", sa.Text(), nullable=False),
                        sa.Column("text_fr", sa.Text(), nullable=False, server_default=""), sa.Column("status", sa.String(12), nullable=False, server_default="planned", index=True),
                        sa.Column("campaign_id", sa.String(32)), sa.Column("created_at", sa.DateTime(), nullable=False))
    if "vip_profiles" not in names:
        op.create_table("vip_profiles", sa.Column("id", sa.String(32), primary_key=True), sa.Column("contact_id", sa.String(32), sa.ForeignKey("contacts.id"), nullable=False, unique=True, index=True),
                        sa.Column("coordinator_user_id", sa.String(32), sa.ForeignKey("users.id")), sa.Column("note", sa.String(300), nullable=False, server_default=""),
                        sa.Column("created_by", sa.String(32)), sa.Column("created_at", sa.DateTime(), nullable=False))
    if "patient_memory" not in names:
        op.create_table("patient_memory", sa.Column("id", sa.String(32), primary_key=True), sa.Column("contact_id", sa.String(32), sa.ForeignKey("contacts.id"), nullable=False, unique=True, index=True),
                        sa.Column("facts", sa.JSON(), nullable=False), sa.Column("updated_at", sa.DateTime(), nullable=False))


def downgrade():
    for t in ("patient_memory", "vip_profiles", "message_occasions", "feedback_requests"):
        op.drop_table(t)
