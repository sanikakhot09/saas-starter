from uuid import UUID

import pytest

from app.main import app


@pytest.mark.asyncio
async def test_registration_password_requires_eight_characters(client):
    too_short = await client.post("/api/v1/auth/register", json={
        "full_name": "Short Password",
        "email": "short-password@example.com",
        "password": "1234567",
        "confirm_password": "1234567",
    })
    assert too_short.status_code == 422

    accepted = await client.post("/api/v1/auth/register", json={
        "full_name": "Valid Password",
        "email": "valid-password@example.com",
        "password": "12345678",
        "confirm_password": "12345678",
        "isadmin": True,
    })
    assert accepted.status_code == 201
    assert accepted.json()["data"]["user"]["role"] == "MEMBER"


@pytest.mark.asyncio
async def test_registration_generates_unique_normalized_usernames(client):
    payload = {
        "full_name": "Same Name",
        "password": "LongEnoughPassword123",
        "confirm_password": "LongEnoughPassword123",
    }
    first = await client.post(
        "/api/v1/auth/register",
        json={**payload, "email": "same-name-one@example.com"},
    )
    second = await client.post(
        "/api/v1/auth/register",
        json={**payload, "email": "same-name-two@example.com"},
    )

    assert first.status_code == second.status_code == 201
    assert first.json()["data"]["user"]["username"] == "same-name"
    assert second.json()["data"]["user"]["username"] == "same-name-2"


