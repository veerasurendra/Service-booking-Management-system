from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import get_current_user, require_roles
from app.models.auth import User, UserRole
from app.models.book import Booking, BookingStatus, Review
from app.schemas.book import ReviewCreate, ReviewOut, ReviewUpdate

router = APIRouter(prefix="/reviews", tags=["Reviews"])


@router.post("", response_model=ReviewOut, status_code=201)
def create(
    data: ReviewCreate,
    user: User = Depends(require_roles(UserRole.customer)),
    db: Session = Depends(get_db),
):
    booking = db.get(Booking, data.booking_id)
    if (
        not booking
        or booking.customer_id != user.id
        or booking.status != BookingStatus.completed
    ):
        raise HTTPException(403, "A completed booking is required")
    if booking.review:
        raise HTTPException(409, "Booking already reviewed")
    obj = Review(
        booking_id=booking.id,
        customer_id=user.id,
        provider_id=booking.provider_id,
        rating=data.rating,
        review=data.review,
    )
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.get("/provider/{provider_id}")
def provider_reviews(provider_id: int, db: Session = Depends(get_db)):
    items = list(
        db.scalars(
            select(Review).where(
                Review.provider_id == provider_id, Review.is_deleted.is_(False)
            )
        )
    )
    average = (
        db.scalar(
            select(func.avg(Review.rating)).where(
                Review.provider_id == provider_id, Review.is_deleted.is_(False)
            )
        )
        or 0
    )
    return {
        "average_rating": round(float(average), 2),
        "total": len(items),
        "reviews": [ReviewOut.model_validate(x) for x in items],
    }


def _review(review_id: int, user: User, db: Session) -> Review:
    obj = db.get(Review, review_id)
    if not obj or obj.is_deleted:
        raise HTTPException(404, "Review not found")
    if user.role != UserRole.admin and obj.customer_id != user.id:
        raise HTTPException(403, "Not permitted")
    return obj


@router.put("/{review_id}", response_model=ReviewOut)
def update(
    review_id: int,
    data: ReviewUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    obj = _review(review_id, user, db)
    for k, v in data.model_dump(exclude_none=True).items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    return obj


@router.delete("/{review_id}", status_code=204)
def delete(
    review_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    obj = _review(review_id, user, db)
    obj.is_deleted = True
    db.commit()
