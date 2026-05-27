from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from apps.api.app.db.session import get_db
from apps.api.app.deps import get_current_user
from apps.api.app.models import Interaction, Item, User
from apps.api.app.schemas import ItemListResponse, UserPreferencesUpdate, UserResponse
from apps.api.app.services.item_service import get_saved_items, serialize_item
from apps.api.app.services.recommendation_service import RecommendationService

router = APIRouter()


@router.get("/me", response_model=UserResponse)
def me(user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse.model_validate(user)


@router.put("/me/preferences", response_model=UserResponse)
def update_preferences(
    payload: UserPreferencesUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> UserResponse:
    user.preferred_genres = payload.preferred_genres
    if payload.liked_item_ids or payload.disliked_item_ids:
        items = {
            item.id: item
            for item in db.scalars(select(Item).where(Item.id.in_(payload.liked_item_ids + payload.disliked_item_ids))).all()
        }
        for item_id in payload.liked_item_ids:
            item = items.get(item_id)
            if item:
                db.add(
                    Interaction(
                        user_id=user.id,
                        item_id=item_id,
                        interaction_type="onboarding_like",
                        payload={"genres": item.genres, "title": item.title, "source": "onboarding"},
                    )
                )
        for item_id in payload.disliked_item_ids:
            item = items.get(item_id)
            if item:
                db.add(
                    Interaction(
                        user_id=user.id,
                        item_id=item_id,
                        interaction_type="onboarding_dislike",
                        payload={"genres": item.genres, "title": item.title, "source": "onboarding"},
                    )
                )
    db.add(user)
    db.commit()
    db.refresh(user)
    RecommendationService(db).invalidate_user_cache(user.id)
    return UserResponse.model_validate(user)


@router.get("/me/saved", response_model=ItemListResponse)
def saved_items(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> ItemListResponse:
    items = get_saved_items(db, user.id)
    return ItemListResponse(items=[serialize_item(item) for item in items], total=len(items))
