
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.engine import URL

from app.core.config import get_settings


settings = get_settings()


def _async_url(url: URL | str) -> URL | str:
    if isinstance(url, URL):
        return url

    url = str(url)

    # PostgreSQL async driver
    if url.startswith("postgresql://"):
        return url.replace(
            "postgresql://",
            "postgresql+asyncpg://",
            1,
        )

    # SQLite async driver
    if url.startswith("sqlite://"):
        return url.replace(
            "sqlite://",
            "sqlite+aiosqlite://",
            1,
        )

    return url


# Create asynchronous database engine
engine = create_async_engine(
    _async_url(settings.database_url),
    pool_pre_ping=True,
    echo=settings.environment == "development",
)


# Create asynchronous session factory
SessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


# FastAPI database dependency
async def get_db():
    async with SessionLocal() as session:
        yield session
