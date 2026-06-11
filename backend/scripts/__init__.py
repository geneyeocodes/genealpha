from .base import StrategySpec, strategy_spec, registry
from .runner import run_backtest
from . import sma_crossover
from . import rsi_reversal
from . import market_neutral_statistical_arbitrage

__all__ = ["StrategySpec", "strategy_spec", "registry", "run_backtest"]
