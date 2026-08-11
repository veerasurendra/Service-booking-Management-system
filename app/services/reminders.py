import asyncio
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.core.config import settings
from app.core.database import SessionLocal
from app.models.auth import User
from app.models.book import Booking, BookingStatus
from app.services.email import send_email
from app.services.notifications import create_notification


def send_due_reminders():
    now = datetime.now(timezone.utc)
    latest = now + timedelta(hours=settings.REMINDER_LOOKAHEAD_HOURS)
    with SessionLocal() as db:
        bookings = list(
            db.scalars(
                select(Booking).where(
                    Booking.status == BookingStatus.confirmed,
                    Booking.reminder_sent.is_(False),
                    Booking.appointment_date >= now.date(),
                    Booking.appointment_date <= latest.date(),
                    Booking.is_deleted.is_(False),
                )
            )
        )
        for booking in bookings:
            appointment = datetime.combine(
                booking.appointment_date, booking.start_time, tzinfo=timezone.utc
            )
            if not now <= appointment <= latest:
                continue
            customer = db.get(User, booking.customer_id)
            if customer:
                subject = f"Appointment reminder {booking.booking_code}"
                body = f"Your appointment {booking.booking_code} is scheduled for {booking.appointment_date} at {booking.start_time}."
                send_email(customer.email, subject, body)
                create_notification(
                    db,
                    customer.id,
                    "Appointment reminder",
                    body,
                    "appointment_reminder",
                )
            booking.reminder_sent = True
        db.commit()


async def reminder_loop():
    while True:
        try:
            send_due_reminders()
        except Exception:
            pass
        await asyncio.sleep(settings.REMINDER_POLL_SECONDS)
