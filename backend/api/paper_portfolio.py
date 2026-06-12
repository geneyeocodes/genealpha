"""REST endpoints for querying and managing paper portfolio state."""

from fastapi import APIRouter, HTTPException
from ..services.paper_portfolio import paper_portfolio

router = APIRouter()


@router.get("/portfolio/{bot_id}")
async def get_paper_portfolio(bot_id: str):
    """Get the current paper portfolio state for a bot."""
    state = await paper_portfolio.get_state(bot_id)
    if state is None:
        raise HTTPException(status_code=404, detail="Paper portfolio not found for this bot")
    return state


@router.post("/portfolio/{bot_id}/reset")
async def reset_paper_portfolio(bot_id: str):
    """Reset a bot's paper portfolio to initial state."""
    await paper_portfolio.reset(bot_id)
    state = await paper_portfolio.get_state(bot_id)
    return {"message": "Paper portfolio reset", "state": state}
