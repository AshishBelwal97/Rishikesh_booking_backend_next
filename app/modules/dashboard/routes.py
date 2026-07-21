from fastapi import APIRouter, Depends

from app.common.deps import require_roles
from app.modules.auth.models import UserRole
from app.modules.dashboard.schemas import DashboardStats
from app.modules.dashboard.service import get_dashboard_stats

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])

view_dashboard = require_roles(UserRole.ADMIN, UserRole.SUPER_ADMIN, UserRole.VENDOR)


@router.get("/stats", response_model=DashboardStats, dependencies=[Depends(view_dashboard)])
async def stats():
    return await get_dashboard_stats()
