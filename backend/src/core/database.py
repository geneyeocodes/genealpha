import logging
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from config import settings
from src.core.models import Base

logger = logging.getLogger("Database")

# Create Async Driver Engine connection pools
async_engine = create_async_engine(settings.DATABASE_URL, echo=False, pool_size=20, max_overflow=10)

# Async Context Factory Engine Generator
AsyncSessionFactory = async_sessionmaker(bind=async_engine, class_=AsyncSession, expire_on_commit=False)


async def init_db():
    """Builds relational structural blueprints cleanly into Postgres targets."""
    async with async_engine.begin() as conn:
        logger.info("Initializing system-wide tables...")
        await conn.run_sync(Base.metadata.create_all)
