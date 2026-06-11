"""
Hyperparameter optimization service.
Orchestrates Optuna studies on strategy scripts.
"""

from typing import Callable, Optional
import optuna
import pandas as pd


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


def run_study(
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


def format_optimization_result(
    study: optuna.Study,
    results_registry: list[dict],
    top_k: int = 20,
) -> dict:
    """
    Format a completed study into a clean result dict.

    Args:
        study: The completed Optuna study.
        results_registry: List of per-trial result dicts (appended by objective).
        top_k: Number of top results to include.

    Returns:
        Dict with best_params, best_composite_score, best_total_pnl,
        best_max_drawdown, best_profitable_trades, best_profit_factor, top_results.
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