@pytest.mark.asyncio
async def test_dashboard_overview_is_admin_only(client):
    from datetime import datetime, timedelta, timezone
    from uuid import uuid4
    from sqlalchemy import select

    from app.core.security import create_access_token, hash_password, hash_token
    from app.modules.roles.models import Role
    from app.modules.sessions.models import UserSession
    from app.modules.users.models import User

    async with app.state.test_session_factory() as session:
        member_role = await session.scalar(select(Role).where(Role.name == "MEMBER"))
        admin_role = await session.scalar(select(Role).where(Role.name == "ADMIN"))
        member = User(
            username="overview-member",
            full_name="Overview Member",
            email="overview-member@example.com",
            password_hash=hash_password("LongEnoughPassword123"),
            role=member_role.name,
            is_active=True,
            is_verified=True,
        )
        admin = User(
            username="overview-admin",
            full_name="Overview Admin",
            email="overview-admin@example.com",
            password_hash=hash_password("LongEnoughPassword123"),
            role=admin_role.name,
            is_active=True,
            is_verified=True,
        )
        session.add_all([member, admin])
        await session.flush()
        expires_at = datetime.now(timezone.utc) + timedelta(days=1)
        member_session = UserSession(
            user_id=member.username,
            refresh_token_hash=hash_token(str(uuid4())),
            expires_at=expires_at,
        )
        admin_session = UserSession(
            user_id=admin.username,
            refresh_token_hash=hash_token(str(uuid4())),
            expires_at=expires_at,
        )
        session.add_all([member_session, admin_session])
        await session.flush()
        member_token = create_access_token(member.id, member_session.id)
        admin_token = create_access_token(admin.id, admin_session.id)
        await session.commit()

    denied = await client.get(
        "/api/v1/dashboard/overview",
        headers={"Authorization": f"Bearer {member_token}"},
    )
    assert denied.status_code == 403

    allowed = await client.get(
        "/api/v1/dashboard/overview",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert allowed.status_code == 200
    assert "total_users" in allowed.json()["data"]


@pytest.mark.asyncio
async def test_dashboard_audit_logs_include_actor_name(client):
    from datetime import datetime, timedelta, timezone
    from uuid import uuid4
    from sqlalchemy import select

    from app.core.security import create_access_token, hash_password, hash_token
    from app.modules.roles.models import Role
    from app.modules.sessions.models import UserSession
    from app.modules.settings.models import AuditLog
    from app.modules.users.models import User

    async with app.state.test_session_factory() as session:
        admin_role = await session.scalar(select(Role).where(Role.name == "ADMIN"))
        user = User(
            username="readable-admin",
            full_name="Readable Admin",
            email="readable-admin@example.com",
            password_hash=hash_password("LongEnoughPassword123"),
            role=admin_role.name,
            is_active=True,
            is_verified=True,
        )
        session.add(user)
        await session.flush()
        user_session = UserSession(
            user_id=user.username,
            refresh_token_hash=hash_token(str(uuid4())),
            expires_at=datetime.now(timezone.utc) + timedelta(days=1),
        )
        session.add_all([user_session, AuditLog(user_id=user.username, action="auth.login")])
        await session.flush()
        access_token = create_access_token(user.id, user_session.id)
        username = user.username
        await session.commit()

    response = await client.get(
        "/api/v1/dashboard/audit-logs",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 200
    log = response.json()["data"]["items"][0]
    assert log["user_id"] == username
    assert log["user_name"] == "Readable Admin"


@pytest.mark.asyncio
async def test_clear_audit_logs_is_super_admin_only_and_records_clear_action(client):
    from datetime import datetime, timedelta, timezone
    from uuid import uuid4
    from sqlalchemy import select

    from app.core.security import create_access_token, hash_password, hash_token
    from app.modules.roles.models import Role
    from app.modules.sessions.models import UserSession
    from app.modules.settings.models import AuditLog
    from app.modules.users.models import User

    roles = ("ADMIN", "MEMBER", "SUPER_ADMIN")
    tokens = {}
    async with app.state.test_session_factory() as session:
        role_rows = {
            role.name: role
            for role in await session.scalars(select(Role).where(Role.name.in_(roles)))
        }
        users = {
            role: User(
                username=f"clear-logs-{role.lower()}",
                full_name=f"Clear Logs {role}",
                email=f"clear-logs-{role.lower()}@example.com",
                password_hash=hash_password("LongEnoughPassword123"),
                role=role_rows[role].name,
                is_active=True,
                is_verified=True,
            )
            for role in roles
        }
        session.add_all(users.values())
        await session.flush()

        for role, user in users.items():
            user_session = UserSession(
                user_id=user.username,
                refresh_token_hash=hash_token(str(uuid4())),
                expires_at=datetime.now(timezone.utc) + timedelta(days=1),
            )
            session.add(user_session)
            await session.flush()
            tokens[role] = create_access_token(user.id, user_session.id)

        session.add_all([
            AuditLog(user_id=users["ADMIN"].username, action="test.first"),
            AuditLog(user_id=users["MEMBER"].username, action="test.second"),
        ])
        await session.commit()

    for role in ("ADMIN", "MEMBER"):
        response = await client.delete(
            "/api/v1/dashboard/audit-logs",
            headers={"Authorization": f"Bearer {tokens[role]}"},
        )
        assert response.status_code == 403

    cleared = await client.delete(
        "/api/v1/dashboard/audit-logs",
        headers={"Authorization": f"Bearer {tokens['SUPER_ADMIN']}"},
    )

    assert cleared.status_code == 200
    assert cleared.json()["data"]["deleted_count"] == 2
    async with app.state.test_session_factory() as session:
        remaining_logs = list(await session.scalars(select(AuditLog)))

    assert len(remaining_logs) == 1
    assert remaining_logs[0].action == "audit_logs.cleared"
    assert remaining_logs[0].details == {"deleted_count": 2}


@pytest.mark.asyncio
async def test_dashboard_active_session_count_matches_signed_in_users_session_list(client):
    from datetime import datetime, timedelta, timezone
    from uuid import uuid4
    from sqlalchemy import select

    from app.core.security import create_access_token, hash_password, hash_token
    from app.modules.roles.models import Role
    from app.modules.sessions.models import UserSession
    from app.modules.users.models import User

    now = datetime.now(timezone.utc)
    async with app.state.test_session_factory() as session:
        admin_role = await session.scalar(select(Role).where(Role.name == "ADMIN"))
        member_role = await session.scalar(select(Role).where(Role.name == "MEMBER"))
        admin = User(
            username="session-count-admin",
            full_name="Session Count Admin",
            email="session-count-admin@example.com",
            password_hash=hash_password("LongEnoughPassword123"),
            role=admin_role.name,
            is_active=True,
            is_verified=True,
        )
        other_user = User(
            username="session-count-member",
            full_name="Session Count Member",
            email="session-count-member@example.com",
            password_hash=hash_password("LongEnoughPassword123"),
            role=member_role.name,
            is_active=True,
            is_verified=True,
        )
        session.add_all([admin, other_user])
        await session.flush()

        admin_sessions = [
            UserSession(
                user_id=admin.username,
                refresh_token_hash=hash_token(str(uuid4())),
                expires_at=now + timedelta(days=1),
            )
            for _ in range(3)
        ]
        admin_sessions.extend([
            UserSession(
                user_id=admin.username,
                refresh_token_hash=hash_token(str(uuid4())),
                expires_at=now - timedelta(days=1),
            ),
            UserSession(
                user_id=admin.username,
                refresh_token_hash=hash_token(str(uuid4())),
                expires_at=now + timedelta(days=1),
                revoked_at=now,
            ),
        ])
        other_sessions = [
            UserSession(
                user_id=other_user.username,
                refresh_token_hash=hash_token(str(uuid4())),
                expires_at=now + timedelta(days=1),
            )
            for _ in range(4)
        ]
        session.add_all([*admin_sessions, *other_sessions])
        await session.flush()
        access_token = create_access_token(admin.id, admin_sessions[0].id)
        await session.commit()

    headers = {"Authorization": f"Bearer {access_token}"}
    overview = await client.get("/api/v1/dashboard/overview", headers=headers)
    sessions = await client.get("/api/v1/sessions", headers=headers)

    assert overview.status_code == 200
    assert sessions.status_code == 200
    assert overview.json()["data"]["active_sessions"] == 3
    assert len(sessions.json()["data"]["items"]) == 3


@pytest.mark.asyncio
async def test_login_with_unknown_email_prompts_registration(client):
    response = await client.post("/api/v1/auth/login", json={
        "email": "not-registered@example.com",
        "password": "LongEnoughPassword123",
    })

    assert response.status_code == 401
    assert response.json()["message"] == (
        "No account found for this email. Please register first."
    )


@pytest.mark.asyncio
async def test_admin_roles_can_login_without_email_verification(client):
    from app.core.security import hash_password
    from app.modules.users.models import User

    accounts = (
        ("admin", "ADMIN", "unverified-admin@example.com"),
        ("super-admin", "SUPER_ADMIN", "unverified-super-admin@example.com"),
    )
    async with app.state.test_session_factory() as session:
        session.add_all([
            User(
                username=username,
                full_name=username.replace("-", " ").title(),
                email=email,
                password_hash=hash_password("LongEnoughPassword123"),
                role=role,
                is_active=True,
                is_verified=False,
            )
            for username, role, email in accounts
        ])
        await session.commit()

    for _, role, email in accounts:
        response = await client.post("/api/v1/auth/login", json={
            "email": email,
            "password": "LongEnoughPassword123",
        })

        assert response.status_code == 200
        assert response.json()["data"]["user"]["role"] == role


@pytest.mark.asyncio
async def test_admin_can_deactivate_and_delete_members_only(client):
    from datetime import datetime, timedelta, timezone
    from uuid import uuid4

    from app.core.security import create_access_token, hash_password, hash_token
    from app.modules.sessions.models import UserSession
    from app.modules.users.models import User

    async with app.state.test_session_factory() as session:
        admin = User(
            username="member-manager",
            full_name="Member Manager",
            email="member-manager@example.com",
            password_hash=hash_password("LongEnoughPassword123"),
            role="ADMIN",
            is_active=True,
            is_verified=True,
        )
        member = User(
            username="managed-member",
            full_name="Managed Member",
            email="managed-member@example.com",
            password_hash=hash_password("LongEnoughPassword123"),
            role="MEMBER",
            is_active=True,
            is_verified=True,
        )
        other_admin = User(
            username="protected-admin",
            full_name="Protected Admin",
            email="protected-admin@example.com",
            password_hash=hash_password("LongEnoughPassword123"),
            role="ADMIN",
            is_active=True,
            is_verified=True,
        )
        session.add_all([admin, member, other_admin])
        await session.flush()
        admin_session = UserSession(
            user_id=admin.username,
            refresh_token_hash=hash_token(str(uuid4())),
            expires_at=datetime.now(timezone.utc) + timedelta(days=1),
        )
        session.add(admin_session)
        await session.flush()
        access_token = create_access_token(admin.id, admin_session.id)
        member_id = member.id
        other_admin_id = other_admin.id
        await session.commit()

    headers = {"Authorization": f"Bearer {access_token}"}
    deactivated = await client.patch(
        f"/api/v1/users/{member_id}/status",
        headers=headers,
        json={"is_active": False},
    )
    assert deactivated.status_code == 200
    assert deactivated.json()["data"]["user"]["is_active"] is False

    deleted = await client.delete(f"/api/v1/users/{member_id}", headers=headers)
    assert deleted.status_code == 200

    protected_delete = await client.delete(
        f"/api/v1/users/{other_admin_id}",
        headers=headers,
    )
    assert protected_delete.status_code == 403


@pytest.mark.asyncio
async def test_different_accounts_keep_separate_refresh_cookies_per_tab(client):
    from uuid import uuid4
    from sqlalchemy import select

    from app.core.security import hash_password
    from app.modules.roles.models import Role
    from app.modules.users.models import User

    async with app.state.test_session_factory() as session:
        member_role = await session.scalar(select(Role).where(Role.name == "MEMBER"))
        admin_role = await session.scalar(select(Role).where(Role.name == "ADMIN"))
        member = User(
            username="tab-member",
            full_name="Tab Member",
            email="tab-member@example.com",
            password_hash=hash_password("LongEnoughPassword123"),
            role=member_role.name,
            is_active=True,
            is_verified=True,
        )
        admin = User(
            username="tab-admin",
            full_name="Tab Admin",
            email="tab-admin@example.com",
            password_hash=hash_password("LongEnoughPassword123"),
            role=admin_role.name,
            is_active=True,
            is_verified=True,
        )
        session.add_all([member, admin])
        await session.commit()

    member_tab = uuid4()
    admin_tab = uuid4()
    member_login = await client.post(
        "/api/v1/auth/login",
        headers={"X-Auth-Tab-Id": str(member_tab)},
        json={"email": "tab-member@example.com", "password": "LongEnoughPassword123"},
    )
    admin_login = await client.post(
        "/api/v1/auth/login",
        headers={"X-Auth-Tab-Id": str(admin_tab)},
        json={"email": "tab-admin@example.com", "password": "LongEnoughPassword123"},
    )

    assert member_login.status_code == 200
    assert admin_login.status_code == 200
    assert f"saas_refresh_{member_tab.hex}" in member_login.headers["set-cookie"]
    assert f"saas_refresh_{admin_tab.hex}" in admin_login.headers["set-cookie"]

    member_refresh = await client.post(f"/api/v1/auth/refresh/{member_tab}")
    admin_refresh = await client.post(f"/api/v1/auth/refresh/{admin_tab}")

    assert member_refresh.status_code == 200
    assert admin_refresh.status_code == 200
    assert member_refresh.json()["data"]["user"]["email"] == "tab-member@example.com"
    assert admin_refresh.json()["data"]["user"]["email"] == "tab-admin@example.com"

    member_logout = await client.post(
        "/api/v1/auth/logout",
        headers={
            "Authorization": f"Bearer {member_login.json()['data']['access_token']}",
            "X-Auth-Tab-Id": str(member_tab),
        },
    )
    assert member_logout.status_code == 200
    assert (await client.post(f"/api/v1/auth/refresh/{member_tab}")).status_code == 401
    assert (await client.post(f"/api/v1/auth/refresh/{admin_tab}")).status_code == 200


@pytest.mark.asyncio
async def test_tab_refresh_migrates_existing_legacy_refresh_cookie(client):
    from uuid import uuid4
    from sqlalchemy import select

    from app.core.security import hash_password
    from app.modules.roles.models import Role
    from app.modules.users.models import User

    async with app.state.test_session_factory() as session:
        member_role = await session.scalar(select(Role).where(Role.name == "MEMBER"))
        user = User(
            username="legacy-cookie-user",
            full_name="Legacy Cookie User",
            email="legacy-cookie@example.com",
            password_hash=hash_password("LongEnoughPassword123"),
            role=member_role.name,
            is_active=True,
            is_verified=True,
        )
        session.add(user)
        await session.commit()

    login = await client.post("/api/v1/auth/login", json={
        "email": "legacy-cookie@example.com",
        "password": "LongEnoughPassword123",
    })
    assert login.status_code == 200
    assert client.cookies.get("saas_refresh") is not None

    tab_id = uuid4()
    migrated = await client.post(f"/api/v1/auth/refresh/{tab_id}")
    assert migrated.status_code == 200
    assert migrated.json()["data"]["user"]["email"] == "legacy-cookie@example.com"
    assert f"saas_refresh_{tab_id.hex}" in migrated.headers["set-cookie"]
    assert client.cookies.get("saas_refresh") is None

    refreshed = await client.post(f"/api/v1/auth/refresh/{tab_id}")
    assert refreshed.status_code == 200
    assert refreshed.json()["data"]["user"]["email"] == "legacy-cookie@example.com"


@pytest.mark.asyncio
async def test_cors_allows_auth_tab_id_header(client):
    from app.core.config import get_settings

    response = await client.options(
        "/api/v1/auth/login",
        headers={
            "Origin": get_settings().frontend_origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type,x-auth-tab-id",
        },
    )

    assert response.status_code == 200
    assert "x-auth-tab-id" in response.headers["access-control-allow-headers"].lower()


@pytest.mark.asyncio
async def test_register_login_refresh_and_logout(client, monkeypatch):
    from types import SimpleNamespace
    from datetime import datetime, timedelta, timezone
    from urllib.parse import parse_qs, urlparse
    from unittest.mock import AsyncMock

    from sqlalchemy import select

    from app.core.security import hash_token
    from app.modules.auth.models import EmailVerificationToken
    from app.modules.settings.models import SystemSetting

    email_sender = SimpleNamespace(send_verification_email=AsyncMock())
    monkeypatch.setattr("app.modules.auth.api.get_email_sender", lambda: email_sender)
    async with app.state.test_session_factory() as session:
        verification_setting = await session.scalar(
            select(SystemSetting).where(SystemSetting.key == "require_email_verification")
        )
        verification_setting.value = False
        await session.commit()

    registration = await client.post("/api/v1/auth/register", json={
        "full_name": "Taylor User",
        "email": "taylor@example.com",
        "password": "LongEnoughPassword123",
        "confirm_password": "LongEnoughPassword123"
    })
    assert registration.status_code == 201
    assert registration.json()["data"]["verification_required"] is True
    assert registration.json()["message"] == (
        "Verification link sent to your registered email. Please check your inbox."
    )
    verification_email = email_sender.send_verification_email.await_args.kwargs
    assert verification_email["to_email"] == "taylor@example.com"
    verification_token = parse_qs(urlparse(verification_email["verification_url"]).query)["token"][0]
    assert verification_email["verification_token"] == verification_token

    async with app.state.test_session_factory() as session:
        stored_token = await session.scalar(
            select(EmailVerificationToken).where(
                EmailVerificationToken.user_id == registration.json()["data"]["user"]["username"]
            )
        )
        assert stored_token.token_hash == hash_token(verification_token)
        assert stored_token.token_hash != verification_token
        now = datetime.now(timezone.utc)
        expires_at = stored_token.expires_at
        if expires_at.tzinfo is not None:
            expires_at = expires_at.astimezone(timezone.utc).replace(tzinfo=None)
        now = now.replace(tzinfo=None)
        assert expires_at >= now + timedelta(minutes=14)
        assert expires_at <= now + timedelta(minutes=16)

    unverified_login = await client.post("/api/v1/auth/login", json={
        "email": "taylor@example.com",
        "password": "LongEnoughPassword123",
    })
    assert unverified_login.status_code == 403
    assert "verify your email" in unverified_login.json()["message"].lower()

    verified = await client.post("/api/v1/auth/verify-email", json={"token": verification_token})
    assert verified.status_code == 200
    assert verified.json()["message"] == "Account registered successfully"
    repeated_verification = await client.post(
        "/api/v1/auth/verify-email",
        json={"token": verification_token},
    )
    assert repeated_verification.status_code == 400

    login = await client.post("/api/v1/auth/login", json={
        "email": "taylor@example.com",
        "password": "LongEnoughPassword123",
    })
    assert login.status_code == 200
    old_refresh = login.cookies["saas_refresh"]
    assert login.json()["data"]["refresh_token"] == old_refresh
    assert len(old_refresh) > 40
    from app.core.security import decode_access_token, decode_refresh_token

    assert decode_refresh_token(old_refresh) is not None
    assert decode_access_token(old_refresh) is None
    access_token = login.json()["data"]["access_token"]

    profile = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {access_token}"})
    assert profile.status_code == 200
    assert profile.json()["data"]["user"]["email"] == "taylor@example.com"

    client.cookies.set("saas_refresh", old_refresh)
    rotated = await client.post("/api/v1/auth/refresh")
    assert rotated.status_code == 200, rotated.text
    assert rotated.cookies["saas_refresh"] != old_refresh
    assert rotated.json()["data"]["refresh_token"] == rotated.cookies["saas_refresh"]

    client.cookies.set("saas_refresh", old_refresh)
    replay = await client.post("/api/v1/auth/refresh")
    assert replay.status_code == 401
    denied = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {rotated.json()['data']['access_token']}"},
    )
    assert denied.status_code == 401


@pytest.mark.asyncio
async def test_verification_email_displays_copyable_token(monkeypatch):
    from unittest.mock import AsyncMock

    from app.core.providers.smtp_email import SMTPEmailSender

    sender = SMTPEmailSender()
    send_email = AsyncMock()
    monkeypatch.setattr(sender, "send_email", send_email)
    token = "copyable-verification-token"

    await sender.send_verification_email(
        to_email="taylor@example.com",
        verification_url=f"http://localhost:3000/auth/verify-email?token={token}",
        verification_token=token,
    )

    message = send_email.await_args.kwargs
    assert token in message["text_body"]
    assert token in message["html_body"]
    assert "expires in 15 minutes" in message["text_body"]
    assert "expires in 15 minutes" in message["html_body"]


@pytest.mark.asyncio
async def test_logout_others_preserves_current_session(client):
    from sqlalchemy import select

    from app.core.security import hash_password
    from app.modules.roles.models import Role
    from app.modules.users.models import User

    async with app.state.test_session_factory() as session:
        role = await session.scalar(select(Role).where(Role.name == "MEMBER"))
        session.add(User(
            username="session-user",
            full_name="Session User",
            email="sessions@example.com",
            password_hash=hash_password("LongEnoughPassword123"),
            role=role.name,
            is_active=True,
            is_verified=True,
        ))
        await session.commit()

    first_login = await client.post("/api/v1/auth/login", json={
        "email": "sessions@example.com",
        "password": "LongEnoughPassword123",
    })
    previous_access_token = first_login.json()["data"]["access_token"]

    current_login = await client.post("/api/v1/auth/login", json={
        "email": "sessions@example.com",
        "password": "LongEnoughPassword123",
    })
    current_access_token = current_login.json()["data"]["access_token"]
    current_headers = {"Authorization": f"Bearer {current_access_token}"}

    response = await client.post("/api/v1/sessions/logout-others", headers=current_headers)
    assert response.status_code == 200

    current_profile = await client.get("/api/v1/auth/me", headers=current_headers)
    previous_profile = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {previous_access_token}"},
    )
    remaining_sessions = await client.get("/api/v1/sessions", headers=current_headers)

    assert current_profile.status_code == 200
    assert previous_profile.status_code == 401
    assert remaining_sessions.status_code == 200
    assert len(remaining_sessions.json()["data"]["items"]) == 1
    assert remaining_sessions.json()["data"]["items"][0]["current"] is True


