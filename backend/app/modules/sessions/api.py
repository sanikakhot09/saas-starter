from uuid import UUID

from fastapi import APIRouter, Depends
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import bearer_scheme, current_session_id, get_current_user
from app.core.responses import success
from app.db.session import get_db
from app.modules.sessions.repositories import SessionRepository
from app.modules.sessions.services import SessionService
from app.modules.settings.repositories import SettingsRepository
from app.modules.users.models import User

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.get("")
async def list_sessions(
    user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db),
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
):
    current_id = current_session_id(credentials)
    rows = await SessionRepository(session).active_for_user(user.username)
    return success({"items": [{
        "id": str(row.id), "device_info": row.device_info, "user_agent": row.user_agent,
        "ip_address": row.ip_address, "last_active": row.last_active.isoformat(),
        "created_at": row.created_at.isoformat(), "current": row.id == current_id,
    } for row in rows]})


@router.delete("/{session_id}")
async def revoke_session(
    session_id: UUID, user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db)
):
    await SessionService(session).revoke(user, session_id)
    return success(message="Session revoked")


@router.post("/logout-others")
async def logout_others(
    user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db),
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
):
    current_id = current_session_id(credentials)
    for row in await SessionRepository(session).active_for_user(user.username):
        if row.id != current_id:
            await SessionRepository(session).revoke(row)
    await SettingsRepository(session).audit(user_id=user.id, action="auth.logout_all")
    await session.commit()
    return success(message="Signed out of other devices")
