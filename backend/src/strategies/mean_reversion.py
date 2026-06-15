import random
from src.core.base_interfaces import BaseStrategy
from src.core.models import MarketTick


class MeanReversionRSI(BaseStrategy):
    """Classic Overbought/Oversold Relative Strength Index trading algorithm."""

    def on_tick(self, tick: MarketTick) -> str:
        rsi_floor = self.parameters.get("rsi_floor", 30)
        rsi_ceiling = self.parameters.get("rsi_ceiling", 70)

        # In execution production, you would compute real calculations out of a data cache array.
        # Generating a simulated RSI step metric value to showcase interaction.
        simulated_rsi = random.uniform(15, 85)

        if simulated_rsi < rsi_floor:
            return "BUY"
        elif simulated_rsi > rsi_ceiling:
            return "SELL"
        return "HOLD"
