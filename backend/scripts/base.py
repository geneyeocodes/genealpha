"""
Strategy spec system.
A decorator-based approach for defining trading strategy scripts
with explicit, optimizable parameters.
"""

from typing import Callable, Dict, Any, Optional
import pandas as pd
from dataclasses import dataclass, field

# In-memory registry of all strategy specs
_registry: Dict[str, "StrategySpec"] = {}


@dataclass
class StrategySpec:
    """Metadata spec for a strategy script."""

    name: str
    description: str
    params: Dict[str, Dict[str, Any]]  # param_name -> {type, min, max, default}
    run_func: Callable  # run(data: pd.DataFrame, params: dict) -> dict
    source_code: str = ""
    category: str = ""  # NEW: e.g. "Trend Following", "Mean Reversion"
    tags: list[str] = field(default_factory=list)  # NEW: for filtering

    @property
    def param_names(self) -> list[str]:
        return list(self.params.keys())


def strategy_spec(
    name: str,
    description: str = "",
    params: Optional[Dict[str, Dict[str, Any]]] = None,
    category: str = "",
    tags: Optional[list[str]] = None,
) -> Callable:
    """
    Decorator that registers a strategy function as a StrategySpec.

    Usage:
        @strategy_spec(name="SMA Crossover", category="Trend Following", tags=["SMA", "RSI", "Trend"], params={...})
        def sma_crossover(data, params):
            ...
    """

    def decorator(func: Callable) -> Callable:
        import inspect

        spec = StrategySpec(
            name=name,
            description=description or func.__doc__ or "",
            params=params or {},
            run_func=func,
            source_code=inspect.getsource(func),
            category=category,
            tags=tags or [],
        )
        _registry[name] = spec
        return func

    return decorator


def registry() -> Dict[str, StrategySpec]:
    """Return the full strategy registry."""
    return dict(_registry)


def get_script(name: str) -> Optional[StrategySpec]:
    """Look up a strategy by name."""
    return _registry.get(name)


def list_scripts() -> list[dict]:
    """List all registered scripts with their metadata."""
    return [
        {
            "name": spec.name,
            "description": spec.description,
            "params": spec.params,
            "param_count": len(spec.params),
            "category": spec.category,
            "tags": spec.tags,
        }
        for spec in _registry.values()
    ]
