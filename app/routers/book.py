import csv
from datetime import date, datetime
from io import StringIO

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.dependencies.auth import get_current_user, require_roles
from app.models.auth import User, UserRole
from app.models.book import Booking, BookingStatus, Notification, ProviderAvailability
from app.schemas.book import (
    AvailabilityCreate,
    AvailabilityOut,
    AvailabilityUpdate,
    BookingCreate,
    BookingOut,
    RescheduleRequest,
)
from app.services.booking import BookingService
from app.services.notifications import create_notification

router = APIRouter(tags=["Availability & Bookings"])


@router.post("/availability", response_model=AvailabilityOut, status_code=201)
def availability(
    data: AvailabilityCreate,
    user: User = Depends(require_roles(UserRole.provider)),
    db: Session = Depends(get_db),
):
    overlap = db.scalar(
        select(ProviderAvailability).where(
            ProviderAvailability.provider_id == user.id,
            ProviderAvailability.available_date == data.available_date,
            ProviderAvailability.start_time < data.end_time,
            ProviderAvailability.end_time > data.start_time,
        )
    )
    if overlap:
        raise HTTPException(409, "Availability overlaps an existing time range")
    obj = ProviderAvailability(provider_id=user.id, **data.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.get("/availability", response_model=list[AvailabilityOut])
def my_availability(
    user: User = Depends(require_roles(UserRole.provider)),
    db: Session = Depends(get_db),
):
    return list(
        db.scalars(
            select(ProviderAvailability).where(
                ProviderAvailability.provider_id == user.id
            )
        )
    )


@router.put("/availability/{availability_id}", response_model=AvailabilityOut)
def update_availability(
    availability_id: int,
    data: AvailabilityUpdate,
    user: User = Depends(require_roles(UserRole.provider)),
    db: Session = Depends(get_db),
):
    obj = db.get(ProviderAvailability, availability_id)
    if not obj or obj.provider_id != user.id:
        raise HTTPException(404, "Availability not found")
    values = data.model_dump(exclude_none=True)
    next_date = values.get("available_date", obj.available_date)
    next_start = values.get("start_time", obj.start_time)
    next_end = values.get("end_time", obj.end_time)
    if next_end <= next_start:
        raise HTTPException(422, "End time must be after start time")
    overlap = db.scalar(
        select(ProviderAvailability).where(
            ProviderAvailability.id != availability_id,
            ProviderAvailability.provider_id == user.id,
            ProviderAvailability.available_date == next_date,
            ProviderAvailability.start_time < next_end,
            ProviderAvailability.end_time > next_start,
        )
    )
    if overlap:
        raise HTTPException(409, "Availability overlaps an existing time range")
    for k, v in values.items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    return obj


@router.delete("/availability/{availability_id}", status_code=204)
def delete_availability(
    availability_id: int,
    user: User = Depends(require_roles(UserRole.provider)),
    db: Session = Depends(get_db),
):
    obj = db.get(ProviderAvailability, availability_id)
    if not obj or obj.provider_id != user.id:
        raise HTTPException(404, "Availability not found")
    db.delete(obj)
    db.commit()


@router.get("/providers/{provider_id}/slots")
def slots(provider_id: int, day: date, db: Session = Depends(get_db)):
    return list(
        db.scalars(
            select(ProviderAvailability).where(
                ProviderAvailability.provider_id == provider_id,
                ProviderAvailability.available_date == day,
                ProviderAvailability.is_available.is_(True),
            )
        )
    )


@router.post("/bookings", response_model=BookingOut, status_code=201)
def book(
    data: BookingCreate,
    user: User = Depends(require_roles(UserRole.customer)),
    db: Session = Depends(get_db),
):
    return BookingService(db).create(
        user.id,
        data.service_id,
        data.appointment_date,
        data.start_time,
        data.coupon_code,
    )


@router.get("/bookings", response_model=list[BookingOut])
def bookings(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    field = (
        Booking.customer_id if user.role == UserRole.customer else Booking.provider_id
    )
    q = select(Booking).where(Booking.is_deleted.is_(False))
    if user.role != UserRole.admin:
        q = q.where(field == user.id)
    return list(db.scalars(q.order_by(Booking.appointment_date.desc())))


@router.get("/bookings/export/csv")
def export_bookings_csv(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    field = (
        Booking.customer_id if user.role == UserRole.customer else Booking.provider_id
    )
    q = select(Booking).where(Booking.is_deleted.is_(False))
    if user.role != UserRole.admin:
        q = q.where(field == user.id)
    rows = list(db.scalars(q.order_by(Booking.appointment_date.desc())))
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "id",
            "booking_code",
            "customer_id",
            "provider_id",
            "service_id",
            "appointment_date",
            "start_time",
            "end_time",
            "total_amount",
            "discount_amount",
            "final_amount",
            "status",
        ]
    )
    for row in rows:
        writer.writerow(
            [
                row.id,
                row.booking_code,
                row.customer_id,
                row.provider_id,
                row.service_id,
                row.appointment_date,
                row.start_time,
                row.end_time,
                row.total_amount,
                row.discount_amount,
                row.final_amount,
                row.status.value,
            ]
        )
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=bookings.csv"},
    )


