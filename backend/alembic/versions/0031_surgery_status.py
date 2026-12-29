"""Surgery status tracker, status look-ups and update notices."""
import sqlalchemy as sa
from alembic import op

revision = "0031_surgery_status"
down_revision = "0030_optical_orders"


def upgrade():
    names = sa.inspect(op.get_bind()).get_table_names()
    if "surgery_cases" not in names:
        op.create_table("surgery_cases", sa.Column("id", sa.String(32), primary_key=True), sa.Column("ref", sa.String(20), nullable=False, unique=True, index=True),
                        sa.Column("ehr_number", sa.String(40), nullable=False, index=True), sa.Column("date_of_birth", sa.Date(), nullable=False),
                        sa.Column("patient_name", sa.String(160), nullable=False), sa.Column("contact_id", sa.String(32), sa.ForeignKey("contacts.id"), index=True),
                        sa.Column("procedure", sa.String(200), nullable=False), sa.Column("status", sa.String(15), nullable=False, server_default="enquiry", index=True),
                        sa.Column("scheduled_at", sa.DateTime()), sa.Column("patient_note", sa.Text(), nullable=False, server_default=""),
                        sa.Column("staff_note", sa.Text(), nullable=False, server_default=""), sa.Column("is_synthetic", sa.Boolean(), nullable=False, server_default=sa.false()),
                        sa.Column("created_by", sa.String(32), sa.ForeignKey("users.id")), sa.Column("created_at", sa.DateTime(), nullable=False), sa.Column("updated_at", sa.DateTime(), nullable=False))
    if "status_lookups" not in names:
        op.create_table("status_lookups", sa.Column("id", sa.String(32), primary_key=True), sa.Column("contact_id", sa.String(32), sa.ForeignKey("contacts.id"), nullable=False, index=True),
                        sa.Column("ok", sa.Boolean(), nullable=False), sa.Column("case_ids", sa.JSON(), nullable=False), sa.Column("created_at", sa.DateTime(), nullable=False))
    if "update_notices" not in names:
        op.create_table("update_notices", sa.Column("id", sa.String(32), primary_key=True), sa.Column("kind", sa.String(12), nullable=False), sa.Column("entity_id", sa.String(32), nullable=False, index=True),
                        sa.Column("contact_id", sa.String(32), sa.ForeignKey("contacts.id"), index=True), sa.Column("patient_name", sa.String(160), nullable=False, server_default=""),
                        sa.Column("text_en", sa.Text(), nullable=False, server_default=""), sa.Column("text_fr", sa.Text(), nullable=False, server_default=""),
                        sa.Column("status", sa.String(10), nullable=False, server_default="pending", index=True), sa.Column("decided_by", sa.String(32)),
                        sa.Column("decided_at", sa.DateTime()), sa.Column("created_at", sa.DateTime(), nullable=False))


def downgrade():
    op.drop_table("update_notices")
    op.drop_table("status_lookups")
    op.drop_table("surgery_cases")
