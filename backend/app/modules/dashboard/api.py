from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import require_role
from app.core.responses import success
from app.db.session import get_db
from app.modules.dashboard.services import DashboardService
from app.modules.users.models import User

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/overview")
async def overview(
    user: User = Depends(require_role("ADMIN", "SUPER_ADMIN")),
    session: AsyncSession = Depends(get_db),
):
    return success(await DashboardService(session).overview(user.username))


@router.get("/audit-logs")
async def audit_logs(
    limit: int = Query(default=20, ge=1, le=100),
    user: User = Depends(require_role("ADMIN", "SUPER_ADMIN")),
    session: AsyncSession = Depends(get_db),
):
    return success({"items": await DashboardService(session).audit_logs(limit)})
