from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.roles.models import Role
from app.modules.roles.repositories import RoleRepository
from app.modules.settings.repositories import SettingsRepository

BUILT_IN_ROLES = frozenset({"SUPER_ADMIN", "ADMIN", "MEMBER"})


class RoleNotFoundError(Exception):
    pass


class RoleConflictError(Exception):
    pass


class ProtectedRoleError(Exception):
    pass


class RoleInUseError(Exception):
    pass


class RoleService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repository = RoleRepository(session)
        self.settings = SettingsRepository(session)

    async def list_roles(self):
        return await self.repository.list()

    async def list_assignable_roles(self) -> list[Role]:
        return await self.repository.list_assignable()

    async def create_role(self, *, name: str, description: str, actor_id: UUID) -> Role:
        if name in BUILT_IN_ROLES or await self.repository.get_by_name(name):
            raise RoleConflictError("A role with this name already exists or is reserved")
        try:
            role = await self.repository.create(name=name, description=description)
        except IntegrityError as error:
            await self.session.rollback()
            raise RoleConflictError("A role with this name already exists") from error
        await self.settings.audit(
            user_id=actor_id, action="role.created", entity_type="role", entity_id=str(role.id),
        )
        await self.session.commit()
        return role

    async def update_role(
        self, role_id: UUID, *, changes: dict[str, str], actor_id: UUID,
    ) -> Role:
        role = await self.repository.get(role_id)
        if role is None:
            raise RoleNotFoundError("Role not found")
        if role.name in BUILT_IN_ROLES:
            raise ProtectedRoleError("Built-in roles cannot be modified")
        new_name = changes.get("name", role.name)
        if new_name != role.name:
            if new_name in BUILT_IN_ROLES or await self.repository.get_by_name(new_name):
                raise RoleConflictError("A role with this name already exists or is reserved")
            if await self.repository.count_users(role.name):
                raise RoleInUseError("A role assigned to users cannot be renamed")
            role.name = new_name
        if "description" in changes:
            role.description = changes["description"]
        try:
            await self.session.flush()
        except IntegrityError as error:
            await self.session.rollback()
            raise RoleConflictError("A role with this name already exists") from error
        await self.settings.audit(
            user_id=actor_id, action="role.updated", entity_type="role", entity_id=str(role.id),
        )
        await self.session.commit()
        return role

    async def delete_role(self, role_id: UUID, *, actor_id: UUID) -> None:
        role = await self.repository.get(role_id)
        if role is None:
            raise RoleNotFoundError("Role not found")
        if role.name in BUILT_IN_ROLES:
            raise ProtectedRoleError("Built-in roles cannot be deleted")
        if await self.repository.count_users(role.name):
            raise RoleInUseError("A role assigned to users cannot be deleted")
        await self.settings.audit(
            user_id=actor_id, action="role.deleted", entity_type="role", entity_id=str(role.id),
        )
        try:
            await self.repository.delete(role)
            await self.session.commit()
        except IntegrityError as error:
            await self.session.rollback()
            raise RoleInUseError("A role assigned to users cannot be deleted") from error