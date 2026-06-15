from typing import List, Dict, Any
from src.core.models import MarketTick
from src.core.base_interfaces import BaseStrategy


class HistoricalBacktestEngine:
    """Executes high-performance historic analysis iterations in compressed memory time."""

    @staticmethod
    async def run_backtest(
        strategy_class: type[BaseStrategy], parameters: dict, historical_data: List[MarketTick]
    ) -> Dict[str, Any]:
        sandbox_strategy = strategy_class(bot_id="backtest_sandbox", parameters=parameters)

        trades_executed = 0
        balance = 10000.0
        position = 0

        for tick in historical_data:
            signal = sandbox_strategy.on_tick(tick)
            if signal == "BUY" and balance >= tick.price:
                balance -= tick.price
                position += 1
                trades_executed += 1
            elif signal == "SELL" and position > 0:
                balance += tick.price
                position -= 1
                trades_executed += 1

        final_equity = balance + (position * historical_data[-1].price if historical_data else 0)
        return {
            "final_equity": final_equity,
            "roi_pct": ((final_equity - 10000.0) / 10000.0) * 100,
            "total_trades": trades_executed,
        }

    @classmethod
    async def run_optimization_sweep(
        cls, strategy_class: type[BaseStrategy], parameter_grid: List[dict], historical_data: List[MarketTick]
    ) -> List[Dict[str, Any]]:
        results = []
        for params in parameter_grid:
            metrics = await cls.run_backtest(strategy_class, params, historical_data)
            results.append({"parameters": params, "metrics": metrics})
        # Sort matrix outcomes by best metric returns
        results.sort(key=lambda x: x["metrics"]["roi_pct"], reverse=True)
        return results
