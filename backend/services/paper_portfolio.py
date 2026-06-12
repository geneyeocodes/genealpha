"""
In-memory paper portfolio engine.
Simulates account balance, positions, and P&L for paper-mode bots.
"""

import asyncio
import logging
from typing import Optional, Dict, List
from datetime import datetime
from ..core.config import get_settings

logger = logging.getLogger(__name__)


class PaperPosition:
    """Represents an open position in the paper portfolio."""

    def __init__(self, symbol: str, quantity: float, avg_entry_price: float):
        self.symbol = symbol
        self.quantity = quantity  # positive = long, negative = short
        self.avg_entry_price = avg_entry_price

    @property
    def market_value(self) -> float:
        return self.quantity * self.avg_entry_price

    def unrealized_pnl(self, current_price: float) -> float:
        return self.quantity * (current_price - self.avg_entry_price)

    def __repr__(self) -> str:
        return f"PaperPosition(symbol={self.symbol}, qty={self.quantity}, entry={self.avg_entry_price:.2f})"


class PaperPortfolio:
    """
    Manages per-bot paper trading state.
    Each bot gets its own isolated portfolio with an initial balance.
    """

    def __init__(self):
        self.settings = get_settings()
        self._initial_balance: float = getattr(self.settings, "paper_initial_balance", 100_000.0)
        self._locks: Dict[str, asyncio.Lock] = {}
        self._cash: Dict[str, float] = {}
        self._positions: Dict[str, Dict[str, PaperPosition]] = {}  # bot_id -> {symbol -> Position}
        self._realized_pnl: Dict[str, float] = {}
        self._trade_count: Dict[str, int] = {}
        self._initialized: Dict[str, bool] = {}

    def _lock(self, bot_id: str) -> asyncio.Lock:
        if bot_id not in self._locks:
            self._locks[bot_id] = asyncio.Lock()
        return self._locks[bot_id]

    async def ensure_initialized(self, bot_id: str) -> None:
        """Initialize portfolio for a bot if not already done."""
        if not self._initialized.get(bot_id):
            self._cash[bot_id] = self._initial_balance
            self._positions[bot_id] = {}
            self._realized_pnl[bot_id] = 0.0
            self._trade_count[bot_id] = 0
            self._initialized[bot_id] = True
            logger.info("Paper portfolio initialized for bot %s with $%.2f", bot_id, self._initial_balance)

    async def execute_trade(
        self,
        bot_id: str,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
    ) -> dict:
        """
        Execute a simulated trade. Returns dict with execution details.
        side: "BUY" or "SELL"
        """
        async with self._lock(bot_id):
            await self.ensure_initialized(bot_id)

            cash = self._cash[bot_id]
            positions = self._positions[bot_id]
            cost = quantity * price
            exec_result = {
                "success": False,
                "reason": "",
                "cash_remaining": cash,
                "position_qty": 0,
                "avg_entry": 0.0,
            }

            if side.upper() == "BUY":
                if cost > cash:
                    # Scale down to available cash
                    quantity = (cash // price) if price > 0 else 0
                    if quantity <= 0:
                        exec_result["reason"] = "Insufficient funds"
                        return exec_result
                    cost = quantity * price

                cash -= cost

                if symbol in positions:
                    pos = positions[symbol]
                    # Average entry for long positions
                    total_qty = pos.quantity + quantity
                    total_cost = (pos.quantity * pos.avg_entry_price) + cost
                    pos.avg_entry_price = total_cost / total_qty if total_qty > 0 else 0
                    pos.quantity = total_qty
                else:
                    positions[symbol] = PaperPosition(symbol, quantity, price)

                self._trade_count[bot_id] += 1

            elif side.upper() == "SELL":
                if symbol not in positions:
                    exec_result["reason"] = f"No open position in {symbol}"
                    return exec_result

                pos = positions[symbol]
                sell_qty = min(quantity, pos.quantity)
                if sell_qty <= 0:
                    exec_result["reason"] = "Nothing to sell"
                    return exec_result

                # Realize P&L on the portion being sold
                realized = sell_qty * (price - pos.avg_entry_price)
                self._realized_pnl[bot_id] += realized

                cash += sell_qty * price
                pos.quantity -= sell_qty

                if pos.quantity <= 0:
                    del positions[symbol]

                self._trade_count[bot_id] += 1

            self._cash[bot_id] = cash

            exec_result["success"] = True
            exec_result["cash_remaining"] = cash
            exec_result["position_qty"] = positions.get(symbol, PaperPosition(symbol, 0, 0)).quantity
            exec_result["avg_entry"] = positions.get(symbol, PaperPosition(symbol, 0, 0)).avg_entry_price
            exec_result["realized_pnl"] = self._realized_pnl[bot_id]

            logger.info(
                "Paper %s: %s %s %.4f @ $%.2f | cash=%.2f, realized_pnl=%.2f",
                bot_id[:8],
                side,
                quantity,
                symbol,
                price,
                cash,
                self._realized_pnl[bot_id],
            )

            return exec_result

    async def get_state(self, bot_id: str) -> Optional[dict]:
        """Return full portfolio snapshot for a bot."""
        if not self._initialized.get(bot_id):
            return None

        async with self._lock(bot_id):
            cash = self._cash[bot_id]
            positions = self._positions[bot_id]
            total_market_value = cash
            open_positions_list = []

            for sym, pos in positions.items():
                mv = pos.market_value
                total_market_value += mv
                open_positions_list.append(
                    {
                        "symbol": sym,
                        "quantity": pos.quantity,
                        "avg_entry_price": round(pos.avg_entry_price, 2),
                    }
                )

            return {
                "bot_id": bot_id,
                "initial_balance": self._initial_balance,
                "cash_balance": round(cash, 2),
                "total_equity": round(total_market_value, 2),
                "open_positions": open_positions_list,
                "realized_pnl": round(self._realized_pnl.get(bot_id, 0.0), 2),
                "total_trades": self._trade_count.get(bot_id, 0),
            }

    async def reset(self, bot_id: str) -> None:
        """Reset a bot's paper portfolio to initial state."""
        async with self._lock(bot_id):
            self._cash[bot_id] = self._initial_balance
            self._positions[bot_id] = {}
            self._realized_pnl[bot_id] = 0.0
            self._trade_count[bot_id] = 0
            logger.info("Paper portfolio reset for bot %s", bot_id)


# Singleton instance
paper_portfolio = PaperPortfolio()
