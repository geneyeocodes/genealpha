import datetime
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from src.core.database import AsyncSessionFactory
from src.core.models import PortfolioModel, BotModel, OrderModel, BotStatus


async def save_executed_order(order_id: str, bot_id: str, symbol: str, side: str, qty: float, price: float):
    """Pushes a filled order execution event cleanly into PostgreSQL storage mappings."""
    async with AsyncSessionFactory() as session:
        async with session.begin():
            order_record = OrderModel(
                id=order_id,
                bot_id=bot_id,
                symbol=symbol,
                side=side,
                qty=qty,
                price=price,
                timestamp=datetime.datetime.utcnow(),
            )
            session.add(order_record)


async def load_complete_dashboard_state(portfolio_id: str) -> PortfolioModel | None:
    """Queries an aggregated, combined portfolio matrix structure with low overhead."""
    async with AsyncSessionFactory() as session:
        statement = (
            select(PortfolioModel)
            .where(PortfolioModel.id == portfolio_id)
            .options(selectinload(PortfolioModel.bots).selectinload(BotModel.orders))
        )
        result = await session.execute(statement)
        return result.scalar_one_or_none()
