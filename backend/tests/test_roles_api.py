from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select

from app.core.security import create_access_token, hash_password, hash_token
from app.main import app
from app.modules.sessions.models import UserSession
from app.modules.users.models import User


@pytest.mark.asyncio
async def test_super_admin_can_manage_custom_roles_and_builtin_roles_are_protected(client):
    async with app.state.test_session_factory() as session:
        super_admin = User(
            username="role-super-admin",
            full_name="Role Super Admin",
            email="role-super-admin@example.com",
            password_hash=hash_password("RoleSuperAdminPassword123"),
            role="SUPER_ADMIN",
            is_active=True,
            is_verified=True,
        )
        admin = User(
            username="role-admin",
            full_name="Role Admin",
            email="role-admin@example.com",
            password_hash=hash_password("RoleAdminPassword123"),
            role="ADMIN",
            is_active=True,
            is_verified=True,
        )
        session.add_all([super_admin, admin])
        await session.flush()
        expires_at = datetime.now(timezone.utc) + timedelta(days=1)
        super_session = UserSession(
            user_id=super_admin.username,
            refresh_token_hash=hash_token(str(uuid4())),
            expires_at=expires_at,
        )
        admin_session = UserSession(
            user_id=admin.username,
            refresh_token_hash=hash_token(str(uuid4())),
            expires_at=expires_at,
        )
        session.add_all([super_session, admin_session])
        await session.flush()
        super_token = create_access_token(super_admin.id, super_session.id)
        admin_token = create_access_token(admin.id, admin_session.id)
        await session.commit()

    super_headers = {
        "Authorization": f"Bearer {super_token}",
    }
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    listed = await client.get("/api/v1/roles", headers=admin_headers)
    assert listed.status_code == 200
    assert {role["name"] for role in listed.json()["data"]["items"]} == {
        "SUPER_ADMIN", "ADMIN", "MEMBER",
    }

    dropdown = await client.get("/api/v1/roles/dropdown", headers=admin_headers)
    assert dropdown.status_code == 200
    assert dropdown.json()["data"]["items"] == [
        {"value": "ADMIN", "label": "Admin"},
        {"value": "MEMBER", "label": "Member"},
    ]

    forbidden_create = await client.post(
        "/api/v1/roles",
        headers=admin_headers,
        json={"name": "SUPPORT", "description": "Support team"},
    )
    assert forbidden_create.status_code == 403

    created = await client.post(
        "/api/v1/roles",
        headers=super_headers,
        json={"name": "SUPPORT", "description": "Support team"},
    )
    assert created.status_code == 201
    custom_role = created.json()["data"]["role"]
    role_id = UUID(custom_role["id"])
    assert custom_role["name"] == "SUPPORT"

    updated_dropdown = await client.get("/api/v1/roles/dropdown", headers=super_headers)
    assert {"value": "SUPPORT", "label": "Support"} in updated_dropdown.json()["data"]["items"]

    duplicate = await client.post(
        "/api/v1/roles",
        headers=super_headers,
        json={"name": "SUPPORT", "description": "Duplicate"},
    )
    assert duplicate.status_code == 409

    updated = await client.patch(
        f"/api/v1/roles/{role_id}",
        headers=super_headers,
        json={"description": "Customer support team"},
    )
    assert updated.status_code == 200
    assert updated.json()["data"]["role"]["description"] == "Customer support team"

    async with app.state.test_session_factory() as session:
        role_user = User(
            username="role-user",
            full_name="Role User",
            email="role-user@example.com",
            password_hash=hash_password("RoleUserPassword123"),
            role="SUPPORT",
            is_active=True,
            is_verified=True,
        )
        session.add(role_user)
        await session.commit()

    in_use_rename = await client.patch(
        f"/api/v1/roles/{role_id}",
        headers=super_headers,
        json={"name": "CUSTOMER_SUPPORT"},
    )
    assert in_use_rename.status_code == 409

    in_use_delete = await client.delete(
        f"/api/v1/roles/{role_id}",
        headers=super_headers,
    )
    assert in_use_delete.status_code == 409

    built_in_id = next(
        role["id"] for role in listed.json()["data"]["items"] if role["name"] == "MEMBER"
    )
    protected_update = await client.patch(
        f"/api/v1/roles/{built_in_id}",
        headers=super_headers,
        json={"description": "Changed"},
    )
    assert protected_update.status_code == 403
    protected_delete = await client.delete(
        f"/api/v1/roles/{built_in_id}",
        headers=super_headers,
    )
    assert protected_delete.status_code == 403

    async with app.state.test_session_factory() as session:
        role_user = await session.scalar(
            select(User).where(User.email == "role-user@example.com")
        )
        role_user.role = "MEMBER"
        await session.commit()

    deleted = await client.delete(
        f"/api/v1/roles/{role_id}",
        headers=super_headers,
    )
    assert deleted.status_code == 200
    assert deleted.json()["message"] == "Role deleted"