@pytest.mark.asyncio
async def test_member_cannot_change_global_branding(client):
    from sqlalchemy import select

    from app.core.security import hash_password
    from app.modules.roles.models import Role
    from app.modules.users.models import User

    async with app.state.test_session_factory() as session:
        role = await session.scalar(select(Role).where(Role.name == "MEMBER"))
        session.add(User(
            username="morgan-member",
            full_name="Morgan Member",
            email="morgan@example.com",
            password_hash=hash_password("LongEnoughPassword123"),
            role=role.name,
            is_active=True,
            is_verified=True,
        ))
        await session.commit()

    login = await client.post("/api/v1/auth/login", json={
        "email": "morgan@example.com",
        "password": "LongEnoughPassword123",
    })
    token = login.json()["data"]["access_token"]
    response = await client.put(
        "/api/v1/settings/branding",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "app_name": "Not allowed",
            "app_tagline": "",
            "app_logo": None,
            "app_favicon": None,
            "footer_text": "",
            "active_theme": "corporate",
            "custom_palettes": [],
            "allow_registration": True,
        },
    )
    assert response.status_code == 403

    for asset in ("logo", "favicon"):
        delete_response = await client.delete(
            f"/api/v1/settings/{asset}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert delete_response.status_code == 403


@pytest.mark.asyncio
async def test_password_reset_tokens_are_single_use(client, monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    email_sender = SimpleNamespace(
        send_email=AsyncMock(),
        send_verification_email=AsyncMock(),
    )
    monkeypatch.setattr("app.modules.auth.api.get_email_sender", lambda: email_sender)

    registration = await client.post("/api/v1/auth/register", json={
        "full_name": "Casey Reset",
        "email": "casey@example.com",
        "password": "LongEnoughPassword123",
        "confirm_password": "LongEnoughPassword123",
    })
    member_username = registration.json()["data"]["user"]["username"]
    from urllib.parse import parse_qs, urlparse

    verification_url = email_sender.send_verification_email.await_args.kwargs["verification_url"]
    verification_token = parse_qs(urlparse(verification_url).query)["token"][0]
    verified = await client.post(
        "/api/v1/auth/verify-email",
        json={"token": verification_token},
    )
    assert verified.status_code == 200

    member_login = await client.post("/api/v1/auth/login", json={
        "email": "casey@example.com",
        "password": "LongEnoughPassword123",
    })
    member_access_token = member_login.json()["data"]["access_token"]

    from sqlalchemy import select
    from app.core.security import hash_token
    from app.modules.auth.models import PasswordResetToken

    requested = await client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "casey@example.com"},
    )
    assert requested.status_code == 200

    sent_email = email_sender.send_email.await_args.kwargs
    assert sent_email["to_email"] == "casey@example.com"
    reset_url = sent_email["text_body"].split("Reset your password using this link:\n", 1)[1].splitlines()[0]
    raw_token = parse_qs(urlparse(reset_url).query)["token"][0]
    async with app.state.test_session_factory() as session:
        stored_token = await session.scalar(
            select(PasswordResetToken).where(PasswordResetToken.user_id == member_username)
        )
        assert stored_token.token_hash == hash_token(raw_token)
        assert stored_token.token_hash != raw_token

    reset_payload = {
        "token": raw_token,
        "password": "Reset123",
        "confirm_password": "Reset123",
    }
    first = await client.post("/api/v1/auth/reset-password", json=reset_payload)
    assert first.status_code == 200
    second = await client.post("/api/v1/auth/reset-password", json=reset_payload)
    assert second.status_code == 400
    revoked_session = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {member_access_token}"},
    )
    assert revoked_session.status_code == 401
    login = await client.post("/api/v1/auth/login", json={
        "email": "casey@example.com",
        "password": "Reset123",
    })
    assert login.status_code == 200


