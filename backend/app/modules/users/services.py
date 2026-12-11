from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.interfaces.storage import FileStorage
from app.core.security import hash_password, verify_password
from app.modules.roles.repositories import RoleRepository
from app.modules.settings.repositories import SettingsRepository
from app.modules.users.models import User, UserPreference
from app.modules.users.repositories import UserRepository


class UserService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.users = UserRepository(session)
        self.roles = RoleRepository(session)
        self.settings = SettingsRepository(session)

    async def change_password(self, user: User, current: str, new: str) -> None:
        if not verify_password(current, user.password_hash):
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Current password is incorrect")
        user.password_hash = hash_password(new)
        await self.settings.audit(user_id=user.id, action="user.password_changed")
        await self.session.commit()

    async def set_theme(self, user: User, mode: str) -> str:
        if mode not in ("light", "dark", "system"):
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Theme mode must be light, dark, or system")
        preference = await self.users.get_preference(user.username)
        if preference is None:
            preference = UserPreference(user_id=user.username, theme_mode=mode)
            self.session.add(preference)
        else:
            preference.theme_mode = mode
        await self.session.commit()
        return mode

    async def create_user(
        self, *, username: str, email: str, password: str, isadmin: bool, actor: User
    ) -> User:
        if await self.users.get_by_email(email):
            raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists")
        if isadmin and actor.role != "SUPER_ADMIN":
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Only super admins can create admin accounts")
        role_name = "ADMIN" if isadmin else "MEMBER"
        role = await self.roles.get_by_name(role_name)
        if role is None:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Unknown role")
        user = User(
            username=await self.users.unique_username(username),
            full_name=username.strip(), email=email.lower(), password_hash=hash_password(password),
            role=role.name, is_active=True, is_verified=True,
        )
        self.session.add(user)
        await self.session.flush()
        await self.settings.audit(user_id=actor.id, action="user.created", entity_type="user", entity_id=str(user.id))
        await self.session.commit()
        return await self.users.get(user.id)

    async def get_user(self, user_id: UUID, actor: User) -> User:
        target = await self.users.get(user_id)
        if target is None or (actor.role == "ADMIN" and target.role != "MEMBER"):
            raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
        return target

    async def update_role(self, target: User, role_name: str, actor: User) -> User:
        if target.role == "SUPER_ADMIN" or (actor.role == "ADMIN" and (target.role != "MEMBER" or role_name != "MEMBER")):
            raise HTTPException(status.HTTP_403_FORBIDDEN, "You cannot modify this user's role")
        role = await self.roles.get_by_name(role_name)
        if role is None:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Unknown role")
        target.role = role.name
        await self.settings.audit(user_id=actor.id, action="user.role_changed", entity_type="user", entity_id=str(target.id))
        await self.session.commit()
        return await self.users.get(target.id)

    async def delete_user(self, target: User, actor: User) -> None:
        if target.id == actor.id or target.role == "SUPER_ADMIN" or (
            actor.role == "ADMIN" and target.role != "MEMBER"
        ):
            raise HTTPException(status.HTTP_403_FORBIDDEN, "This account cannot be deleted")
        await self.settings.audit(user_id=actor.id, action="user.deleted", entity_type="user", entity_id=str(target.id))
        await self.session.delete(target)
        await self.session.commit()

    async def set_avatar(self, user: User, stored_url: str, storage: FileStorage) -> str:
        """Persist a new avatar URL and remove the previous stored avatar if present."""
        previous_url = user.avatar_url
        user.avatar_url = stored_url
        await self.settings.audit(user_id=user.id, action="user.avatar_updated")
        await self.session.commit()
        if previous_url and previous_url != stored_url:
            await storage.delete(previous_url)
        return stored_url

    async def delete_avatar(self, user: User, storage: FileStorage) -> None:
        """Clear the user's avatar URL and delete the stored avatar file if present."""
        previous_url = user.avatar_url
        if not previous_url:
            return
        user.avatar_url = None
        await self.settings.audit(user_id=user.id, action="user.avatar_deleted")
        await self.session.commit()
        await storage.delete(previous_url)
