"""Optical shop orders."""
import sqlalchemy as sa
from alembic import op

revision = "0030_optical_orders"
down_revision = "0029_pins_stars"


def upgrade():
    if "optical_orders" in sa.inspect(op.get_bind()).get_table_names():
        return
    op.create_table("optical_orders", sa.Column("id", sa.String(32), primary_key=True), sa.Column("ref", sa.String(20), nullable=False, unique=True, index=True),
                    sa.Column("contact_id", sa.String(32), sa.ForeignKey("contacts.id"), nullable=False, index=True),
                    sa.Column("patient_name", sa.String(120), nullable=False), sa.Column("description", sa.String(300), nullable=False, server_default=""),
                    sa.Column("status", sa.String(15), nullable=False, server_default="received", index=True), sa.Column("expected_on", sa.Date()),
                    sa.Column("ready_at", sa.DateTime()), sa.Column("collected_at", sa.DateTime()), sa.Column("notified_at", sa.DateTime()),
                    sa.Column("is_synthetic", sa.Boolean(), nullable=False, server_default=sa.false()), sa.Column("created_by", sa.String(32), sa.ForeignKey("users.id")),
                    sa.Column("created_at", sa.DateTime(), nullable=False), sa.Column("updated_at", sa.DateTime(), nullable=False))


def downgrade():
    op.drop_table("optical_orders")
