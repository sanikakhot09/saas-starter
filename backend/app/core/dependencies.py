from collections.abc import Callable
from datetime import datetime, timezone
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_access_token
from app.db.session import get_db
from app.modules.sessions.models import UserSession
from app.modules.users.models import User

bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    session: AsyncSession = Depends(get_db),
) -> User:
    if credentials is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Authentication required")
    decoded = decode_access_token(credentials.credentials)
    if decoded is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired access token")
    user_id, session_id = decoded
    user = await session.get(User, user_id)
    user_session = await session.get(UserSession, session_id)
    if (
        user is None or not user.is_active or user_session is None
        or user_session.user_id != user.username or user_session.revoked_at is not None
        or _aware(user_session.expires_at) <= datetime.now(timezone.utc)
    ):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Session is no longer active")
    return user


def require_role(*allowed_roles: str) -> Callable:
    async def role_dependency(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed_roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Insufficient permissions")
        return user

    return role_dependency


def current_session_id(credentials: HTTPAuthorizationCredentials | None) -> UUID | None:
    if credentials is None:
        return None
    decoded = decode_access_token(credentials.credentials)
    return decoded[1] if decoded else None


def _aware(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value
