"""
Shared backtesting utilities extracted from API handlers.
Contains metrics computation, portfolio simulation, and result formatting.
"""

from typing import Optional
import pandas as pd
import vectorbt as vbt


def simulate_portfolio(
    close: pd.Series,
    entries: pd.Series,
    exits: pd.Series,
    initial_capital: float = 10000.0,
) -> "vbt.Portfolio":
    """Run a vectorbt portfolio simulation from entry/exit signals."""
    return vbt.Portfolio.from_signals(
        close,
        entries=entries,
        exits=exits,
        init_cash=initial_capital,
        size=0.95,
        size_type="percent",
        freq="d",
    )


def compute_metrics(
    portfolio: "vbt.Portfolio",
    initial_capital: float,
) -> dict:
    """
    Extract key performance metrics from a vectorbt Portfolio.

    Returns a dict with:
        total_pnl, max_drawdown, sharpe_ratio, win_rate, total_trades,
        profitable_trades, profit_factor, final_capital, equity_curve, trades
    """
    equity_curve = portfolio.value()
    daily_returns = equity_curve.pct_change().dropna()
    final_value = float(equity_curve.iloc[-1])
    total_pnl = float((final_value / initial_capital - 1) * 100)

    # Drawdown
    peak = equity_curve.cummax()
    dd = ((equity_curve - peak) / peak) * 100
    max_dd = float(dd.min())

    # Sharpe ratio (annualized)
    sharpe = (
        float(daily_returns.mean() / daily_returns.std() * (252**0.5))
        if len(daily_returns) > 0 and daily_returns.std() > 0
        else 0.0
    )

    # Trades DataFrame — handles vectorbt API differences across versions
    trades_obj = portfolio.trades() if callable(portfolio.trades) else portfolio.trades
    records_readable = getattr(trades_obj, "records_readable", None)
    trades_df: pd.DataFrame = (
        records_readable if records_readable is not None else pd.DataFrame(getattr(trades_obj, "records", []))
    )

    total_trades = len(trades_df)
    profitable_count = len(trades_df[trades_df["PnL"] > 0]) if total_trades > 0 else 0
    win_rate = (profitable_count / max(total_trades, 1)) * 100

    # Profit factor
    gross_profit = trades_df[trades_df["PnL"] > 0]["PnL"].sum() if profitable_count > 0 else 0
    gross_loss = abs(trades_df[trades_df["PnL"] < 0]["PnL"].sum()) if (total_trades - profitable_count) > 0 else 0
    pf = gross_profit / gross_loss if gross_loss > 0 else (float("inf") if gross_profit > 0 else None)

    # Trade records as list-of-dicts
    trade_records = []
    if not trades_df.empty:
        cols = [c for c in trades_df.columns if c != "Column"]
        for _, row in trades_df.iterrows():
            rec = {c: row[c] for c in cols}
            for k, v in rec.items():
                if isinstance(v, (pd.Timestamp, pd._libs.tslibs.timestamps.Timestamp)):
                    rec[k] = str(v)
                elif isinstance(v, (pd.Series, pd.Index)):
                    rec[k] = str(v)
            trade_records.append(rec)

    equity_list = [round(float(v), 2) for v in equity_curve]

    return {
        "total_pnl": round(total_pnl, 2),
        "max_drawdown": round(float(max_dd), 2),
        "sharpe_ratio": round(float(sharpe), 2),
        "win_rate": round(win_rate, 2),
        "total_trades": total_trades,
        "profitable_trades": profitable_count,
        "profit_factor": round(pf, 2) if pf is not None and pf != float("inf") else None,
        "final_capital": round(final_value, 2),
        "equity_curve": equity_list,
        "trades": trade_records,
    }


def compute_composite_score(metrics: dict) -> float:
    """
    Calculate a composite strategy score from backtest metrics.

    Weightings: 40% Sharpe, 25% return, -20% drawdown, 15% win rate.
    Each component is normalized to [0, 1] before weighting.
    """
    sharpe = metrics.get("sharpe_ratio", 0)
    total_pnl = metrics.get("total_pnl", 0)
    max_dd = abs(metrics.get("max_drawdown", 0))
    win_rate = metrics.get("win_rate", 0)

    return (
        0.40 * (max(0, min(sharpe / 5.0, 1.0)))
        + 0.25 * (max(0, min(total_pnl / 200.0, 1.0)))
        - 0.20 * (max(0, min(max_dd / 50.0, 1.0)))
        + 0.15 * (win_rate / 100.0)
    )
