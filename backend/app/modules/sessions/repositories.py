from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.elements import ColumnElement

from app.modules.sessions.models import RefreshTokenRecord, UserSession


class SessionRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get(self, session_id: UUID) -> UserSession | None:
        return await self.session.get(UserSession, session_id)

    async def by_refresh_hash(self, token_hash: str) -> UserSession | None:
        return await self.session.scalar(select(UserSession).where(UserSession.refresh_token_hash == token_hash))

    async def token_record(self, token_hash: str) -> RefreshTokenRecord | None:
        return await self.session.scalar(
            select(RefreshTokenRecord).where(RefreshTokenRecord.token_hash == token_hash)
        )

    async def active_for_user(self, username: str) -> list[UserSession]:
        return list(await self.session.scalars(
            select(UserSession).where(*self._active_filters(username))
        ))

    async def count_active_for_user(self, username: str) -> int:
        count = await self.session.scalar(
            select(func.count()).select_from(UserSession).where(*self._active_filters(username))
        )
        return int(count or 0)

    @staticmethod
    def _active_filters(username: str) -> tuple[ColumnElement[bool], ...]:
        return (
            UserSession.user_id == username,
            UserSession.revoked_at.is_(None),
            UserSession.expires_at > datetime.now(timezone.utc),
        )

    async def revoke(self, user_session: UserSession) -> None:
        user_session.revoked_at = datetime.now(timezone.utc)
