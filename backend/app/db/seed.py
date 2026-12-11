import asyncio

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import Settings, get_settings
from app.core.security import hash_password
from app.db.session import SessionLocal, engine
from app.modules.roles.models import Role
from app.modules.settings.models import SystemSetting
from app.modules.settings.services import DEFAULT_BRANDING
from app.modules.users.models import User, UserPreference
from app.modules.users.repositories import UserRepository

ROLE_DATA = (
    ("SUPER_ADMIN", "Full system access"),
    ("ADMIN", "Manage members and global branding"),
    ("MEMBER", "Standard account"),
)


async def seed_data(
    session_factory: async_sessionmaker[AsyncSession] = SessionLocal,
    settings: Settings | None = None,
) -> None:
    settings = settings or get_settings()
    if not settings.seed_admin_password or len(settings.seed_admin_password) < 8:
        raise RuntimeError("Set SEED_ADMIN_PASSWORD to a unique password of at least 8 characters.")
    if not settings.seed_sample_password or len(settings.seed_sample_password) < 12:
        raise RuntimeError("Set SEED_SAMPLE_PASSWORD to a unique password of at least 12 characters.")
    async with session_factory() as session:
        roles: dict[str, Role] = {}
        for name, description in ROLE_DATA:
            role = await session.scalar(select(Role).where(Role.name == name))
            if role is None:
                role = Role(name=name, description=description)
                session.add(role)
                await session.flush()
            roles[name] = role
        accounts = (
            (settings.seed_admin_email.lower(), settings.seed_admin_name, "SUPER_ADMIN", settings.seed_admin_password),
            ("member1@example.com", "Sample Member One", "MEMBER", settings.seed_sample_password),
            ("member2@example.com", "Sample Member Two", "MEMBER", settings.seed_sample_password),
        )
        for email, name, role_name, password in accounts:
            user = await session.scalar(select(User).where(User.email == email))
            if user is None:
                user = User(
                    username=await UserRepository(session).unique_username(name),
                    email=email, full_name=name, role=roles[role_name].name,
                    password_hash=hash_password(password), is_active=True, is_verified=True,
                )
                session.add(user)
                await session.flush()
                session.add(UserPreference(user_id=user.username, theme_mode="system"))
        for key, value in DEFAULT_BRANDING.items():
            row = await session.scalar(select(SystemSetting).where(SystemSetting.key == key))
            if row is None:
                session.add(SystemSetting(key=key, value=value))
        await session.commit()


async def seed() -> None:
    await seed_data()
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed())
