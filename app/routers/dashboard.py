from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import require_roles
from app.models.auth import User, UserRole
from app.models.book import Booking, BookingStatus, Payment, PaymentStatus, Review
from app.models.service import Service

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/admin")
def admin(
    _: User = Depends(require_roles(UserRole.admin)), db: Session = Depends(get_db)
):
    count = (
        lambda model, *where: db.scalar(select(func.count(model.id)).where(*where)) or 0
    )
    return {
        "total_customers": count(User, User.role == UserRole.customer),
        "total_providers": count(User, User.role == UserRole.provider),
        "total_services": count(Service),
        "total_bookings": count(Booking),
        "completed_bookings": count(Booking, Booking.status == BookingStatus.completed),
        "cancelled_bookings": count(Booking, Booking.status == BookingStatus.cancelled),
        "total_revenue": db.scalar(
            select(func.coalesce(func.sum(Payment.amount), 0)).where(
                Payment.status == PaymentStatus.paid
            )
        ),
    }


@router.get("/provider")
def provider(
    user: User = Depends(require_roles(UserRole.provider)),
    db: Session = Depends(get_db),
):
    base = [Booking.provider_id == user.id]
    return {
        "todays_appointments": db.scalar(
            select(func.count(Booking.id)).where(
                *base, Booking.appointment_date == date.today()
            )
        ),
        "upcoming_appointments": db.scalar(
            select(func.count(Booking.id)).where(
                *base,
                Booking.appointment_date >= date.today(),
                Booking.status == BookingStatus.confirmed
            )
        ),
        "completed_appointments": db.scalar(
            select(func.count(Booking.id)).where(
                *base, Booking.status == BookingStatus.completed
            )
        ),
        "total_earnings": db.scalar(
            select(func.coalesce(func.sum(Booking.total_amount), 0)).where(
                *base, Booking.status == BookingStatus.completed
            )
        ),
        "average_rating": db.scalar(
            select(func.coalesce(func.avg(Review.rating), 0)).where(
                Review.provider_id == user.id
            )
        ),
    }
