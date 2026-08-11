from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import require_roles
from app.models.auth import User, UserRole
from app.models.book import Coupon
from app.schemas.book import (
    CouponCreate,
    CouponOut,
    CouponUpdate,
    CouponValidateRequest,
    CouponValidateResponse,
)
from app.services.coupon import CouponService

router = APIRouter(prefix="/coupons", tags=["Coupons"])


@router.post("", response_model=CouponOut, status_code=201)
def create(
    data: CouponCreate,
    user: User = Depends(require_roles(UserRole.admin)),
    db: Session = Depends(get_db),
):
    if db.scalar(
        select(Coupon).where(
            Coupon.code == data.code.upper(), Coupon.is_deleted.is_(False)
        )
    ):
        raise HTTPException(409, "Coupon already exists")
    obj = Coupon(
        **data.model_dump(exclude={"code"}), code=data.code.upper(), created_by=user.id
    )
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.get("", response_model=list[CouponOut])
def list_coupons(
    _: User = Depends(require_roles(UserRole.admin)), db: Session = Depends(get_db)
):
    return list(
        db.scalars(
            select(Coupon)
            .where(Coupon.is_deleted.is_(False))
            .order_by(Coupon.created_at.desc())
        )
    )


@router.post("/validate", response_model=CouponValidateResponse)
def validate(data: CouponValidateRequest, db: Session = Depends(get_db)):
    service = CouponService(db)
    coupon = service.get_valid(data.code, data.amount)
    discount = service.calculate(coupon, data.amount)
    return CouponValidateResponse(
        code=coupon.code, discount_amount=discount, final_amount=data.amount - discount
    )


@router.put("/{coupon_id}", response_model=CouponOut)
def update(
    coupon_id: int,
    data: CouponUpdate,
    _: User = Depends(require_roles(UserRole.admin)),
    db: Session = Depends(get_db),
):
    obj = db.get(Coupon, coupon_id)
    if not obj or obj.is_deleted:
        raise HTTPException(404, "Coupon not found")
    for k, v in data.model_dump(exclude_none=True).items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    return obj


@router.delete("/{coupon_id}", status_code=204)
def delete(
    coupon_id: int,
    _: User = Depends(require_roles(UserRole.admin)),
    db: Session = Depends(get_db),
):
    obj = db.get(Coupon, coupon_id)
    if not obj or obj.is_deleted:
        raise HTTPException(404, "Coupon not found")
    obj.is_deleted = True
    db.commit()
