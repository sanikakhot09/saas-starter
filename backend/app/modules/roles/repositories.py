from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.roles.models import Role
from app.modules.users.models import User


class RoleRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_name(self, name: str) -> Role | None:
        return await self.session.scalar(select(Role).where(Role.name == name))

    async def list(self) -> list[Role]:
        return list(await self.session.scalars(select(Role).order_by(Role.name)))

    async def list_assignable(self) -> list[Role]:
        return list(await self.session.scalars(
            select(Role).where(Role.name != "SUPER_ADMIN").order_by(Role.name)
        ))

    async def get(self, role_id: UUID) -> Role | None:
        return await self.session.get(Role, role_id)

    async def create(self, *, name: str, description: str) -> Role:
        role = Role(name=name, description=description)
        self.session.add(role)
        await self.session.flush()
        return role

    async def count_users(self, role_name: str) -> int:
        count = await self.session.scalar(
            select(func.count()).select_from(User).where(User.role == role_name)
        )
        return count or 0

    async def delete(self, role: Role) -> None:
        await self.session.delete(role)
        await self.session.flush()
