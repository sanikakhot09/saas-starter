"""Move model tables into their designated PostgreSQL schemas.

Revision ID: 0002_model_schemas
Revises: 0001_initial_schema
"""
from alembic import op
from sqlalchemy import inspect
from sqlalchemy.schema import CreateSchema

from app.db.base import Base
from app.modules.auth import models as auth_models
from app.modules.roles import models as role_models
from app.modules.sessions import models as session_models
from app.modules.settings import models as settings_models
from app.modules.users import models as user_models

revision = "0002_model_schemas"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None

SCHEMA_TABLES = {
    "identity": (
        "roles",
        "user_sessions",
        "refresh_token_records",
        "password_reset_tokens",
        "email_verification_tokens",
    ),
    "user_data": ("users", "user_preferences"),
    "configuration": ("system_settings",),
    "audit": ("audit_logs",),
}


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return

    for schema in SCHEMA_TABLES:
        op.execute(CreateSchema(schema, if_not_exists=True))

    inspector = inspect(bind)
    public_tables = set(inspector.get_table_names(schema="public"))
    for schema, tables in SCHEMA_TABLES.items():
        schema_tables = set(inspector.get_table_names(schema=schema))
        for table in tables:
            if table in public_tables and table in schema_tables:
                raise RuntimeError(f"Table exists in both public and {schema}: {table}")
            if table in public_tables:
                op.execute(f"ALTER TABLE public.{table} SET SCHEMA {schema}")

    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return

    inspector = inspect(bind)
    public_tables = set(inspector.get_table_names(schema="public"))
    for schema, tables in reversed(tuple(SCHEMA_TABLES.items())):
        schema_tables = set(inspector.get_table_names(schema=schema))
        for table in tables:
            if table in schema_tables and table in public_tables:
                raise RuntimeError(f"Table exists in both {schema} and public: {table}")
            if table in schema_tables:
                op.execute(f"ALTER TABLE {schema}.{table} SET SCHEMA public")
