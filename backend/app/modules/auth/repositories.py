from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.models import EmailVerificationToken, PasswordResetToken


class AuthTokenRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def reset_by_hash(self, token_hash: str) -> PasswordResetToken | None:
        return await self.session.scalar(
            select(PasswordResetToken).where(PasswordResetToken.token_hash == token_hash)
        )

    async def verification_by_hash(self, token_hash: str) -> EmailVerificationToken | None:
        return await self.session.scalar(
            select(EmailVerificationToken).where(EmailVerificationToken.token_hash == token_hash)
        )

    async def invalidate_resets(self, username: str, used_at: datetime) -> None:
        rows = await self.session.scalars(
            select(PasswordResetToken).where(
                PasswordResetToken.user_id == username,
                PasswordResetToken.used_at.is_(None),
            )
        )
        for row in rows:
            row.used_at = used_at
