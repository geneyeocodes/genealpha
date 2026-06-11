"""
Script runner — loads a strategy spec, fetches data, runs backtest via services layer,
and returns consolidated metrics.
"""

from typing import Optional, Dict, Any
from ..core.datafeed import fetch_historical_data
from ..services.backtesting import simulate_portfolio, compute_metrics
from .base import get_script, list_scripts


def run_backtest(
    script_name: str,
    params: Dict[str, Any],
    symbol: str = "SPY",
    start_date: str = "2020-01-01",
    end_date: str = "2024-12-31",
    initial_capital: float = 10000.0,
    size_pct: float = 0.95,
) -> dict:
    spec = get_script(script_name)
    if spec is None:
        raise ValueError(f"Strategy script '{script_name}' not found. Available: {list_scripts()}")

    df = fetch_historical_data(symbol, start_date, end_date, interval="1d")
    if df is None or df.empty:
        raise ValueError(f"No historical data for {symbol} from {start_date} to {end_date}")

    result = spec.run_func(df, params)
    entries = result.get("entries")
    exits = result.get("exits")
    if entries is None or exits is None:
        raise ValueError("Script must return 'entries' and 'exits' as pd.Series or array-like")

    portfolio = simulate_portfolio(df["close"], entries, exits, initial_capital)
    metrics = compute_metrics(portfolio, initial_capital)

    return metrics
