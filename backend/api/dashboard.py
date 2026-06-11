from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import datetime, date, timedelta
from collections import defaultdict
from ..core.database import get_db
from ..core.models import Trade, Bot, BotStatus, BacktestResult

router = APIRouter()


@router.get("/summary")
async def dashboard_summary(db: AsyncSession = Depends(get_db)):
    today = date.today()
    today_start = datetime(today.year, today.month, today.day)
    today_end = today_start + timedelta(days=1)

    # --- Total P&L Today & Profitable Bots Today ---
    today_trades_query = await db.execute(
        select(Trade).where(
            Trade.timestamp >= today_start,
            Trade.timestamp < today_end,
            Trade.pnl.isnot(None),
        )
    )
    today_trades = today_trades_query.scalars().all()

    total_pnl_today = sum(t.pnl or 0 for t in today_trades)
    profited_bot_ids = set()
    for t in today_trades:
        if t.pnl and t.pnl > 0:
            profited_bot_ids.add(t.bot_id)
    profitable_bots_today = len(profited_bot_ids)

    # --- P&L Sparkline: cumulative P&L bucketed by hour ---
    pnl_by_hour = defaultdict(float)
    for t in today_trades:
        hour_key = t.timestamp.hour
        pnl_by_hour[hour_key] += t.pnl or 0
    if pnl_by_hour:
        min_hour = min(pnl_by_hour.keys())
        max_hour = max(pnl_by_hour.keys())
        pnl_sparkline = []
        cumulative = 0.0
        for h in range(min_hour, max_hour + 1):
            cumulative += pnl_by_hour.get(h, 0.0)
            pnl_sparkline.append(round(cumulative, 2))
    else:
        pnl_sparkline = []

    # --- Open Positions (trades with null pnl) ---
    open_positions_query = await db.execute(select(Trade).where(Trade.pnl.is_(None)))
    open_trades = open_positions_query.scalars().all()
    open_positions = len(open_trades)
    open_symbols = len(set(t.symbol for t in open_trades))

    # --- Drawdown: worst max_drawdown from BacktestResult for running bots, fallback to bots' max_daily_loss ---
    running_bots_query = await db.execute(select(Bot).where(Bot.status == BotStatus.RUNNING))
    running_bots = running_bots_query.scalars().all()
    running_bot_ids = [b.id for b in running_bots]

    max_drawdown_pct = 0.0
    max_allowed_drawdown = 5.0
    drawdown_sparkline = []

    if running_bot_ids:
        worst_query = await db.execute(
            select(func.min(BacktestResult.max_drawdown)).where(
                BacktestResult.bot_id.in_(running_bot_ids),
                BacktestResult.max_drawdown.isnot(None),
            )
        )
        worst = worst_query.scalar()
        if worst is not None:
            max_drawdown_pct = round(worst, 2)

        if running_bots:
            max_allowed_drawdown = max(b.max_daily_loss for b in running_bots)

        # --- Drawdown Sparkline: use equity_curve from the most recent backtest result of a running bot ---
        latest_backtest_query = await db.execute(
            select(BacktestResult)
            .where(
                BacktestResult.bot_id.in_(running_bot_ids),
                BacktestResult.equity_curve.isnot(None),
            )
            .order_by(BacktestResult.created_at.desc())
            .limit(1)
        )
        latest = latest_backtest_query.scalar_one_or_none()
        if latest and latest.equity_curve:
            curve = latest.equity_curve
            if isinstance(curve, list) and len(curve) > 1:
                # Convert equity values to drawdown percentages from peak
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
        "total_pnl_today": round(total_pnl_today, 2),
        "profitable_bots_today": profitable_bots_today,
        "open_positions": open_positions,
        "open_positions_symbols": open_symbols,
        "max_drawdown": -abs(max_drawdown_pct),
        "max_allowed_drawdown": max_allowed_drawdown,
        "pnl_sparkline": pnl_sparkline,
        "drawdown_sparkline": drawdown_sparkline,
    }
