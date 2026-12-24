"""Prevent ambiguous template lookups and mutation of historical decisions."""
import sqlalchemy as sa
from alembic import op

revision = "0026_approval_integrity"
down_revision = "0025_template_claims"
TABLES = ("approval_events", "workflow_versions")


def upgrade():
    conn = op.get_bind()
    if conn.execute(sa.text("SELECT 1 FROM whatsapp_templates GROUP BY name, language HAVING count(*) > 1 LIMIT 1")).first():
        raise RuntimeError("Duplicate WhatsApp template names per language. Reconcile with Meta before migration.")
    if not any(i["name"] == "uq_wa_name_language" for i in sa.inspect(conn).get_indexes("whatsapp_templates")):
        op.create_index("uq_wa_name_language", "whatsapp_templates", ["name", "language"], unique=True)
    if conn.dialect.name == "postgresql":
        op.execute("""CREATE FUNCTION micei_immutable_decision() RETURNS trigger LANGUAGE plpgsql AS $$
                       BEGIN RAISE EXCEPTION 'Immutable decision'; END; $$""")
        for table in TABLES:
            op.execute(f"CREATE TRIGGER immutable_decision BEFORE UPDATE OR DELETE ON {table} FOR EACH ROW EXECUTE FUNCTION micei_immutable_decision()")
    elif conn.dialect.name == "sqlite":
        for table in TABLES:
            for action in ("UPDATE", "DELETE"):
                op.execute(f"CREATE TRIGGER protect_{table}_{action} BEFORE {action} ON {table} BEGIN SELECT RAISE(ABORT, 'Immutable decision'); END")


def downgrade():
    if op.get_bind().dialect.name == "postgresql":
        for table in TABLES:
            op.execute(f"DROP TRIGGER immutable_decision ON {table}")
        op.execute("DROP FUNCTION micei_immutable_decision()")
    elif op.get_bind().dialect.name == "sqlite":
        for table in TABLES:
            for action in ("UPDATE", "DELETE"):
                op.execute(f"DROP TRIGGER protect_{table}_{action}")
    op.drop_index("uq_wa_name_language", table_name="whatsapp_templates")
