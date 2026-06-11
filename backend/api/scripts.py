"""
API endpoints for managing and running strategy scripts.
Backtest and optimization logic delegated to the services layer.
"""

from fastapi import APIRouter, HTTPException
from typing import Optional
from ..core.schemas import (
    ScriptInfoResponse,
    ScriptRunRequest,
    ScriptRunResponse,
    ScriptOptimizeRequest,
    ScriptOptimizeResponse,
)
from ..scripts.base import get_script, list_scripts
from ..scripts.runner import run_backtest
from ..services.optimization import run_optimization

router = APIRouter()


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

    result = run_optimization(spec, data.symbol, data.total_trials, data.initial_capital)

    return ScriptOptimizeResponse(
        best_params=result["best_params"],
        best_total_pnl=result["best_total_pnl"],
        best_max_drawdown=result["best_max_drawdown"],
        best_profitable_trades=result["best_profitable_trades"],
        best_profit_factor=result["best_profit_factor"],
        top_results=result["top_results"],
    )
