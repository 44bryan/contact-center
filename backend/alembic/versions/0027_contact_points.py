"""More than one phone number or email address per patient."""
import sqlalchemy as sa
from alembic import op

revision = "0027_contact_points"
down_revision = "0026_approval_integrity"


def upgrade():
    if "contact_points" in sa.inspect(op.get_bind()).get_table_names():
        return
    op.create_table(
        "contact_points",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("contact_id", sa.String(32), sa.ForeignKey("contacts.id"), nullable=False, index=True),
        sa.Column("kind", sa.String(10), nullable=False),
        sa.Column("value", sa.String(200), nullable=False),
        sa.Column("label", sa.String(40), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime, nullable=False),
    )
    op.create_index("uq_contact_point_phone", "contact_points", ["value"], unique=True,
                    sqlite_where=sa.text("kind = 'phone'"), postgresql_where=sa.text("kind = 'phone'"))
    op.create_index("uq_contact_point_email", "contact_points", ["contact_id", "value"], unique=True,
                    sqlite_where=sa.text("kind = 'email'"), postgresql_where=sa.text("kind = 'email'"))


def downgrade():
    op.drop_table("contact_points")
