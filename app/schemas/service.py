from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.models.service import ServiceStatus


class ServiceCreate(BaseModel):
    name: str = Field(min_length=2, max_length=180)
    description: str
    category: str = Field(min_length=2, max_length=100)
    duration_minutes: int = Field(ge=15, le=480)
    price: Decimal = Field(gt=0)
    status: ServiceStatus = ServiceStatus.active


class ServiceUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    category: str | None = None
    duration_minutes: int | None = Field(None, ge=15, le=480)
    price: Decimal | None = Field(None, gt=0)
    status: ServiceStatus | None = None


class ServiceOut(ServiceCreate):
    id: int
    provider_id: int
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)
