import uuid
from typing import Any

from fastapi import APIRouter, HTTPException
from sqlmodel import col, func, select

from app.api.deps import CurrentUser, SessionDep
from app.models import Message, Review, ReviewCreate, ReviewPublic, ReviewsPublic, ReviewUpdate

router = APIRouter(prefix="/reviews", tags=["reviews"])


@router.get("/", response_model=ReviewsPublic)
def read_reviews(
    session: SessionDep, current_user: CurrentUser, skip: int = 0, limit: int = 100
) -> Any:
    """
    Retrieve reviews. Superusers see all reviews; regular users see only their own.
    """
    if current_user.is_superuser:
        count_statement = select(func.count()).select_from(Review)
        count = session.exec(count_statement).one()
        statement = (
            select(Review)
            .order_by(col(Review.created_at).desc())
            .offset(skip)
            .limit(limit)
        )
        reviews = session.exec(statement).all()
    else:
        count_statement = (
            select(func.count())
            .select_from(Review)
            .where(Review.owner_id == current_user.id)
        )
        count = session.exec(count_statement).one()
        statement = (
            select(Review)
            .where(Review.owner_id == current_user.id)
            .order_by(col(Review.created_at).desc())
            .offset(skip)
            .limit(limit)
        )
        reviews = session.exec(statement).all()

    return ReviewsPublic(data=reviews, count=count)


@router.get("/{id}", response_model=ReviewPublic)
def read_review(
    session: SessionDep, current_user: CurrentUser, id: uuid.UUID
) -> Any:
    """
    Get review by ID.
    """
    review = session.get(Review, id)
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")
    if not current_user.is_superuser and review.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    return review


@router.post("/", response_model=ReviewPublic)
def create_review(
    *, session: SessionDep, current_user: CurrentUser, review_in: ReviewCreate
) -> Any:
    """
    Create new review.
    """
    review = Review.model_validate(review_in, update={"owner_id": current_user.id})
    session.add(review)
    session.commit()
    session.refresh(review)
    return review


@router.put("/{id}", response_model=ReviewPublic)
def update_review(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID,
    review_in: ReviewUpdate,
) -> Any:
    """
    Update a review.
    """
    review = session.get(Review, id)
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")
    if not current_user.is_superuser and review.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    update_dict = review_in.model_dump(exclude_unset=True)
    review.sqlmodel_update(update_dict)
    session.add(review)
    session.commit()
    session.refresh(review)
    return review


@router.delete("/{id}")
def delete_review(
    session: SessionDep, current_user: CurrentUser, id: uuid.UUID
) -> Message:
    """
    Delete a review.
    """
    review = session.get(Review, id)
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")
    if not current_user.is_superuser and review.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    session.delete(review)
    session.commit()
    return Message(message="Review deleted successfully")
