from fastapi import APIRouter
from . import bots, scripts, ws, dashboard, paper_portfolio

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(dashboard.router, prefix="/dashboard", tags=["Dashboard"])
api_router.include_router(bots.router, prefix="/bots", tags=["Bots"])
api_router.include_router(scripts.router, prefix="/scripts", tags=["Scripts"])
api_router.include_router(ws.router, prefix="/ws", tags=["WebSocket"])
api_router.include_router(paper_portfolio.router, prefix="/paper", tags=["Paper Portfolio"])