@pytest.mark.asyncio
async def test_forgot_password_emails_registered_address_and_hides_unknown_email(client, monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    email_sender = SimpleNamespace(
        send_email=AsyncMock(),
        send_verification_email=AsyncMock(),
    )
    monkeypatch.setattr("app.modules.auth.api.get_email_sender", lambda: email_sender)

    from sqlalchemy import select
    from app.core.security import hash_password
    from app.modules.roles.models import Role
    from app.modules.users.models import User

    async with app.state.test_session_factory() as session:
        member_role = await session.scalar(select(Role).where(Role.name == "MEMBER"))
        session.add(User(
            username="forgot-password-user",
            full_name="Forgot Password User",
            email="forgot@example.com",
            password_hash=hash_password("LongEnoughPassword123"),
            role=member_role.name,
            is_active=True,
            is_verified=True,
        ))
        await session.commit()

    known = await client.post("/api/v1/auth/forgot-password", json={"email": "forgot@example.com"})
    unknown = await client.post("/api/v1/auth/forgot-password", json={"email": "missing@example.com"})

    assert known.status_code == unknown.status_code == 200
    assert known.json()["message"] == unknown.json()["message"]
    assert email_sender.send_email.await_count == 1
    assert email_sender.send_email.await_args.kwargs["to_email"] == "forgot@example.com"


@pytest.mark.asyncio
async def test_reset_password_rejects_mismatched_confirmation(client):
    response = await client.post("/api/v1/auth/reset-password", json={
        "token": "a" * 32,
        "password": "NewPassword123",
        "confirm_password": "DifferentPassword123",
    })

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_user_creation_admin_flag_is_superadmin_only(client):
    from sqlalchemy import select

    from app.core.security import hash_password
    from app.modules.roles.models import Role
    from app.modules.users.models import User

    async with app.state.test_session_factory() as session:
        roles = {
            role.name: role
            for role in await session.scalars(select(Role))
        }
        admin = User(
            username="standard-administrator",
            full_name="Standard Administrator",
            email="standard-admin@example.com",
            password_hash=hash_password("StandardAdmin12345"),
            role=roles["ADMIN"].name,
            is_active=True,
            is_verified=True,
        )
        super_admin = User(
            username="root-administrator",
            full_name="Root Administrator",
            email="root-admin@example.com",
            password_hash=hash_password("RootAdminPassword123"),
            role=roles["SUPER_ADMIN"].name,
            is_active=True,
            is_verified=True,
        )
        session.add_all([admin, super_admin])
        await session.commit()

    public_member = await client.post(
        "/api/v1/auth/users",
        json={
            "username": "Public Member",
            "email": "public-member@example.com",
            "password": "LongEnoughPassword123",
        },
    )
    assert public_member.status_code == 201
    assert public_member.json()["data"]["user"]["role"] == "MEMBER"
    from sqlalchemy import select
    from app.modules.users.models import User

    async with app.state.test_session_factory() as session:
        stored_member = await session.scalar(
            select(User).where(User.email == "public-member@example.com")
        )
        assert stored_member.role == "MEMBER"

    public_admin = await client.post(
        "/api/v1/auth/users",
        json={
            "username": "Public Admin",
            "email": "public-admin@example.com",
            "password": "LongEnoughPassword123",
            "isadmin": True,
        },
    )
    assert public_admin.status_code == 401

    admin_login = await client.post("/api/v1/auth/login", json={
        "email": "standard-admin@example.com",
        "password": "StandardAdmin12345",
    })
    assert admin_login.status_code == 200
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['data']['access_token']}"}
    listed_users = await client.get("/api/v1/users", headers=admin_headers)
    assert listed_users.status_code == 200
    assert all(item["role"] == "MEMBER" for item in listed_users.json()["data"]["items"])

    denied = await client.post(
        "/api/v1/auth/users",
        headers=admin_headers,
        json={
            "username": "Should Not Be Admin",
            "email": "should-not-be-admin@example.com",
            "password": "LongEnoughPassword123",
            "isadmin": True,
        },
    )
    assert denied.status_code == 403

    super_admin_login = await client.post("/api/v1/auth/login", json={
        "email": "root-admin@example.com",
        "password": "RootAdminPassword123",
    })
    assert super_admin_login.status_code == 200
    headers = {"Authorization": f"Bearer {super_admin_login.json()['data']['access_token']}"}

    created_admin = await client.post(
        "/api/v1/auth/users",
        headers=headers,
        json={
            "username": "New Workspace Admin",
            "email": "new-admin@example.com",
            "password": "Admin123",
            "isadmin": True,
        },
    )
    assert created_admin.status_code == 201
    assert created_admin.json()["data"]["user"]["full_name"] == "New Workspace Admin"
    assert created_admin.json()["data"]["user"]["role"] == "ADMIN"

    created_member = await client.post(
        "/api/v1/auth/users",
        headers=headers,
        json={
            "username": "New Workspace Member",
            "email": "new-member@example.com",
            "password": "LongEnoughPassword123",
        },
    )
    assert created_member.status_code == 201
    assert created_member.json()["data"]["user"]["role"] == "MEMBER"
    member_id = created_member.json()["data"]["user"]["id"]

    details = await client.get(f"/api/v1/auth/users/{member_id}", headers=headers)
    assert details.status_code == 200
    assert details.json()["data"]["user"]["full_name"] == "New Workspace Member"

    old_route = await client.get(f"/api/v1/users/{member_id}", headers=headers)
    assert old_route.status_code == 405


