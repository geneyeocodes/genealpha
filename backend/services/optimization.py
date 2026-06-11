"""
Hyperparameter optimization service.
Orchestrates Optuna studies on strategy scripts.
"""

from typing import Callable, Optional
import optuna
import pandas as pd
from ..core.datafeed import fetch_historical_data
from ..scripts.base import StrategySpec
from ..services.backtesting import simulate_portfolio, compute_metrics, compute_composite_score


def build_trial_params(
    trial: optuna.Trial,
    param_specs: dict,
) -> dict:
    """Convert strategy param specs into Optuna suggestions for one trial."""
    params = {}
    for pname, pspec in param_specs.items():
        ptype = pspec.get("type", "int")
        pmin = pspec.get("min", 0)
        pmax = pspec.get("max", 100)
        if ptype == "int":
            params[pname] = trial.suggest_int(pname, int(pmin), int(pmax))
        else:
            params[pname] = trial.suggest_float(pname, float(pmin), float(pmax))
    return params


def run_optimization(
    spec: StrategySpec,
    symbol: str = "SPY",
    total_trials: int = 100,
    initial_capital: float = 10000.0,
) -> dict:
    """
    Run a complete hyperparameter optimization study on a strategy spec.

    Fetches market data, builds an Optuna study, executes trials,
    and returns the best results with top-k trial details.
    """
    df = fetch_historical_data(symbol, "2020-01-01", "2024-12-31")
    if df is None or df.empty:
        raise ValueError(f"No historical data for {symbol}")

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
                initial_capital=initial_capital,
            )
            metrics = compute_metrics(portfolio, initial_capital)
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

    study = _run_study(objective, n_trials=total_trials)
    result = _format_optimization_result(study, trial_results)

    return result


def _run_study(
    objective_func: Callable,
    n_trials: int = 100,
    direction: str = "maximize",
    seed: Optional[int] = None,
) -> optuna.Study:
    """Create and run an Optuna study."""
    sampler = optuna.samplers.TPESampler(seed=seed)
    study = optuna.create_study(direction=direction, sampler=sampler)
    study.optimize(objective_func, n_trials=n_trials, show_progress_bar=False)
    return study


def _format_optimization_result(
    study: optuna.Study,
    results_registry: list[dict],
    top_k: int = 20,
) -> dict:
    """
    Format a completed study into a clean result dict.
    """
    results_registry.sort(key=lambda r: r.get("composite_score", 0), reverse=True)
    best = results_registry[0] if results_registry else {}

    return {
        "best_params": best.get("params", {}),
        "best_composite_score": best.get("composite_score", 0),
        "best_total_pnl": best.get("total_pnl", 0),
        "best_max_drawdown": best.get("max_drawdown", 0),
        "best_profitable_trades": best.get("profitable_trades", 0),
        "best_profit_factor": best.get("profit_factor"),
        "top_results": results_registry[:top_k],
    }


def run_study(
    objective_func: Callable,
    n_trials: int = 100,
    direction: str = "maximize",
    seed: Optional[int] = None,
) -> optuna.Study:
    """Public wrapper for creating and running an Optuna study."""
    return _run_study(objective_func, n_trials, direction, seed)


def format_optimization_result(
    study: optuna.Study,
    results_registry: list[dict],
    top_k: int = 20,
) -> dict:
    """Public wrapper for formatting optimization results."""
    return _format_optimization_result(study, results_registry, top_k)
