from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.sessions.repositories import SessionRepository
from app.modules.settings.models import AuditLog
from app.modules.users.models import User


class DashboardRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def metrics(self, username: str) -> dict[str, int]:
        total_users = await self.session.scalar(select(func.count()).select_from(User))
        active_sessions = await SessionRepository(self.session).count_active_for_user(username)
        return {"total_users": int(total_users or 0), "active_sessions": active_sessions}

    async def audit_logs(self, limit: int = 20) -> list[tuple[AuditLog, str | None]]:
        result = await self.session.execute(
            select(AuditLog, User.full_name)
            .outerjoin(User, AuditLog.user_id == User.username)
            .order_by(AuditLog.created_at.desc())
            .limit(limit)
        )
        return [(audit_log, user_name) for audit_log, user_name in result.all()]

    async def clear_audit_logs(self) -> int:
        result = await self.session.execute(delete(AuditLog))
        return int(result.rowcount or 0)
