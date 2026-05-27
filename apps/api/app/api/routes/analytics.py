from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from apps.api.app.db.session import get_db
from apps.api.app.deps import get_current_admin
from apps.api.app.schemas import AnalyticsSummaryResponse
from apps.api.app.services.analytics_service import get_summary

router = APIRouter()


@router.get("/summary", response_model=AnalyticsSummaryResponse)
def analytics_summary(db: Session = Depends(get_db), _=Depends(get_current_admin)) -> AnalyticsSummaryResponse:
    return AnalyticsSummaryResponse.model_validate(get_summary(db))

