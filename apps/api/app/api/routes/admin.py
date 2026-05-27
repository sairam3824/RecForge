from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from apps.api.app.db.session import get_db
from apps.api.app.deps import get_current_admin
from apps.api.app.models import User
from apps.api.app.schemas import (
    ExperimentCreateRequest,
    ExperimentStatusUpdateRequest,
    ExplanationInspectionResponse,
    JobResponse,
    WeightUpdateRequest,
)
from apps.api.app.services.analytics_service import get_summary
from apps.api.app.services.experiment_service import (
    create_experiment,
    get_active_experiment,
    list_experiments,
    set_experiment_status,
    update_variant_weights,
)
from apps.api.app.services.recommendation_service import RecommendationService
from apps.api.app.services.seed_service import seed_demo_data
from apps.api.app.services.training_service import compare_variants_offline, list_model_registry, rebuild_faiss_index, train_all_models

router = APIRouter()


@router.post("/seed", response_model=JobResponse)
def seed(db: Session = Depends(get_db), _=Depends(get_current_admin)) -> JobResponse:
    payload = seed_demo_data(db)
    return JobResponse(status="ok", detail="Demo data seeded", payload=payload)


@router.post("/train/collaborative", response_model=JobResponse)
def train(db: Session = Depends(get_db), _=Depends(get_current_admin)) -> JobResponse:
    payload = train_all_models(db)
    return JobResponse(status=payload["status"], detail=payload["detail"], payload=payload)


@router.post("/rebuild/faiss", response_model=JobResponse)
def rebuild(db: Session = Depends(get_db), _=Depends(get_current_admin)) -> JobResponse:
    payload = rebuild_faiss_index(db)
    return JobResponse(status=payload["status"], detail=payload["detail"], payload=payload)


@router.post("/weights", response_model=JobResponse)
def update_weights(
    payload: WeightUpdateRequest,
    db: Session = Depends(get_db),
    _=Depends(get_current_admin),
) -> JobResponse:
    variant = update_variant_weights(
        db,
        variant_key=payload.variant_key,
        weights={
            "collaborative": payload.collaborative,
            "content": payload.content,
            "popularity": payload.popularity,
            "recency": payload.recency,
            "genre_overlap": payload.genre_overlap,
            "novelty": payload.novelty,
        },
    )
    return JobResponse(status="ok", detail="Variant weights updated", payload={"variant_key": variant.key, "config": variant.config})


@router.get("/experiments", response_model=JobResponse)
def active_experiments(db: Session = Depends(get_db), _=Depends(get_current_admin)) -> JobResponse:
    experiments = list_experiments(db)
    experiment = get_active_experiment(db)
    return JobResponse(
        status="ok",
        detail="Experiments",
        payload={
            "active_experiment_key": experiment.key,
            "experiments": [
                {
                    "key": row.key,
                    "name": row.name,
                    "description": row.description,
                    "status": row.status,
                    "variants": [
                        {"key": variant.key, "name": variant.name, "config": variant.config, "is_control": variant.is_control}
                        for variant in row.variants
                    ],
                }
                for row in experiments
            ],
        },
    )


@router.post("/experiments/create", response_model=JobResponse)
def create_experiment_route(
    payload: ExperimentCreateRequest,
    db: Session = Depends(get_db),
    _=Depends(get_current_admin),
) -> JobResponse:
    try:
        experiment = create_experiment(db, payload.key, payload.name, payload.description)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return JobResponse(status="ok", detail="Experiment created", payload={"key": experiment.key, "status": experiment.status})


@router.post("/experiments/{experiment_key}/status", response_model=JobResponse)
def update_experiment_status(
    experiment_key: str,
    payload: ExperimentStatusUpdateRequest,
    db: Session = Depends(get_db),
    _=Depends(get_current_admin),
) -> JobResponse:
    try:
        experiment = set_experiment_status(db, experiment_key, payload.status)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return JobResponse(status="ok", detail="Experiment status updated", payload={"key": experiment.key, "status": experiment.status})


@router.get("/explanations/{item_id}", response_model=ExplanationInspectionResponse)
def inspect_explanation(
    item_id: int,
    user_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
    admin=Depends(get_current_admin),
) -> ExplanationInspectionResponse:
    target_user = admin
    if user_id is not None:
        target_user = db.scalar(select(User).where(User.id == user_id))
        if target_user is None:
            raise HTTPException(status_code=404, detail="User not found")
    payload = RecommendationService(db).explain_item(target_user, item_id)
    return ExplanationInspectionResponse.model_validate(payload)


@router.get("/summary", response_model=JobResponse)
def admin_summary(db: Session = Depends(get_db), _=Depends(get_current_admin)) -> JobResponse:
    return JobResponse(status="ok", detail="Admin summary", payload=get_summary(db))


@router.get("/models", response_model=JobResponse)
def model_registry(db: Session = Depends(get_db), _=Depends(get_current_admin)) -> JobResponse:
    return JobResponse(status="ok", detail="Model registry", payload={"models": list_model_registry(db)})


@router.get("/evaluation/variants", response_model=JobResponse)
def evaluate_variants(db: Session = Depends(get_db), _=Depends(get_current_admin)) -> JobResponse:
    return JobResponse(status="ok", detail="Variant comparison", payload=compare_variants_offline(db))
