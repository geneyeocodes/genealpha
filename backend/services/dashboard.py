"""
Dashboard aggregation service.
Computes summary statistics for the dashboard /summary endpoint.
"""

from datetime import datetime, date, timedelta
from collections import defaultdict
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from ..core.models import Trade, Bot, BotStatus, BacktestResult


async def get_daily_pnl_summary(db: AsyncSession) -> dict:
    """Compute today's P&L, profitable bots count, and hourly P&L sparkline."""
    today = date.today()
    today_start = datetime(today.year, today.month, today.day)
    today_end = today_start + timedelta(days=1)

    trades_query = await db.execute(
        select(Trade).where(
            Trade.timestamp >= today_start,
            Trade.timestamp < today_end,
            Trade.pnl.isnot(None),
        )
    )
    today_trades = trades_query.scalars().all()

    total_pnl_today = sum(t.pnl or 0 for t in today_trades)
    profited_bot_ids = {t.bot_id for t in today_trades if t.pnl and t.pnl > 0}

    # Cumulative P&L bucketed by hour
    pnl_by_hour: dict[int, float] = defaultdict(float)
    for t in today_trades:
        pnl_by_hour[t.timestamp.hour] += t.pnl or 0

    pnl_sparkline = []
    if pnl_by_hour:
        min_hour = min(pnl_by_hour)
        max_hour = max(pnl_by_hour)
        cumulative = 0.0
        for h in range(min_hour, max_hour + 1):
            cumulative += pnl_by_hour.get(h, 0.0)
            pnl_sparkline.append(round(cumulative, 2))

    return {
        "total_pnl_today": round(total_pnl_today, 2),
        "profitable_bots_today": len(profited_bot_ids),
        "pnl_sparkline": pnl_sparkline,
    }


async def get_open_positions_summary(db: AsyncSession) -> dict:
    """Compute open positions count and unique symbols."""
    open_query = await db.execute(select(Trade).where(Trade.pnl.is_(None)))
    open_trades = open_query.scalars().all()
    return {
        "open_positions": len(open_trades),
        "open_positions_symbols": len({t.symbol for t in open_trades}),
    }


async def get_drawdown_summary(db: AsyncSession) -> dict:
    """
    Compute max drawdown and drawdown sparkline for running bots.
    Falls back to max_daily_loss from Bot config.
    """
    running_bots_query = await db.execute(select(Bot).where(Bot.status == BotStatus.RUNNING))
    running_bots = running_bots_query.scalars().all()
    running_bot_ids = [b.id for b in running_bots]

    max_drawdown_pct = 0.0
    max_allowed_drawdown = 5.0
    drawdown_sparkline = []

    if running_bot_ids:
        # Worst max_drawdown among running bots
        worst_query = await db.execute(
            select(func.min(BacktestResult.max_drawdown)).where(
                BacktestResult.bot_id.in_(running_bot_ids),
                BacktestResult.max_drawdown.isnot(None),
            )
        )
        worst = worst_query.scalar()
        if worst is not None:
            max_drawdown_pct = round(worst, 2)

        # Max allowed from bot configs
        max_allowed_drawdown = max(b.max_daily_loss for b in running_bots)

        # Drawdown sparkline from most recent backtest equity curve
        latest_bt_query = await db.execute(
            select(BacktestResult)
            .where(
                BacktestResult.bot_id.in_(running_bot_ids),
                BacktestResult.equity_curve.isnot(None),
            )
            .order_by(BacktestResult.created_at.desc())
            .limit(1)
        )
        latest = latest_bt_query.scalar_one_or_none()
        if latest and latest.equity_curve:
            curve = latest.equity_curve
            if isinstance(curve, list) and len(curve) > 1:
                peak = curve[0]
                dd_values = []
                for v in curve:
                    if v > peak:
                        peak = v
                    dd_pct = round(((v - peak) / peak) * 100, 2) if peak != 0 else 0
                    dd_values.append(dd_pct)
                # Sample down to 12 points if too large
                if len(dd_values) > 12:
                    step = len(dd_values) / 12
                    sampled = []
                    for i in range(12):
                        idx = int(i * step)
                        sampled.append(dd_values[min(idx, len(dd_values) - 1)])
                    drawdown_sparkline = sampled
                else:
                    drawdown_sparkline = dd_values

    return {
        "max_drawdown": -abs(max_drawdown_pct),
        "max_allowed_drawdown": max_allowed_drawdown,
        "drawdown_sparkline": drawdown_sparkline,
    }
