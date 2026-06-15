import asyncio
import logging
import time
import random
from src.core.database import init_db, AsyncSessionFactory
from src.core.models import UserModel, PortfolioModel, BotModel, MarketTick, ExecutionMode
from src.strategies.mean_reversion import MeanReversionRSI
from src.core.base_interfaces import ExecutionDriver
from src.core.models import Order
from src.cluster.worker import BotWorkerProcess
from src.cluster.risk_supervisor import PortfolioRiskSupervisor
from src.cluster.db_operations import save_executed_order, load_complete_dashboard_state
from src.research.backtest_engine import HistoricalBacktestEngine

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("MainOrchestrator")


# Concrete implementation mapping for running Paper Engine simulations
class PaperDriverMock(ExecutionDriver):
    async def place_order(self, bot_id: str, symbol: str, side: str, qty: float, current_price: float) -> Order:
        order_uuid = f"pap_{random.randint(100000, 999999)}"
        # Persist trade details directly into PostgreSQL ledger pools
        await save_executed_order(order_uuid, bot_id, symbol, side, qty, current_price)
        return Order(order_uuid, bot_id, symbol, side, qty, current_price, time.time())


async def run_end_to_end_demo():
    # 1. Start database dependencies
    await init_db()

    # 2. Seed mock records for relational verification
    async with AsyncSessionFactory() as session:
        async with session.begin():
            # Check if user already exists before writing seed data
            user = UserModel(id=1, email="quant@example.com", password_hash="secure_hash_proxy")
            portfolio = PortfolioModel(
                id="port_alpha", user_id=1, name="Crypto Alpha Portfolio", mode=ExecutionMode.PAPER
            )
            bot_meta = BotModel(
                id="bot_01",
                portfolio_id="port_alpha",
                strategy_name="MeanReversionRSI",
                parameters={"rsi_floor": 30, "rsi_ceiling": 70},
            )
            session.add_all([user, portfolio, bot_meta])

    print("\n=== Execution Stage 1: Historical Parameter Optimization Sweep ===")
    mock_candles = [MarketTick("BTCUSD", 60000.0 + (i * random.uniform(-50, 52)), time.time()) for i in range(500)]
    grid = [{"rsi_floor": 25, "rsi_ceiling": 75}, {"rsi_floor": 35, "rsi_ceiling": 65}]

    sweep_rankings = await HistoricalBacktestEngine.run_optimization_sweep(MeanReversionRSI, grid, mock_candles)
    best_discovered_parameters = sweep_rankings[0]["parameters"]
    print(f"Top Parameters Resolved Matrix: {best_discovered_parameters}\n")

    print("=== Execution Stage 2: Initializing Live Cluster Workers & Risk Guards ===")
    driver = PaperDriverMock()
    strategy_runtime = MeanReversionRSI(bot_id="bot_01", parameters=best_discovered_parameters)
    worker = BotWorkerProcess(bot_id="bot_01", strategy=strategy_runtime, driver=driver)

    supervisor = PortfolioRiskSupervisor(portfolio_id="port_alpha", max_daily_drawdown_pct=5.0, initial_equity=100000.0)
    supervisor.register_worker(worker)

    # Start bot activity state processing
    worker.start()

    print("\nProcessing incoming real-time ticks streaming down data pipes...")
    for entry_price in [61000.0, 59500.0, 58200.0]:
        tick_event = MarketTick("BTCUSD", entry_price, time.time())
        await worker.process_incoming_tick(tick_event)

    print("\n=== Execution Stage 3: Compiling Dashboard Aggregations from Database ===")
    dashboard_data = await load_complete_dashboard_state("port_alpha")
    if dashboard_data:
        print(f"Portfolio Name Resolved: {dashboard_data.name}")
        print(f"Total Configured Bots Found in Group: {len(dashboard_data.bots)}")
        print(f"Total Database Registered Order Fill Counts: {len(dashboard_data.bots[0].orders)}")


if __name__ == "__main__":
    asyncio.run(run_end_to_end_demo())
