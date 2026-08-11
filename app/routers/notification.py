from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import get_current_user
from app.models.auth import User
from app.models.book import Notification

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("")
def list_notifications(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    return list(
        db.scalars(
            select(Notification)
            .where(Notification.user_id == user.id, Notification.is_deleted.is_(False))
            .order_by(Notification.created_at.desc())
        )
    )


@router.put("/{notification_id}/read")
def mark_read(
    notification_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    obj = db.get(Notification, notification_id)
    if not obj or obj.user_id != user.id:
        raise HTTPException(404, "Notification not found")
    obj.is_read = True
    db.commit()
    return {"message": "Notification marked as read"}
