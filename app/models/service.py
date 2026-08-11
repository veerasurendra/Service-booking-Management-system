import enum
from decimal import Decimal

from sqlalchemy import Enum, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.common import SoftDeleteMixin, TimestampMixin


class ServiceStatus(str, enum.Enum):
    active = "active"
    inactive = "inactive"


class Service(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "services"
    id: Mapped[int] = mapped_column(primary_key=True)
    provider_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    name: Mapped[str] = mapped_column(String(180), index=True)
    description: Mapped[str] = mapped_column(Text)
    category: Mapped[str] = mapped_column(String(100), index=True)
    duration_minutes: Mapped[int] = mapped_column(Integer)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), index=True)
    status: Mapped[ServiceStatus] = mapped_column(
        Enum(ServiceStatus), default=ServiceStatus.active, index=True
    )
    provider = relationship("User", back_populates="services")
    images = relationship(
        "ServiceImage", back_populates="service", cascade="all, delete-orphan"
    )
    bookings = relationship("Booking", back_populates="service")


class ServiceImage(Base, TimestampMixin):
    __tablename__ = "service_images"
    id: Mapped[int] = mapped_column(primary_key=True)
    service_id: Mapped[int] = mapped_column(
        ForeignKey("services.id", ondelete="CASCADE"), index=True
    )
    file_name: Mapped[str] = mapped_column(String(255))
    file_path: Mapped[str] = mapped_column(String(500))
    content_type: Mapped[str] = mapped_column(String(100))
    file_size: Mapped[int] = mapped_column(Integer)
    service = relationship("Service", back_populates="images")
