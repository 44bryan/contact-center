"""Workflow engine: published versions, waiting runs, approvals and once-only starts

Revision ID: 0015_workflow_engine
Revises: 0014_newsletter_studio
"""
import uuid
from datetime import datetime, timezone

import sqlalchemy as sa
from alembic import op

revision = "0015_workflow_engine"
down_revision = "0014_newsletter_studio"
branch_labels = depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    defs = {c["name"] for c in insp.get_columns("workflow_definitions")}
    runs = {c["name"] for c in insp.get_columns("workflow_runs")}
    with op.batch_alter_table("workflow_definitions") as t:
        if "published_version" not in defs:
            t.add_column(sa.Column("published_version", sa.Integer(), nullable=True))
    with op.batch_alter_table("workflow_runs") as t:
        for name, col in (("version", sa.Column("version", sa.Integer(), nullable=False, server_default="1")),
                          ("dedupe_key", sa.Column("dedupe_key", sa.String(200), nullable=True)),
                          ("state", sa.Column("state", sa.JSON(), nullable=False, server_default="{}")),
                          ("resume_at", sa.Column("resume_at", sa.DateTime(), nullable=True)),
                          ("is_test", sa.Column("is_test", sa.Boolean(), nullable=False, server_default=sa.false()))):
            if name not in runs:
                t.add_column(col)
    if "workflow_versions" not in insp.get_table_names():
        op.create_table(
            "workflow_versions", sa.Column("id", sa.String(32), primary_key=True),
            sa.Column("workflow_id", sa.String(32), sa.ForeignKey("workflow_definitions.id"), nullable=False),
            sa.Column("number", sa.Integer(), nullable=False), sa.Column("trigger_type", sa.String(40), nullable=False),
            sa.Column("trigger_config", sa.JSON(), nullable=False), sa.Column("nodes", sa.JSON(), nullable=False),
            sa.Column("edges", sa.JSON(), nullable=False), sa.Column("note", sa.String(300), nullable=False, server_default=""),
            sa.Column("published_by", sa.String(32), sa.ForeignKey("users.id"), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.UniqueConstraint("workflow_id", "number", name="uq_workflow_version"))
        op.create_index("ix_workflow_versions_workflow_id", "workflow_versions", ["workflow_id"])
        op.create_index("ix_workflow_versions_created_at", "workflow_versions", ["created_at"])
    if "ix_workflow_runs_resume_at" not in {i["name"] for i in sa.inspect(bind).get_indexes("workflow_runs")}:
        op.create_index("ix_workflow_runs_resume_at", "workflow_runs", ["resume_at"])
    if "uq_workflow_run_once" not in {i["name"] for i in sa.inspect(bind).get_unique_constraints("workflow_runs")}:
        with op.batch_alter_table("workflow_runs") as t:
            t.create_unique_constraint("uq_workflow_run_once", ["workflow_id", "dedupe_key"])
    # A workflow that was already published keeps running: its current steps become the first kept version.
    rows = bind.execute(sa.text("select id, trigger_type, trigger_config, nodes, edges, version from workflow_definitions "
                                "where status in ('published','paused') and published_version is null")).mappings().all()
    for row in rows:
        number = int(row["version"] or 1)
        bind.execute(sa.text("insert into workflow_versions (id, workflow_id, number, trigger_type, trigger_config, nodes, edges, note, created_at) "
                             "values (:i,:w,:n,:tt,:tc,:no,:ed,:note,:at)"),
                     {"i": uuid.uuid4().hex, "w": row["id"], "n": number, "tt": row["trigger_type"], "tc": row["trigger_config"],
                      "no": row["nodes"], "ed": row["edges"], "note": "Kept when the workflow engine was introduced",
                      "at": datetime.now(timezone.utc).replace(tzinfo=None)})
        bind.execute(sa.text("update workflow_definitions set published_version=:n where id=:i"), {"n": number, "i": row["id"]})


def downgrade() -> None:
    with op.batch_alter_table("workflow_runs") as t:
        t.drop_constraint("uq_workflow_run_once", type_="unique")
    op.drop_index("ix_workflow_runs_resume_at", table_name="workflow_runs")
    with op.batch_alter_table("workflow_runs") as t:
        for c in ("is_test", "resume_at", "state", "dedupe_key", "version"):
            t.drop_column(c)
    op.drop_index("ix_workflow_versions_created_at", table_name="workflow_versions")
    op.drop_index("ix_workflow_versions_workflow_id", table_name="workflow_versions")
    op.drop_table("workflow_versions")
    with op.batch_alter_table("workflow_definitions") as t:
        t.drop_column("published_version")
