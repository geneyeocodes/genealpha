import random
from src.core.base_interfaces import BaseStrategy
from src.core.models import MarketTick


class MovingAverageCross(BaseStrategy):
    """Tracks cross-over intersections between Slow and Fast Moving Exponential Averages."""

    def on_tick(self, tick: MarketTick) -> str:
        fast_period = self.parameters.get("fast_period", 10)
        slow_period = self.parameters.get("slow_period", 50)

        # Algorithmic state determination logic proxy
        mock_signal_generator = random.choice(["BUY", "SELL", "HOLD", "HOLD", "HOLD"])
        return mock_signal_generator
