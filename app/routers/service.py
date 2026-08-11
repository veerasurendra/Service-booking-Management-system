from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.encoders import jsonable_encoder
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.cache import cache
from app.core.database import get_db
from app.dependencies.auth import get_current_user, require_roles
from app.models.auth import User, UserRole
from app.models.service import Service
from app.schemas.service import ServiceCreate, ServiceOut, ServiceUpdate

router = APIRouter(prefix="/services", tags=["Services"])


@router.post("", response_model=ServiceOut, status_code=201)
def create(
    data: ServiceCreate,
    user: User = Depends(require_roles(UserRole.provider)),
    db: Session = Depends(get_db),
):
    obj = Service(provider_id=user.id, **data.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    cache.delete_prefix("services:")
    return obj


@router.get("", response_model=list[ServiceOut])
def list_services(
    search: str | None = None,
    category: str | None = None,
    min_price: float | None = None,
    max_price: float | None = None,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    key = f"services:list:{search}:{category}:{min_price}:{max_price}:{page}:{size}"
    cached = cache.get(key)
    if cached is not None:
        return cached
    q = select(Service).where(Service.is_deleted.is_(False))
    if search:
        q = q.where(Service.name.ilike(f"%{search}%"))
    if category:
        q = q.where(Service.category == category)
    if min_price is not None:
        q = q.where(Service.price >= min_price)
    if max_price is not None:
        q = q.where(Service.price <= max_price)
    items = list(db.scalars(q.offset((page - 1) * size).limit(size)))
    cache.set(key, jsonable_encoder(items))
    return items


@router.get("/{service_id}", response_model=ServiceOut)
def get_one(service_id: int, db: Session = Depends(get_db)):
    key = f"services:one:{service_id}"
    cached = cache.get(key)
    if cached is not None:
        return cached
    obj = db.get(Service, service_id)
    if not obj or obj.is_deleted:
        raise HTTPException(404, "Service not found")
    cache.set(key, jsonable_encoder(obj))
    return obj


@router.put("/{service_id}", response_model=ServiceOut)
def update(
    service_id: int,
    data: ServiceUpdate,
    user: User = Depends(require_roles(UserRole.provider, UserRole.admin)),
    db: Session = Depends(get_db),
):
    obj = db.get(Service, service_id)
    if not obj or (user.role != UserRole.admin and obj.provider_id != user.id):
        raise HTTPException(404, "Service not found")
    for k, v in data.model_dump(exclude_none=True).items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    cache.delete_prefix("services:")
    return obj


@router.delete("/{service_id}", status_code=204)
def delete(
    service_id: int,
    user: User = Depends(require_roles(UserRole.provider, UserRole.admin)),
    db: Session = Depends(get_db),
):
    obj = db.get(Service, service_id)
    if not obj or (user.role != UserRole.admin and obj.provider_id != user.id):
        raise HTTPException(404, "Service not found")
    obj.is_deleted = True
    db.commit()
    cache.delete_prefix("services:")
