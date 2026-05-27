from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from apps.api.app.db.session import get_db
from apps.api.app.deps import get_current_user
from apps.api.app.models import User
from apps.api.app.schemas import ExperimentResponse, ExperimentVariantResponse
from apps.api.app.services.experiment_service import get_active_experiment, get_assignment

router = APIRouter()


@router.get("/current", response_model=ExperimentResponse)
def current_experiment(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> ExperimentResponse:
    experiment = get_active_experiment(db)
    assignment = get_assignment(db, user, experiment)
    return ExperimentResponse(
        key=experiment.key,
        name=experiment.name,
        description=experiment.description,
        status=experiment.status,
        variants=[
            ExperimentVariantResponse(
                key=variant.key,
                name=variant.name,
                config=variant.config,
                is_control=variant.is_control,
            )
            for variant in experiment.variants
        ],
        assignment_variant=assignment.variant_key,
    )

