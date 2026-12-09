"""Baseline Agent-OS schema migration.

Revision ID: 0001_initial_schema
Revises: None
Create Date: 2026-11-27
"""

from alembic import op
from src.database.migrations.schema import init_all_tables, seed_builtin_workflows

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "sqlite":
        raw_conn = bind.connection.driver_connection
        init_all_tables(raw_conn)
        seed_builtin_workflows(raw_conn)


def downgrade() -> None:
    # Baseline schema; destructive drop is intentionally omitted for safety.
    pass
