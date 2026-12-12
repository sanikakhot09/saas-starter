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


@router.delete("/audit-logs")
async def clear_audit_logs(
    user: User = Depends(require_role("SUPER_ADMIN")),
    session: AsyncSession = Depends(get_db),
):
    deleted_count = await DashboardService(session).clear_audit_logs(user.id)
    return success(
        {"deleted_count": deleted_count},
        message="Audit logs cleared successfully",
    )
