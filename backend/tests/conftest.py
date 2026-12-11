from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.rate_limit import auth_rate_limiter
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.modules.roles.models import Role
from app.modules.settings.models import SystemSetting


@pytest_asyncio.fixture
async def client(monkeypatch):
    auth_rate_limiter._events.clear()
    email_sender = SimpleNamespace(
        send_email=AsyncMock(),
        send_verification_email=AsyncMock(),
    )
    monkeypatch.setattr("app.modules.auth.api.get_email_sender", lambda: email_sender)
    schemas = ("identity", "user_data", "configuration", "audit")
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        execution_options={"schema_translate_map": {schema: None for schema in schemas}},
    )
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    app.state.test_session_factory = session_factory

    async with session_factory() as session:
        session.add_all([
            Role(name="SUPER_ADMIN", description="Full access"),
            Role(name="ADMIN", description="Administration"),
            Role(name="MEMBER", description="Member"),
            SystemSetting(key="require_email_verification", value=False),
        ])
        await session.commit()

    async def override_get_db():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://localhost") as test_client:
        yield test_client
    app.dependency_overrides.clear()
    auth_rate_limiter._events.clear()
    del app.state.test_session_factory
    await engine.dispose()
