"""
API endpoints for managing and running strategy scripts.
Backtest and optimization logic delegated to the services layer.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from ..scripts.base import get_script, list_scripts
from ..scripts.runner import run_backtest
from ..core.datafeed import fetch_historical_data
from ..services.backtesting import (
    simulate_portfolio,
    compute_metrics,
    compute_composite_score,
)
from ..services.optimization import (
    build_trial_params,
    run_study,
    format_optimization_result,
)

router = APIRouter()


class ScriptInfoResponse(BaseModel):
    name: str
    description: str
    params: dict
    param_count: int


class ScriptRunRequest(BaseModel):
    script_name: str
    params: dict = {}
    symbol: str = "SPY"
    start_date: str = "2020-01-01"
    end_date: str = "2024-12-31"
    initial_capital: float = 10000.0


class ScriptRunResponse(BaseModel):
    total_pnl: float
    max_drawdown: float
    profitable_trades: int
    total_trades: int
    profit_factor: Optional[float] = None
    sharpe_ratio: float = 0
    final_capital: float = 0
    equity_curve: list = []
    trades: list = []


class ScriptOptimizeRequest(BaseModel):
    script_name: str
    symbol: str = "SPY"
    total_trials: int = 100
    initial_capital: float = 10000.0


class ScriptOptimizeResponse(BaseModel):
    best_params: dict
    best_total_pnl: float
    best_max_drawdown: float
    best_profitable_trades: int
    best_profit_factor: Optional[float] = None
    top_results: list


# ──────────────────────────────────────────────
#  Endpoints
# ──────────────────────────────────────────────


@router.get("/", response_model=list[ScriptInfoResponse])
async def list_all_scripts():
    """List all registered strategy scripts."""
    return list_scripts()


@router.get("/{script_name}", response_model=ScriptInfoResponse)
async def get_script_info(script_name: str):
    """Get details of a specific strategy script."""
    spec = get_script(script_name)
    if not spec:
        raise HTTPException(status_code=404, detail=f"Script '{script_name}' not found")
    return ScriptInfoResponse(
        name=spec.name,
        description=spec.description,
        params=spec.params,
        param_count=len(spec.params),
    )


@router.post("/run", response_model=ScriptRunResponse)
async def run_strategy_script(data: ScriptRunRequest):
    """Run a strategy script backtest and return key metrics."""
    try:
        result = run_backtest(
            script_name=data.script_name,
            params=data.params,
            symbol=data.symbol,
            start_date=data.start_date,
            end_date=data.end_date,
            initial_capital=data.initial_capital,
        )
        return ScriptRunResponse(**result)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Backtest failed: {str(e)}")


@router.post("/optimize", response_model=ScriptOptimizeResponse)
async def optimize_strategy_script(data: ScriptOptimizeRequest):
    """Run hyperparameter optimization on a strategy script."""
    spec = get_script(data.script_name)
    if not spec:
        raise HTTPException(status_code=404, detail=f"Script '{data.script_name}' not found")

    df = fetch_historical_data(data.symbol, "2020-01-01", "2024-12-31")
    if df is None or df.empty:
        raise HTTPException(status_code=400, detail=f"No data for {data.symbol}")

    trial_results: list[dict] = []

    def objective(trial):
        params = build_trial_params(trial, spec.params)
        try:
            sig_result = spec.run_func(df, params)
            entries = sig_result.get("entries")
            exits = sig_result.get("exits")
            if entries is None or exits is None:
                return -999.0

            portfolio = simulate_portfolio(
                df["close"],
                entries=entries,
                exits=exits,
                initial_capital=data.initial_capital,
            )
            metrics = compute_metrics(portfolio, data.initial_capital)
            score = compute_composite_score(metrics)

            trial_results.append(
                {
                    "params": dict(params),
                    "composite_score": round(score, 4),
                    "total_pnl": metrics["total_pnl"],
                    "max_drawdown": metrics["max_drawdown"],
                    "sharpe_ratio": metrics["sharpe_ratio"],
                    "win_rate": metrics["win_rate"],
                    "total_trades": metrics["total_trades"],
                    "profitable_trades": metrics["profitable_trades"],
                    "profit_factor": metrics["profit_factor"],
                }
            )
            return score
        except Exception:
            return -999.0

    study = run_study(objective, n_trials=data.total_trials)
    result = format_optimization_result(study, trial_results)

    return ScriptOptimizeResponse(
        best_params=result["best_params"],
        best_total_pnl=result["best_total_pnl"],
        best_max_drawdown=result["best_max_drawdown"],
        best_profitable_trades=result["best_profitable_trades"],
        best_profit_factor=result["best_profit_factor"],
        top_results=result["top_results"],
    )
