from datetime import datetime, timedelta
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app.models.book import Booking, BookingStatus, Notification, ProviderAvailability
from app.models.service import Service, ServiceStatus
from app.services.coupon import CouponService
from app.services.notifications import create_notification


class BookingService:
    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        customer_id: int,
        service_id: int,
        day,
        start,
        coupon_code: str | None = None,
    ):
        service = self.db.get(Service, service_id)
        if not service or service.is_deleted or service.status != ServiceStatus.active:
            raise HTTPException(400, "Service is not active")
        end = (
            datetime.combine(day, start) + timedelta(minutes=service.duration_minutes)
        ).time()
        available = self.db.scalar(
            select(ProviderAvailability).where(
                ProviderAvailability.provider_id == service.provider_id,
                ProviderAvailability.available_date == day,
                ProviderAvailability.start_time <= start,
                ProviderAvailability.end_time >= end,
                ProviderAvailability.is_available.is_(True),
            )
        )
        if not available:
            raise HTTPException(409, "Provider is not available for this slot")
        clash = self.db.scalar(
            select(Booking).where(
                Booking.appointment_date == day,
                Booking.status.in_([BookingStatus.pending, BookingStatus.confirmed]),
                or_(
                    and_(
                        Booking.provider_id == service.provider_id,
                        Booking.start_time < end,
                        Booking.end_time > start,
                    ),
                    and_(
                        Booking.customer_id == customer_id,
                        Booking.start_time < end,
                        Booking.end_time > start,
                    ),
                ),
            )
        )
        if clash:
            raise HTTPException(409, "This slot is already booked")
        coupon, discount, final_amount = CouponService(self.db).apply(
            coupon_code, service.price
        )
        booking = Booking(
            booking_code=f"BK-{uuid4().hex[:8].upper()}",
            customer_id=customer_id,
            service_id=service.id,
            provider_id=service.provider_id,
            coupon_id=coupon.id if coupon else None,
            appointment_date=day,
            start_time=start,
            end_time=end,
            total_amount=service.price,
            discount_amount=discount,
            final_amount=final_amount,
        )
        self.db.add(booking)
        if coupon:
            coupon.redeemed_count += 1
        create_notification(
            self.db,
            service.provider_id,
            "New appointment",
            "A customer requested an appointment",
            "booking_created",
        )
        self.db.commit()
        self.db.refresh(booking)
        return booking
