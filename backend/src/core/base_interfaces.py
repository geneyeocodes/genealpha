from abc import ABC, abstractmethod
from src.core.models import MarketTick, Order


class ExecutionDriver(ABC):
    """Abstract interface contract for running simulated or live trade calls."""

    @abstractmethod
    async def place_order(self, bot_id: str, symbol: str, side: str, qty: float, current_price: float) -> Order:
        pass


class BaseStrategy(ABC):
    """Abstract structural logic blueprint that all algorithmic strategies inherit."""

    def __init__(self, bot_id: str, parameters: dict):
        self.bot_id = bot_id
        self.parameters = parameters

    @abstractmethod
    def on_tick(self, tick: MarketTick) -> str:
        """Processes math ticks. Returns 'BUY', 'SELL', or 'HOLD'."""
        pass
