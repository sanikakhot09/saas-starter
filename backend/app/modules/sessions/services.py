from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.sessions.repositories import SessionRepository
from app.modules.settings.repositories import SettingsRepository
from app.modules.users.models import User


class SessionService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repository = SessionRepository(session)

    async def revoke(self, user: User, session_id: UUID) -> None:
        row = await self.repository.get(session_id)
        if row is None or row.user_id != user.username:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Session not found")
        await self.repository.revoke(row)
        await SettingsRepository(self.session).audit(user_id=user.id, action="session.revoked", entity_id=str(session_id))
        await self.session.commit()
