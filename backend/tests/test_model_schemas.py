import pytest
from pydantic import ValidationError
from app.db.base import Base
from app.db.session import _async_url
from app.modules.auth.schemas import RegisterRequest
from app.modules.auth import models as auth_models
from app.modules.roles import models as role_models
from app.modules.sessions import models as session_models
from app.modules.settings import models as settings_models
from app.modules.users import models as user_models
from sqlalchemy import String
from sqlalchemy.engine import URL


def test_register_request_rejects_mismatched_password_confirmation():
    with pytest.raises(ValidationError, match="Password and confirm password must match"):
        RegisterRequest(
            full_name="Mismatched Password",
            email="mismatched-password@example.com",
            password="LongEnoughPassword123",
            confirm_password="DifferentPassword123",
        )


def test_all_models_are_assigned_to_their_database_schemas():
    expected = {
        "identity": {
            "roles",
            "refresh_token_records",
            "password_reset_tokens",
            "email_verification_tokens",
        },
        "user_data": {"users", "user_preferences", "user_sessions"},
        "configuration": {"system_settings"},
        "audit": {"audit_logs"},
    }
    actual = {}
    for table in Base.metadata.tables.values():
        actual.setdefault(table.schema, set()).add(table.name)
        for foreign_key in table.foreign_keys:
            foreign_key.column

    assert actual == expected


def test_user_role_column_stores_role_name():
    users = Base.metadata.tables["user_data.users"]

    assert "role" in users.c
    assert "role_id" not in users.c
    role_foreign_key = next(iter(users.c.role.foreign_keys))
    assert role_foreign_key.target_fullname == "identity.roles.name"


def test_user_references_store_unique_usernames():
    users = Base.metadata.tables["user_data.users"]
    assert isinstance(users.c.username.type, String)
    assert users.c.username.unique is True
    assert users.c.username.index is True

    references = (
        ("user_data.user_preferences", "user_id"),
        ("user_data.user_sessions", "user_id"),
        ("identity.password_reset_tokens", "user_id"),
        ("identity.email_verification_tokens", "user_id"),
        ("configuration.system_settings", "updated_by"),
        ("audit.audit_logs", "user_id"),
    )
    for table_name, column_name in references:
        column = Base.metadata.tables[table_name].c[column_name]
        assert isinstance(column.type, String)
        assert any(
            foreign_key.target_fullname == "user_data.users.username"
            for foreign_key in column.foreign_keys
        )


def test_async_url_preserves_database_password():
    url = URL.create(
        "postgresql+asyncpg",
        username="postgres",
        password="correct-password",
        host="localhost",
        port=5432,
        database="saas_starter",
    )

    result = _async_url(url)

    assert isinstance(result, URL)
    assert result.password == "correct-password"
