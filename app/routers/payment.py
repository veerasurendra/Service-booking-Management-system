from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import get_current_user
from app.models.auth import User, UserRole
from app.models.book import Booking, Payment, PaymentStatus
from app.schemas.book import PaymentCreate, PaymentOut

router = APIRouter(prefix="/payments", tags=["Payments"])


@router.post("", response_model=PaymentOut, status_code=201)
def pay(
    data: PaymentCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    booking = db.get(Booking, data.booking_id)
    if not booking or (user.role != UserRole.admin and booking.customer_id != user.id):
        raise HTTPException(404, "Booking not found")
    if booking.payment:
        raise HTTPException(409, "Payment already exists")
    obj = Payment(
        booking_id=booking.id,
        amount=booking.final_amount,
        method=data.method,
        status=PaymentStatus.paid,
        paid_at=datetime.now(timezone.utc),
    )
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.get("/{payment_id}", response_model=PaymentOut)
def get_payment(
    payment_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    obj = db.get(Payment, payment_id)
    if not obj:
        raise HTTPException(404, "Payment not found")
    booking = db.get(Booking, obj.booking_id)
    if not booking or (user.role != UserRole.admin and booking.customer_id != user.id):
        raise HTTPException(403, "Not permitted")
    return obj


@router.post("/{payment_id}/refund", response_model=PaymentOut)
def refund(
    payment_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    obj = db.get(Payment, payment_id)
    if not obj or obj.status != PaymentStatus.paid:
        raise HTTPException(400, "Paid payment not found")
    booking = db.get(Booking, obj.booking_id)
    if not booking:
        raise HTTPException(404, "Booking not found")
    if user.role != UserRole.admin and booking.customer_id != user.id:
        raise HTTPException(403, "Not permitted")
    obj.status = PaymentStatus.refunded
    db.commit()
    db.refresh(obj)
    return obj