@pytest.mark.asyncio
async def test_seeder_is_idempotent(client):
    from sqlalchemy import func, select

    from app.core.config import Settings
    from app.db.seed import seed_data
    from app.modules.roles.models import Role
    from app.modules.settings.models import SystemSetting
    from app.modules.users.models import User

    config = Settings(
        seed_admin_email="seed-admin@gmail.com",
        seed_admin_password="Admin@12",
        seed_sample_password="Sample@12345",
    )
    factory = app.state.test_session_factory
    await seed_data(factory, config)
    async with factory() as session:
        admin = await session.scalar(select(User).where(User.email == config.seed_admin_email))
        existing_hash = admin.password_hash

    config.seed_admin_password = "ChangedAdminPassword123"
    await seed_data(factory, config)
    async with factory() as session:
        role_count = await session.scalar(select(func.count()).select_from(Role))
        user_count = await session.scalar(select(func.count()).select_from(User))
        setting_count = await session.scalar(select(func.count()).select_from(SystemSetting))
        admin = await session.scalar(select(User).where(User.email == config.seed_admin_email))
        assert role_count == 3
        assert user_count == 3
        assert setting_count == 9
        assert admin.password_hash == existing_hash


@pytest.mark.asyncio
async def test_upload_and_delete_avatar(client, tmp_path, monkeypatch):
    import io
    from datetime import datetime, timedelta, timezone
    from pathlib import Path
    from uuid import uuid4
    from PIL import Image
    from sqlalchemy import select

    from app.core.config import get_settings
    from app.core.security import create_access_token, hash_password, hash_token
    from app.modules.roles.models import Role
    from app.modules.sessions.models import UserSession
    from app.modules.users.models import User

    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path))
    get_settings.cache_clear()
    try:
        async with app.state.test_session_factory() as session:
            member_role = await session.scalar(select(Role).where(Role.name == "MEMBER"))
            user = User(
                username="pooja-patel",
                full_name="Pooja Patel",
                email="pooja-avatar@example.com",
                password_hash=hash_password("LongEnoughPassword123"),
                role=member_role.name,
                is_active=True,
                is_verified=True,
            )
            session.add(user)
            await session.flush()
            user_session = UserSession(
                user_id=user.username,
                refresh_token_hash=hash_token(str(uuid4())),
                expires_at=datetime.now(timezone.utc) + timedelta(days=1),
            )
            session.add(user_session)
            await session.flush()
            access_token = create_access_token(user.id, user_session.id)
            await session.commit()

        headers = {"Authorization": f"Bearer {access_token}"}

        buf = io.BytesIO()
        Image.new("RGB", (16, 16), color="blue").save(buf, format="PNG")
        buf.seek(0)

        uploaded = await client.post(
            "/api/v1/users/me/avatar",
            headers=headers,
            files={"file": ("avatar.png", buf.getvalue(), "image/png")},
        )
        assert uploaded.status_code == 200
        avatar_url = uploaded.json()["data"]["avatar_url"]
        assert avatar_url.startswith("/uploads/avatars/")
        saved_file = Path(tmp_path) / avatar_url.removeprefix("/uploads/")
        assert saved_file.is_file()

        deleted = await client.delete("/api/v1/users/me/avatar", headers=headers)
        assert deleted.status_code == 200
        assert deleted.json()["data"]["avatar_url"] is None
        assert not saved_file.exists()

        me = await client.get("/api/v1/users/me", headers=headers)
        assert me.status_code == 200
        assert me.json()["data"]["user"]["avatar_url"] is None
    finally:
        get_settings.cache_clear()


