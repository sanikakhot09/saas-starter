"""Create the initial SaaS starter schema.

Revision ID: 0001_initial_schema
Revises:
"""
from alembic import op
from sqlalchemy import inspect
from sqlalchemy.schema import CreateSchema, DropSchema

from app.db.base import Base
from app.modules.auth import models as auth_models
from app.modules.roles import models as role_models
from app.modules.sessions import models as session_models
from app.modules.settings import models as settings_models
from app.modules.users import models as user_models

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None

SCHEMAS = ("identity", "user_data", "configuration", "audit")


def _metadata_bind():
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        for schema in SCHEMAS:
            op.execute(CreateSchema(schema, if_not_exists=True))
    elif bind.dialect.name == "sqlite":
        bind = bind.execution_options(schema_translate_map={schema: None for schema in SCHEMAS})
    return bind


def upgrade() -> None:
    Base.metadata.create_all(bind=_metadata_bind())


def downgrade() -> None:
    bind = _metadata_bind()
    Base.metadata.drop_all(bind=bind)
    if bind.dialect.name == "postgresql":
        public_tables = set(inspect(bind).get_table_names(schema="public"))
        for table in reversed(Base.metadata.sorted_tables):
            if table.name in public_tables:
                op.drop_table(table.name, schema="public")
        for schema in reversed(SCHEMAS):
            op.execute(DropSchema(schema, if_exists=True))