def _booking(booking_id: int, user: User, db: Session) -> Booking:
    obj = db.get(Booking, booking_id)
    if (
        not obj
        or obj.is_deleted
        or (
            user.role != UserRole.admin
            and user.id not in [obj.customer_id, obj.provider_id]
        )
    ):
        raise HTTPException(404, "Booking not found")
    return obj


@router.get("/bookings/{booking_id}", response_model=BookingOut)
def get_booking(
    booking_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _booking(booking_id, user, db)


def _change_status(booking_id: int, action: str, user: User, db: Session) -> Booking:
    obj = _booking(booking_id, user, db)
    mapping = {
        "confirm": BookingStatus.confirmed,
        "reject": BookingStatus.rejected,
        "cancel": BookingStatus.cancelled,
        "complete": BookingStatus.completed,
    }
    if (
        action in ["confirm", "reject", "complete"]
        and user.id != obj.provider_id
        and user.role != UserRole.admin
    ):
        raise HTTPException(403, "Provider access required")
    if (
        action == "cancel"
        and user.id != obj.customer_id
        and user.role != UserRole.admin
    ):
        raise HTTPException(403, "Customer access required")
    if action == "cancel" and user.role == UserRole.customer:
        appointment = datetime.combine(obj.appointment_date, obj.start_time)
        hours_until = (appointment - datetime.now()).total_seconds() / 3600
        if hours_until < settings.CANCELLATION_MIN_HOURS:
            raise HTTPException(
                400,
                f"Bookings can only be cancelled at least {settings.CANCELLATION_MIN_HOURS} hours before appointment time",
            )
    obj.status = mapping[action]
    create_notification(
        db,
        obj.customer_id,
        f"Booking {action}ed",
        f"Booking {obj.booking_code} was {action}ed",
        f"booking_{action}",
    )
    db.commit()
    db.refresh(obj)
    return obj


@router.put("/bookings/{booking_id}/confirm", response_model=BookingOut)
def confirm_booking(
    booking_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _change_status(booking_id, "confirm", user, db)


@router.put("/bookings/{booking_id}/reject", response_model=BookingOut)
def reject_booking(
    booking_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _change_status(booking_id, "reject", user, db)


@router.put("/bookings/{booking_id}/cancel", response_model=BookingOut)
def cancel_booking(
    booking_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _change_status(booking_id, "cancel", user, db)


@router.put("/bookings/{booking_id}/complete", response_model=BookingOut)
def complete_booking(
    booking_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _change_status(booking_id, "complete", user, db)


@router.put("/bookings/{booking_id}/reschedule", response_model=BookingOut)
def reschedule(
    booking_id: int,
    data: RescheduleRequest,
    user: User = Depends(require_roles(UserRole.customer)),
    db: Session = Depends(get_db),
):
    old = _booking(booking_id, user, db)
    if old.status not in [BookingStatus.pending, BookingStatus.confirmed]:
        raise HTTPException(400, "Booking cannot be rescheduled")
    old.status = BookingStatus.cancelled
    db.flush()
    new = BookingService(db).create(
        user.id, old.service_id, data.appointment_date, data.start_time
    )
    return new
