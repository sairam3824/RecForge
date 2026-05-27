from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from apps.api.app.db.session import get_db
from apps.api.app.deps import get_current_user
from apps.api.app.models import User
from apps.api.app.schemas import HomeRecommendationsResponse, JobResponse, RecommendationItem
from apps.api.app.services.recommendation_service import RecommendationService

router = APIRouter()


@router.get("/home", response_model=HomeRecommendationsResponse)
def home_recommendations(
    debug: bool = Query(default=False),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> HomeRecommendationsResponse:
    payload = RecommendationService(db).home(user, debug=debug)
    return HomeRecommendationsResponse.model_validate(payload)


@router.get("/similar/{item_id}", response_model=list[RecommendationItem])
def similar_items(
    item_id: int,
    debug: bool = Query(default=False),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[RecommendationItem]:
    payload = RecommendationService(db).similar(user, item_id, debug=debug)
    return [RecommendationItem.model_validate(row) for row in payload]


@router.get("/explanations/{item_id}", response_model=JobResponse)
def explanation_for_item(
    item_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> JobResponse:
    payload = RecommendationService(db).explain_item(user, item_id)
    if payload.get("title") is None and payload.get("item_id") == item_id:
        raise HTTPException(status_code=404, detail="Item not found")
    return JobResponse(status="ok", detail="Explanation generated", payload=payload)

