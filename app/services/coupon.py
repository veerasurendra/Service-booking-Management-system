from datetime import datetime, timezone
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.book import Coupon, DiscountType


class CouponService:
    def __init__(self, db: Session):
        self.db = db

    def get_valid(self, code: str, amount: Decimal) -> Coupon:
        now = datetime.now(timezone.utc)
        coupon = self.db.scalar(
            select(Coupon).where(
                Coupon.code == code.upper(), Coupon.is_deleted.is_(False)
            )
        )
        if not coupon or not coupon.is_active:
            raise HTTPException(404, "Coupon not found")
        starts_at = (
            coupon.starts_at.replace(tzinfo=timezone.utc)
            if coupon.starts_at and coupon.starts_at.tzinfo is None
            else coupon.starts_at
        )
        ends_at = (
            coupon.ends_at.replace(tzinfo=timezone.utc)
            if coupon.ends_at and coupon.ends_at.tzinfo is None
            else coupon.ends_at
        )
        if starts_at and starts_at > now:
            raise HTTPException(400, "Coupon is not active yet")
        if ends_at and ends_at < now:
            raise HTTPException(400, "Coupon has expired")
        if (
            coupon.max_redemptions is not None
            and coupon.redeemed_count >= coupon.max_redemptions
        ):
            raise HTTPException(400, "Coupon redemption limit reached")
        if amount < coupon.min_booking_amount:
            raise HTTPException(400, "Booking amount is below coupon minimum")
        return coupon

    def calculate(self, coupon: Coupon, amount: Decimal) -> Decimal:
        discount = (
            (amount * coupon.discount_value / Decimal("100"))
            if coupon.discount_type == DiscountType.percent
            else coupon.discount_value
        )
        return min(discount, amount).quantize(Decimal("0.01"))

    def apply(
        self, code: str | None, amount: Decimal
    ) -> tuple[Coupon | None, Decimal, Decimal]:
        if not code:
            return None, Decimal("0.00"), amount
        coupon = self.get_valid(code, amount)
        discount = self.calculate(coupon, amount)
        return coupon, discount, amount - discount
