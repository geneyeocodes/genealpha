from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from ..core.database import get_db
from ..services.dashboard import (
    get_daily_pnl_summary,
    get_open_positions_summary,
    get_drawdown_summary,
)

router = APIRouter()


@router.get("/summary")
async def dashboard_summary(db: AsyncSession = Depends(get_db)):
    """Aggregate dashboard summary statistics."""
    pnl = await get_daily_pnl_summary(db)
    positions = await get_open_positions_summary(db)
    drawdown = await get_drawdown_summary(db)

    return {**pnl, **positions, **drawdown}
