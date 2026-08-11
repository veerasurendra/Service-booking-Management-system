from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.database import SessionLocal
from app.core.security import decode_token
from app.models.auth import User
from app.services.notifications import manager

router = APIRouter(tags=["WebSocket Notifications"])


@router.websocket("/ws/notifications")
async def notifications(websocket: WebSocket, token: str):
    payload = decode_token(token)
    with SessionLocal() as db:
        user = (
            db.get(User, int(payload["sub"]))
            if payload and payload.get("sub")
            else None
        )
        if not user or not user.is_active or user.is_deleted:
            await websocket.close(code=1008)
            return
        user_id = user.id
    await manager.connect(user_id, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(user_id, websocket)
