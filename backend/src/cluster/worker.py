import logging
from src.core.models import MarketTick, BotStatus
from src.core.base_interfaces import BaseStrategy, ExecutionDriver

logger = logging.getLogger("BotWorker")


class BotWorkerProcess:
    """Manages an isolated 24/7 running process environment container for single bots."""

    def __init__(self, bot_id: str, strategy: BaseStrategy, driver: ExecutionDriver):
        self.bot_id = bot_id
        self.strategy = strategy
        self.driver = driver
        self.status = BotStatus.PAUSED

    async def process_incoming_tick(self, tick: MarketTick):
        """Processes real-time ticks. Safe-blocked if paused or experiencing errors."""
        if self.status != BotStatus.RUNNING:
            return

        signal = self.strategy.on_tick(tick)

        if signal in ["BUY", "SELL"]:
            try:
                # Dispatches directly to whatever execution engine model is active
                order = await self.driver.place_order(
                    bot_id=self.bot_id, symbol=tick.symbol, side=signal, qty=1.0, current_price=tick.price
                )
                return order
            except Exception as e:
                logger.error(f"[CRITICAL] Operational execution drop on bot {self.bot_id}: {str(e)}")
                self.status = BotStatus.ERROR
                raise e

    def start(self):
        self.status = BotStatus.RUNNING
        logger.info(f"Bot runtime engine context execution active: {self.bot_id}")

    def pause(self):
        self.status = BotStatus.PAUSED
        logger.info(f"Bot runtime engine context execution locked/paused: {self.bot_id}")
