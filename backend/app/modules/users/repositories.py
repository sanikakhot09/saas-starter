import re
import unicodedata
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.modules.users.models import User, UserPreference


class UserRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get(self, user_id: UUID) -> User | None:
        return await self.session.scalar(select(User).where(User.id == user_id))

    async def get_by_username(self, username: str) -> User | None:
        return await self.session.scalar(select(User).where(User.username == username))

    async def unique_username(self, full_name: str) -> str:
        normalized = unicodedata.normalize("NFKD", full_name).encode("ascii", "ignore").decode("ascii")
        base = re.sub(r"[^a-z0-9]+", "-", normalized.lower()).strip("-")[:64].rstrip("-") or "user"
        candidate = base
        suffix = 2
        while await self.get_by_username(candidate):
            ending = f"-{suffix}"
            candidate = f"{base[:64 - len(ending)].rstrip('-')}{ending}"
            suffix += 1
        return candidate

    async def get_by_email(self, email: str) -> User | None:
        return await self.session.scalar(
            select(User).where(func.lower(User.email) == email.lower())
        )

    async def list(
        self, *, search: str = "", offset: int = 0, limit: int = 20,
        exclude_roles: tuple[str, ...] = (),
    ) -> tuple[list[User], int]:
        statement = select(User)
        count_statement = select(func.count()).select_from(User)
        if exclude_roles:
            statement = statement.where(User.role.not_in(exclude_roles))
            count_statement = count_statement.where(User.role.not_in(exclude_roles))
        if search:
            condition = or_(
                User.full_name.ilike(f"%{search}%"),
                User.username.ilike(f"%{search}%"),
                User.email.ilike(f"%{search}%"),
            )
            statement = statement.where(condition)
            count_statement = count_statement.where(condition)
        users = list(await self.session.scalars(statement.order_by(User.created_at.desc()).offset(offset).limit(limit)))
        total = await self.session.scalar(count_statement)
        return users, int(total or 0)

    async def get_preference(self, username: str) -> UserPreference | None:
        return await self.session.scalar(select(UserPreference).where(UserPreference.user_id == username))
