"""Use unique usernames for user foreign-key values.

Revision ID: 0004_username_references
Revises: 0003_user_role_name
"""
import re
import unicodedata

import sqlalchemy as sa
from alembic import op
from sqlalchemy import inspect

revision = "0004_username_references"
down_revision = "0003_user_role_name"
branch_labels = None
depends_on = None

USER_REFERENCES = (
    ("user_data", "user_preferences", "user_id", "CASCADE", "ix_user_data_user_preferences_user_id", True, False),
    ("user_data", "user_sessions", "user_id", "CASCADE", "ix_user_data_user_sessions_user_id", False, False),
    ("identity", "user_sessions", "user_id", "CASCADE", "ix_identity_user_sessions_user_id", False, False),
    ("identity", "password_reset_tokens", "user_id", "CASCADE", "ix_identity_password_reset_tokens_user_id", False, False),
    ("identity", "email_verification_tokens", "user_id", "CASCADE", "ix_identity_email_verification_tokens_user_id", False, False),
    ("configuration", "system_settings", "updated_by", "SET NULL", None, False, True),
    ("audit", "audit_logs", "user_id", "SET NULL", "ix_audit_audit_logs_user_id", False, True),
)


def _username_base(full_name: str) -> str:
    normalized = unicodedata.normalize("NFKD", full_name).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "-", normalized.lower()).strip("-")[:64].rstrip("-") or "user"


def _backfill_usernames(bind) -> None:
    rows = bind.execute(
        sa.text("SELECT id, full_name FROM user_data.users ORDER BY id")
    ).all()
    used: set[str] = set()
    for user_id, full_name in rows:
        base = _username_base(full_name)
        candidate = base
        suffix = 2
        while candidate in used:
            ending = f"-{suffix}"
            candidate = f"{base[:64 - len(ending)].rstrip('-')}{ending}"
            suffix += 1
        used.add(candidate)
        bind.execute(
            sa.text("UPDATE user_data.users SET username = :username WHERE id = :user_id"),
            {"username": candidate, "user_id": user_id},
        )


def _drop_reference_objects(bind, schema: str, table: str, column: str) -> None:
    inspector = inspect(bind)
    for foreign_key in inspector.get_foreign_keys(table, schema=schema):
        if foreign_key["constrained_columns"] == [column] and foreign_key["name"]:
            op.drop_constraint(foreign_key["name"], table, schema=schema, type_="foreignkey")

    inspector = inspect(bind)
    for constraint in inspector.get_unique_constraints(table, schema=schema):
        if constraint["column_names"] == [column] and constraint["name"]:
            op.drop_constraint(constraint["name"], table, schema=schema, type_="unique")

    inspector = inspect(bind)
    for index in inspector.get_indexes(table, schema=schema):
        if index["column_names"] == [column]:
            op.drop_index(index["name"], table_name=table, schema=schema)


def _replace_reference(
    bind,
    *,
    schema: str,
    table: str,
    column: str,
    destination_column: str,
    destination_type,
    ondelete: str,
    index_name: str | None,
    unique_index: bool,
    nullable: bool,
) -> None:
    if table not in set(inspect(bind).get_table_names(schema=schema)):
        return
    inspector = inspect(bind)
    columns = {item["name"] for item in inspector.get_columns(table, schema=schema)}
    if column not in columns:
        return

    _drop_reference_objects(bind, schema, table, column)
    temporary_column = f"{column}_new"
    if temporary_column in columns:
        raise RuntimeError(f"Unexpected temporary column {schema}.{table}.{temporary_column}")
    op.add_column(table, sa.Column(temporary_column, destination_type, nullable=True), schema=schema)
    source_column = "id" if destination_column == "username" else "username"
    op.execute(
        sa.text(
            f"UPDATE {schema}.{table} AS ref "
            f"SET {temporary_column} = users.{destination_column} "
            f"FROM user_data.users AS users "
            f"WHERE ref.{column} = users.{source_column}"
        )
    )
    missing = bind.scalar(
        sa.text(
            f"SELECT count(*) FROM {schema}.{table} "
            f"WHERE {column} IS NOT NULL AND {temporary_column} IS NULL"
        )
    )
    if missing:
        raise RuntimeError(f"Could not migrate {missing} references in {schema}.{table}.{column}")
    op.drop_column(table, column, schema=schema)
    op.alter_column(
        table,
        temporary_column,
        new_column_name=column,
        schema=schema,
        nullable=nullable,
    )
    op.create_foreign_key(
        f"fk_{table}_{column}_users_{'username' if destination_column == 'username' else 'id'}",
        table,
        "users",
        [column],
        [destination_column],
        source_schema=schema,
        referent_schema="user_data",
        ondelete=ondelete,
    )
    if index_name:
        op.create_index(index_name, table, [column], unique=unique_index, schema=schema)


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return

    columns = {column["name"] for column in inspect(bind).get_columns("users", schema="user_data")}
    if "username" in columns:
        return

    op.add_column("users", sa.Column("username", sa.String(length=64), nullable=True), schema="user_data")
    _backfill_usernames(bind)
    op.alter_column("users", "username", nullable=False, schema="user_data")
    op.create_index("ix_user_data_users_username", "users", ["username"], unique=True, schema="user_data")

    for schema, table, column, ondelete, index_name, unique_index, nullable in USER_REFERENCES:
        _replace_reference(
            bind,
            schema=schema,
            table=table,
            column=column,
            destination_column="username",
            destination_type=sa.String(length=64),
            ondelete=ondelete,
            index_name=index_name,
            unique_index=unique_index,
            nullable=nullable,
        )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return

    for schema, table, column, ondelete, index_name, unique_index, nullable in USER_REFERENCES:
        _replace_reference(
            bind,
            schema=schema,
            table=table,
            column=column,
            destination_column="id",
            destination_type=sa.Uuid(),
            ondelete=ondelete,
            index_name=index_name,
            unique_index=unique_index,
            nullable=nullable,
        )

    inspector = inspect(bind)
    for index in inspector.get_indexes("users", schema="user_data"):
        if index["column_names"] == ["username"]:
            op.drop_index(index["name"], table_name="users", schema="user_data")
    op.drop_column("users", "username", schema="user_data")
