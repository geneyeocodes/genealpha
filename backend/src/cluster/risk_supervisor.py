import logging
from typing import List, Any
from src.core.models import BotStatus

logger = logging.getLogger("RiskSupervisor")


class PortfolioRiskSupervisor:
    """Evaluates dynamic portfolio thresholds across worker containers to protect balances."""

    def __init__(self, portfolio_id: str, max_daily_drawdown_pct: float, initial_equity: float):
        self.portfolio_id = portfolio_id
        self.max_daily_drawdown_pct = max_daily_drawdown_pct
        self.initial_equity = initial_equity
        self.current_equity = initial_equity
        self.is_circuit_broken = False
        self.monitored_workers: List[Any] = []

    def register_worker(self, worker):
        self.monitored_workers.append(worker)

    def update_portfolio_equity(self, balance_delta: float):
        if self.is_circuit_broken:
            return

        self.current_equity += balance_delta
        self._evaluate_risk_rules()

    def _evaluate_risk_rules(self):
        drawdown_pct = ((self.initial_equity - self.current_equity) / self.initial_equity) * 100

        if drawdown_pct >= self.max_daily_drawdown_pct:
            logger.critical(f"[RISK SYSTEM] Circuit Breaker Tripped on portfolio: {self.portfolio_id}!")
            self._trigger_emergency_stop()

    def _trigger_emergency_stop(self):
        self.is_circuit_broken = True
        for worker in self.monitored_workers:
            worker.pause()
            worker.status = BotStatus.ERROR
        logger.critical("All sub-cluster engines force-halted cleanly.")
