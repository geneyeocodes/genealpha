from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from ..core.ws_manager import manager

router = APIRouter()


@router.websocket("/live")
async def websocket_endpoint(ws: WebSocket):
    await manager.connect(ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        manager.disconnect(ws)
