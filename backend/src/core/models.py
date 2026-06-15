import datetime
from typing import Dict, Any, List
from enum import Enum
from dataclasses import dataclass
from sqlalchemy import ForeignKey, String, Float, DateTime, Enum as SQLEnum, JSON
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


# ==========================================
# 1. Pure Domain Types (Memory Spaces)
# ==========================================b
class ExecutionMode(Enum):
    PAPER = "PAPER"
    LIVE = "LIVE"


class BotStatus(Enum):
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"
    ERROR = "ERROR"


@dataclass(frozen=True)
class MarketTick:
    symbol: str
    price: float
    timestamp: float


@dataclass(frozen=True)
class Order:
    order_id: str
    bot_id: str
    symbol: str
    side: str  # "BUY" or "SELL"
    qty: float
    price: float
    timestamp: float


# ==========================================
# 2. Relational SQLAlchemy Schemas (Postgres)
# ==========================================
class Base(DeclarativeBase):
    pass


class UserModel(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.utcnow)

    portfolios: Mapped[List["PortfolioModel"]] = relationship(back_populates="user", cascade="all, delete-orphan")


class PortfolioModel(Base):
    __tablename__ = "portfolios"

    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    mode: Mapped[ExecutionMode] = mapped_column(SQLEnum(ExecutionMode), default=ExecutionMode.PAPER)
    max_daily_drawdown_pct: Mapped[float] = mapped_column(Float, default=5.0)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.utcnow)

    user: Mapped["UserModel"] = relationship(back_populates="portfolios")
    bots: Mapped[List["BotModel"]] = relationship(back_populates="portfolio", cascade="all, delete-orphan")


class BotModel(Base):
    __tablename__ = "bots"

    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    portfolio_id: Mapped[str] = mapped_column(ForeignKey("portfolios.id", ondelete="CASCADE"))
    strategy_name: Mapped[str] = mapped_column(String(100), nullable=False)
    parameters: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    status: Mapped[BotStatus] = mapped_column(SQLEnum(BotStatus), default=BotStatus.PAUSED)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.utcnow)

    portfolio: Mapped["PortfolioModel"] = relationship(back_populates="bots")
    orders: Mapped[List["OrderModel"]] = relationship(back_populates="bot", cascade="all, delete-orphan")


class OrderModel(Base):
    __tablename__ = "orders"

    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    bot_id: Mapped[str] = mapped_column(ForeignKey("bots.id", ondelete="CASCADE"))
    symbol: Mapped[str] = mapped_column(String(20), nullable=False)
    side: Mapped[str] = mapped_column(String(10), nullable=False)
    qty: Mapped[float] = mapped_column(Float, nullable=False)
    price: Mapped[float] = mapped_column(Float, nullable=False)
    timestamp: Mapped[datetime.datetime] = mapped_column(DateTime, nullable=False)

    bot: Mapped["BotModel"] = relationship(back_populates="orders")
