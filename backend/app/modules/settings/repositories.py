from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.settings.models import AuditLog, SystemSetting
from app.modules.users.models import User


class SettingsRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get(self, key: str) -> SystemSetting | None:
        return await self.session.scalar(select(SystemSetting).where(SystemSetting.key == key))

    async def values(self) -> dict[str, object]:
        rows = await self.session.scalars(select(SystemSetting))
        return {row.key: row.value for row in rows}

    async def _username(self, user_id: UUID | None) -> str | None:
        if user_id is None:
            return None
        username = await self.session.scalar(select(User.username).where(User.id == user_id))
        if username is None:
            raise LookupError(f"Cannot resolve username for user {user_id}")
        return username

    async def set(self, key: str, value: object, user_id: UUID | None = None) -> SystemSetting:
        username = await self._username(user_id)
        row = await self.get(key)
        if row is None:
            row = SystemSetting(key=key, value=value, updated_by=username)
            self.session.add(row)
        else:
            row.value = value
            row.updated_by = username
        await self.session.flush()
        return row

    async def audit(
        self, *, user_id: UUID | None, action: str, entity_type: str = "",
        entity_id: str = "", details: dict | None = None, ip_address: str = ""
    ) -> None:
        username = await self._username(user_id)
        self.session.add(AuditLog(
            user_id=username, action=action, entity_type=entity_type,
            entity_id=entity_id, details=details or {}, ip_address=ip_address
        ))

    async def recent_audit(self, limit: int = 20) -> list[AuditLog]:
        return list(await self.session.scalars(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit)))