@pytest.mark.asyncio
async def test_change_password(client):
    from datetime import datetime, timedelta, timezone
    from uuid import uuid4
    from sqlalchemy import select

    from app.core.security import (
        create_access_token,
        hash_password,
        hash_token,
        verify_password,
    )
    from app.modules.roles.models import Role
    from app.modules.sessions.models import UserSession
    from app.modules.users.models import User

    async with app.state.test_session_factory() as session:
        member_role = await session.scalar(select(Role).where(Role.name == "MEMBER"))
        user = User(
            username="password-test-user",
            full_name="Password Test User",
            email="password-test@example.com",
            password_hash=hash_password("CurrentPassword123"),
            role=member_role.name,
            is_active=True,
            is_verified=True,
        )
        session.add(user)
        await session.flush()
        user_session = UserSession(
            user_id=user.username,
            refresh_token_hash=hash_token(str(uuid4())),
            expires_at=datetime.now(timezone.utc) + timedelta(days=1),
        )
        session.add(user_session)
        await session.flush()
        access_token = create_access_token(user.id, user_session.id)
        await session.commit()

    headers = {"Authorization": f"Bearer {access_token}"}

    incorrect = await client.put(
        "/api/v1/users/me/password",
        headers=headers,
        json={
            "current_password": "WrongPassword123",
            "new_password": "NewPass8",
        },
    )
    assert incorrect.status_code == 400
    assert incorrect.json()["message"] == "Current password is incorrect"

    too_short = await client.put(
        "/api/v1/users/me/password",
        headers=headers,
        json={
            "current_password": "CurrentPassword123",
            "new_password": "Short7",
        },
    )
    assert too_short.status_code == 422

    changed = await client.put(
        "/api/v1/users/me/password",
        headers=headers,
        json={
            "current_password": "CurrentPassword123",
            "new_password": "NewPass8",
        },
    )
    assert changed.status_code == 200
    assert changed.json()["message"] == "Password updated"

    async with app.state.test_session_factory() as session:
        updated = await session.scalar(select(User).where(User.email == "password-test@example.com"))
        assert verify_password("NewPass8", updated.password_hash)
