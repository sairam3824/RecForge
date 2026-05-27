from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from apps.api.app.db.session import get_db
from apps.api.app.deps import get_current_user
from apps.api.app.models import Interaction, User
from apps.api.app.schemas import InteractionRequest, JobResponse
from apps.api.app.services.recommendation_service import RecommendationService

router = APIRouter()


@router.post("", response_model=JobResponse)
def log_interaction(
    payload: InteractionRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> JobResponse:
    interaction = Interaction(
        user_id=user.id,
        item_id=payload.item_id,
        interaction_type=payload.interaction_type,
        variant_key=payload.variant_key,
        session_id=payload.session_id,
        dwell_ms=payload.dwell_ms,
        payload=payload.metadata,
    )
    db.add(interaction)
    db.commit()
    RecommendationService(db).invalidate_user_cache(user.id)
    return JobResponse(status="ok", detail="Interaction logged", payload={"interaction_id": interaction.id})

