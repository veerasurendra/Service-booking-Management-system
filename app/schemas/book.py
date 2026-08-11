from datetime import date, datetime, time
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.book import BookingStatus, DiscountType, PaymentStatus


class AvailabilityCreate(BaseModel):
    available_date: date
    start_time: time
    end_time: time
    slot_duration: int = Field(ge=15, le=240)
    is_available: bool = True

    @model_validator(mode="after")
    def valid_time(self):
        if self.end_time <= self.start_time:
            raise ValueError("End time must be after start time")
        return self


class AvailabilityUpdate(BaseModel):
    available_date: date | None = None
    start_time: time | None = None
    end_time: time | None = None
    slot_duration: int | None = Field(None, ge=15, le=240)
    is_available: bool | None = None

    @model_validator(mode="after")
    def valid_time(self):
        if (
            self.start_time is not None
            and self.end_time is not None
            and self.end_time <= self.start_time
        ):
            raise ValueError("End time must be after start time")
        return self


class AvailabilityOut(AvailabilityCreate):
    id: int
    provider_id: int
    model_config = ConfigDict(from_attributes=True)


class BookingCreate(BaseModel):
    service_id: int
    appointment_date: date
    start_time: time
    coupon_code: str | None = None


class RescheduleRequest(BaseModel):
    appointment_date: date
    start_time: time


class BookingOut(BaseModel):
    id: int
    booking_code: str
    customer_id: int
    service_id: int
    provider_id: int
    coupon_id: int | None
    appointment_date: date
    start_time: time
    end_time: time
    total_amount: Decimal
    discount_amount: Decimal
    final_amount: Decimal
    status: BookingStatus
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class PaymentCreate(BaseModel):
    booking_id: int
    method: str = Field(pattern="^(cash|card|upi)$")


class PaymentOut(BaseModel):
    id: int
    booking_id: int
    amount: Decimal
    method: str
    status: PaymentStatus
    paid_at: datetime | None
    model_config = ConfigDict(from_attributes=True)


class ReviewCreate(BaseModel):
    booking_id: int
    rating: int = Field(ge=1, le=5)
    review: str | None = Field(None, max_length=2000)


class ReviewUpdate(BaseModel):
    rating: int | None = Field(None, ge=1, le=5)
    review: str | None = Field(None, max_length=2000)


class ReviewOut(ReviewCreate):
    id: int
    customer_id: int
    provider_id: int
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class CouponCreate(BaseModel):
    code: str = Field(min_length=2, max_length=50)
    description: str | None = None
    discount_type: DiscountType
    discount_value: Decimal = Field(gt=0)
    min_booking_amount: Decimal = Field(default=0, ge=0)
    max_redemptions: int | None = Field(None, ge=1)
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    is_active: bool = True


class CouponUpdate(BaseModel):
    description: str | None = None
    discount_type: DiscountType | None = None
    discount_value: Decimal | None = Field(None, gt=0)
    min_booking_amount: Decimal | None = Field(None, ge=0)
    max_redemptions: int | None = Field(None, ge=1)
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    is_active: bool | None = None


class CouponOut(CouponCreate):
    id: int
    redeemed_count: int
    created_by: int | None
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class CouponValidateRequest(BaseModel):
    code: str
    amount: Decimal = Field(gt=0)


class CouponValidateResponse(BaseModel):
    code: str
    discount_amount: Decimal
    final_amount: Decimal
