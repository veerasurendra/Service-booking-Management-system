import enum

from sqlalchemy import Boolean, Enum, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.common import SoftDeleteMixin, TimestampMixin


class UserRole(str, enum.Enum):
    admin = "admin"
    provider = "provider"
    customer = "customer"


class User(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(150))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    phone: Mapped[str | None] = mapped_column(String(20))
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole), default=UserRole.customer, index=True
    )
    profile_image: Mapped[str | None] = mapped_column(String(500))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    services = relationship("Service", back_populates="provider")
    availabilities = relationship("ProviderAvailability", back_populates="provider")
    customer_bookings = relationship(
        "Booking", foreign_keys="Booking.customer_id", back_populates="customer"
    )
    provider_bookings = relationship(
        "Booking", foreign_keys="Booking.provider_id", back_populates="provider"
    )
