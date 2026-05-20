import asyncio
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from itsdangerous import BadSignature

from ..auth import _serializer
from ..config import get_settings
from .services import build_status_payload

logger = logging.getLogger(__name__)

router = APIRouter()


def _authorized(websocket: WebSocket) -> bool:
    token = websocket.cookies.get("orch_session")
    if not token:
        return False
    try:
        _serializer().loads(token)
        return True
    except BadSignature:
        return False


@router.websocket("/ws/status")
async def ws_status(websocket: WebSocket):
    if not _authorized(websocket):
        await websocket.close(code=1008)
        return

    await websocket.accept()
    interval = get_settings().poll_interval
    try:
        while True:
            payload = await build_status_payload()
            await websocket.send_json({"type": "status", "services": payload})
            await asyncio.sleep(interval)
    except WebSocketDisconnect:
        return
    except Exception:
        logger.exception("Unexpected error in WebSocket handler; closing connection")
        try:
            await websocket.close()
        except Exception:
            pass
