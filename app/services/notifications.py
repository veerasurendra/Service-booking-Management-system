import asyncio

from anyio import from_thread
from fastapi import WebSocket
from sqlalchemy.orm import Session

from app.models.book import Notification


class NotificationManager:
    def __init__(self):
        self.active: dict[int, set[WebSocket]] = {}

    async def connect(self, user_id: int, websocket: WebSocket):
        await websocket.accept()
        self.active.setdefault(user_id, set()).add(websocket)

    def disconnect(self, user_id: int, websocket: WebSocket):
        self.active.get(user_id, set()).discard(websocket)

    async def send_user_json(self, user_id: int, payload: dict):
        for websocket in list(self.active.get(user_id, set())):
            try:
                await websocket.send_json(payload)
            except Exception:
                self.disconnect(user_id, websocket)


manager = NotificationManager()


def create_notification(
    db: Session, user_id: int, title: str, message: str, notification_type: str
) -> Notification:
    obj = Notification(
        user_id=user_id,
        title=title,
        message=message,
        notification_type=notification_type,
    )
    db.add(obj)
    try:
        from_thread.run(
            manager.send_user_json,
            user_id,
            {
                "title": title,
                "message": message,
                "notification_type": notification_type,
            },
        )
    except RuntimeError:
        try:
            asyncio.get_running_loop().create_task(
                manager.send_user_json(
                    user_id,
                    {
                        "title": title,
                        "message": message,
                        "notification_type": notification_type,
                    },
                )
            )
        except RuntimeError:
            pass
    return obj
