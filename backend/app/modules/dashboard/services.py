from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.dashboard.repositories import DashboardRepository
from app.modules.settings.repositories import SettingsRepository
from app.modules.settings.services import SettingsService


class DashboardService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repository = DashboardRepository(session)

    async def overview(self, username: str) -> dict:
        branding = await SettingsService(self.session).public_settings()
        return {
            **await self.repository.metrics(username),
            "app_name": branding["app_name"],
            "active_theme": branding["active_theme"],
        }

    async def audit_logs(self, limit: int) -> list[dict]:
        return [
            {
                "id": str(row.id), "user_id": str(row.user_id) if row.user_id else None,
                "user_name": user_name,
                "action": row.action, "entity_type": row.entity_type, "entity_id": row.entity_id,
                "created_at": row.created_at.isoformat(),
            }
            for row, user_name in await self.repository.audit_logs(limit)
        ]

    async def clear_audit_logs(self, actor_id: UUID) -> int:
        deleted_count = await self.repository.clear_audit_logs()
        await SettingsRepository(self.session).audit(
            user_id=actor_id,
            action="audit_logs.cleared",
            entity_type="audit_logs",
            details={"deleted_count": deleted_count},
        )
        await self.session.commit()
        return deleted_count
