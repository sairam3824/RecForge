from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from apps.api.app.db.session import get_db
from apps.api.app.deps import get_current_user
from apps.api.app.models import Interaction, Rating, User
from apps.api.app.schemas import JobResponse, RatingRequest
from apps.api.app.services.recommendation_service import RecommendationService

router = APIRouter()


@router.post("", response_model=JobResponse)
def upsert_rating(
    payload: RatingRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> JobResponse:
    rating = db.scalar(select(Rating).where(Rating.user_id == user.id, Rating.item_id == payload.item_id))
    if rating:
        rating.rating = payload.rating
    else:
        rating = Rating(user_id=user.id, item_id=payload.item_id, rating=payload.rating)
        db.add(rating)
        try:
            db.flush()
        except IntegrityError:
            db.rollback()
            rating = db.scalar(select(Rating).where(Rating.user_id == user.id, Rating.item_id == payload.item_id))
            if rating:
                rating.rating = payload.rating
    db.add(
        Interaction(
            user_id=user.id,
            item_id=payload.item_id,
            interaction_type="rate",
            variant_key=payload.variant_key,
            payload={"rating": payload.rating},
        )
    )
    db.commit()
    RecommendationService(db).invalidate_user_cache(user.id)
    return JobResponse(status="ok", detail="Rating recorded", payload={"item_id": payload.item_id, "rating": payload.rating})
