"""Store role names directly on users.

Revision ID: 0003_user_role_name
Revises: 0002_model_schemas
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy import inspect

revision = "0003_user_role_name"
down_revision = "0002_model_schemas"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return

    columns = {column["name"] for column in inspect(bind).get_columns("users", schema="user_data")}
    if "role_id" not in columns:
        return
    if "role" in columns:
        raise RuntimeError("Cannot migrate users: both role and role_id columns already exist.")

    op.add_column("users", sa.Column("role", sa.String(length=32), nullable=True), schema="user_data")
    op.execute(
        sa.text(
            "UPDATE user_data.users AS users "
            "SET role = roles.name "
            "FROM identity.roles AS roles "
            "WHERE users.role_id = roles.id"
        )
    )

    inspector = inspect(bind)
    for foreign_key in inspector.get_foreign_keys("users", schema="user_data"):
        if foreign_key["constrained_columns"] == ["role_id"]:
            op.drop_constraint(foreign_key["name"], "users", schema="user_data", type_="foreignkey")
    for index in inspector.get_indexes("users", schema="user_data"):
        if index["column_names"] == ["role_id"]:
            op.drop_index(index["name"], table_name="users", schema="user_data")

    op.drop_column("users", "role_id", schema="user_data")
    op.alter_column("users", "role", nullable=False, schema="user_data")
    op.create_foreign_key(
        "fk_users_role_roles_name",
        "users",
        "roles",
        ["role"],
        ["name"],
        source_schema="user_data",
        referent_schema="identity",
        ondelete="RESTRICT",
    )
    op.create_index("ix_user_data_users_role", "users", ["role"], schema="user_data")


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return

    columns = {column["name"] for column in inspect(bind).get_columns("users", schema="user_data")}
    if "role" not in columns:
        return
    if "role_id" in columns:
        raise RuntimeError("Cannot downgrade users: both role and role_id columns already exist.")

    op.add_column("users", sa.Column("role_id", sa.Uuid(), nullable=True), schema="user_data")
    op.execute(
        sa.text(
            "UPDATE user_data.users AS users "
            "SET role_id = roles.id "
            "FROM identity.roles AS roles "
            "WHERE users.role = roles.name"
        )
    )

    inspector = inspect(bind)
    for foreign_key in inspector.get_foreign_keys("users", schema="user_data"):
        if foreign_key["constrained_columns"] == ["role"]:
            op.drop_constraint(foreign_key["name"], "users", schema="user_data", type_="foreignkey")
    for index in inspector.get_indexes("users", schema="user_data"):
        if index["column_names"] == ["role"]:
            op.drop_index(index["name"], table_name="users", schema="user_data")

    op.drop_column("users", "role", schema="user_data")
    op.alter_column("users", "role_id", nullable=False, schema="user_data")
    op.create_foreign_key(
        "fk_users_role_id_roles_id",
        "users",
        "roles",
        ["role_id"],
        ["id"],
        source_schema="user_data",
        referent_schema="identity",
        ondelete="RESTRICT",
    )
    op.create_index("ix_user_data_users_role_id", "users", ["role_id"], schema="user_data")
