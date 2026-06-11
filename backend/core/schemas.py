from pydantic import BaseModel, Field
from typing import Optional, Any
from datetime import datetime


class BotCreate(BaseModel):
    name: str
    symbol: str
    account_mode: str = "paper"
    order_type: str = "market"
    max_position_size: float = 5000.0
    max_daily_loss: float = 200.0
    script_name: str = "sma_crossover"
    script_params: dict = {}
    schedule_cron: str = "0 9 * * 1-5"


class BotUpdate(BaseModel):
    name: Optional[str] = None
    status: Optional[str] = None
    account_mode: Optional[str] = None
    order_type: Optional[str] = None
    max_position_size: Optional[float] = None
    max_daily_loss: Optional[float] = None
    script_name: Optional[str] = None
    script_params: Optional[dict] = None
    schedule_cron: Optional[str] = None


class BotResponse(BaseModel):
    id: str
    name: str
    symbol: str
    status: str
    account_mode: str
    order_type: str
    max_position_size: float
    max_daily_loss: float
    script_name: str
    script_params: dict
    schedule_cron: str
    created_at: datetime

    model_config = {"from_attributes": True}


class TradeResponse(BaseModel):
    id: str
    bot_id: str
    symbol: str
    side: str
    quantity: float
    price: float
    pnl: Optional[float]
    timestamp: datetime

    model_config = {"from_attributes": True}


class BacktestRequest(BaseModel):
    bot_id: str
    start_date: str
    end_date: str


class BacktestResponse(BaseModel):
    id: str
    bot_id: str
    total_pnl: Optional[float]
    max_drawdown: Optional[float]
    profitable_trades: Optional[int]
    total_trades: Optional[int]
    profit_factor: Optional[float]
    sharpe_ratio: Optional[float]
    equity_curve: Optional[Any]
    created_at: datetime

    model_config = {"from_attributes": True}


# ─── Script schemas (moved from api/scripts.py) ───


class ScriptInfoResponse(BaseModel):
    name: str
    description: str
    params: dict
    param_count: int


class ScriptRunRequest(BaseModel):
    script_name: str
    params: dict = {}
    symbol: str = "SPY"
    start_date: str = "2020-01-01"
    end_date: str = "2024-12-31"
    initial_capital: float = 10000.0


class ScriptRunResponse(BaseModel):
    total_pnl: float
    max_drawdown: float
    profitable_trades: int
    total_trades: int
    profit_factor: Optional[float] = None
    sharpe_ratio: float = 0
    final_capital: float = 0
    equity_curve: list = []
    trades: list = []


class ScriptOptimizeRequest(BaseModel):
    script_name: str
    symbol: str = "SPY"
    total_trials: int = 100
    initial_capital: float = 10000.0


class ScriptOptimizeResponse(BaseModel):
    best_params: dict
    best_total_pnl: float
    best_max_drawdown: float
    best_profitable_trades: int
    best_profit_factor: Optional[float] = None
    top_results: list
