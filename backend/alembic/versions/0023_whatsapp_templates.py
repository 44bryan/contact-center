"""WhatsApp template management: local drafts, Meta status, versions

Revision ID: 0023_whatsapp_templates
Revises: 0022_sessions
"""
import sqlalchemy as sa
from alembic import op

revision = "0023_whatsapp_templates"
down_revision = "0022_sessions"
branch_labels = depends_on = None

COLUMNS = [
    ("origin_status", sa.Column("origin_status", sa.String(20), nullable=False, server_default="LOCAL_DRAFT")),
    ("meta_status", sa.Column("meta_status", sa.String(40), nullable=True)),
    ("rejected_reason", sa.Column("rejected_reason", sa.Text(), nullable=False, server_default="")),
    ("buttons", sa.Column("buttons", sa.JSON(), nullable=False, server_default=sa.text("'[]'"))),
    ("variable_spec", sa.Column("variable_spec", sa.JSON(), nullable=False, server_default=sa.text("'[]'"))),
    ("version", sa.Column("version", sa.Integer(), nullable=False, server_default="1")),
    ("wording_approved", sa.Column("wording_approved", sa.Boolean(), nullable=False, server_default=sa.false())),
    ("wording_approved_by", sa.Column("wording_approved_by", sa.String(32), sa.ForeignKey("users.id", name="fk_whatsapp_templates_wording_approved_by"), nullable=True)),
    ("wording_approved_at", sa.Column("wording_approved_at", sa.DateTime(), nullable=True)),
    ("seed_key", sa.Column("seed_key", sa.String(80), nullable=True)),
    ("created_by", sa.Column("created_by", sa.String(32), sa.ForeignKey("users.id", name="fk_whatsapp_templates_created_by"), nullable=True)),
    ("submitted_by", sa.Column("submitted_by", sa.String(32), sa.ForeignKey("users.id", name="fk_whatsapp_templates_submitted_by"), nullable=True)),
    ("submitted_at", sa.Column("submitted_at", sa.DateTime(), nullable=True)),
    ("missing_at_meta", sa.Column("missing_at_meta", sa.Boolean(), nullable=False, server_default=sa.false())),
    ("availability_flag", sa.Column("availability_flag", sa.String(20), nullable=False, server_default="")),
    ("supersedes_id", sa.Column("supersedes_id", sa.String(32), nullable=True)),
    ("updated_at", sa.Column("updated_at", sa.DateTime(), nullable=True)),
]
# Rows that existed before this migration carry Meta's word in `status`.
BACKFILL = {"APPROVED": "APPROVED", "PENDING": "SUBMITTED", "REJECTED": "REJECTED", "PAUSED": "PAUSED", "DISABLED": "DISABLED"}


def upgrade() -> None:
    bind = op.get_bind()
    tables = set(sa.inspect(bind).get_table_names())
    if "whatsapp_templates" not in tables:
        return  # a fresh database is built from the models; nothing to extend
    have = {c["name"] for c in sa.inspect(bind).get_columns("whatsapp_templates")}
    fresh = [(n, c) for n, c in COLUMNS if n not in have]
    if fresh:
        with op.batch_alter_table("whatsapp_templates") as b:
            for _, col in fresh:
                b.add_column(col)
        if any(n == "origin_status" for n, _ in fresh):
            for old, new in BACKFILL.items():
                bind.execute(sa.text("UPDATE whatsapp_templates SET origin_status = :n WHERE UPPER(status) = :o"), {"n": new, "o": old})
            bind.execute(sa.text("UPDATE whatsapp_templates SET origin_status = 'LOCAL_DRAFT' WHERE UPPER(status) NOT IN ('APPROVED','PENDING','REJECTED','PAUSED','DISABLED')"))
    idx = {i["name"] for i in sa.inspect(bind).get_indexes("whatsapp_templates")}
    for col in ("origin_status", "seed_key"):
        if f"ix_whatsapp_templates_{col}" not in idx:
            op.create_index(f"ix_whatsapp_templates_{col}", "whatsapp_templates", [col])
    if "whatsapp_template_versions" not in tables:
        op.create_table(
            "whatsapp_template_versions",
            sa.Column("id", sa.String(32), primary_key=True),
            sa.Column("template_id", sa.String(32), sa.ForeignKey("whatsapp_templates.id"), nullable=False),
            sa.Column("version", sa.Integer(), nullable=False),
            sa.Column("snapshot", sa.JSON(), nullable=False, server_default=sa.text("'{}'")),
            sa.Column("state", sa.String(20), nullable=False, server_default="LOCAL_DRAFT"),
            sa.Column("note", sa.String(300), nullable=False, server_default=""),
            sa.Column("created_by", sa.String(32), sa.ForeignKey("users.id"), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.UniqueConstraint("template_id", "version", name="uq_wa_template_version"),
        )
        op.create_index("ix_whatsapp_template_versions_template_id", "whatsapp_template_versions", ["template_id"])
        op.create_index("ix_whatsapp_template_versions_created_at", "whatsapp_template_versions", ["created_at"])


def downgrade() -> None:
    bind = op.get_bind()
    if "whatsapp_template_versions" in set(sa.inspect(bind).get_table_names()):
        op.drop_table("whatsapp_template_versions")
    have = {c["name"] for c in sa.inspect(bind).get_columns("whatsapp_templates")}
    for col in ("origin_status", "seed_key"):
        if f"ix_whatsapp_templates_{col}" in {i["name"] for i in sa.inspect(bind).get_indexes("whatsapp_templates")}:
            op.drop_index(f"ix_whatsapp_templates_{col}", table_name="whatsapp_templates")
    with op.batch_alter_table("whatsapp_templates") as b:
        for name, _ in COLUMNS:
            if name in have:
                b.drop_column(name)
