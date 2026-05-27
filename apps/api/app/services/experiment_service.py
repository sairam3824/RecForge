from __future__ import annotations

import hashlib

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from apps.api.app.core.config import settings
from apps.api.app.models import Experiment, ExperimentVariant, User, UserExperimentAssignment


DEFAULT_VARIANTS = {
    "A": {
        "name": "Collaborative Heavy",
        "config": {
            "weights": {
                "collaborative": 0.52,
                "content": 0.18,
                "popularity": 0.12,
                "recency": 0.05,
                "genre_overlap": 0.08,
                "novelty": 0.05,
            },
            "llm_enabled": False,
            "strategy": "hybrid_cf_heavy",
        },
        "is_control": True,
    },
    "B": {
        "name": "Content Heavy",
        "config": {
            "weights": {
                "collaborative": 0.2,
                "content": 0.45,
                "popularity": 0.12,
                "recency": 0.07,
                "genre_overlap": 0.1,
                "novelty": 0.06,
            },
            "llm_enabled": False,
            "strategy": "hybrid_content_heavy",
        },
        "is_control": False,
    },
    "C": {
        "name": "Hybrid + LLM",
        "config": {
            "weights": {
                "collaborative": 0.35,
                "content": 0.3,
                "popularity": 0.12,
                "recency": 0.07,
                "genre_overlap": 0.08,
                "novelty": 0.08,
            },
            "llm_enabled": True,
            "strategy": "hybrid_llm",
        },
        "is_control": False,
    },
}


def ensure_default_experiment(db: Session) -> Experiment:
    experiment = db.scalar(
        select(Experiment).options(selectinload(Experiment.variants)).where(Experiment.key == settings.default_experiment_key)
    )
    if experiment:
        return experiment

    experiment = Experiment(
        key=settings.default_experiment_key,
        name="Home Feed Strategy Test",
        description="Compares collaborative-heavy, content-heavy, and LLM-assisted ranking strategies.",
        status="active",
    )
    db.add(experiment)
    db.flush()
    for variant_key, payload in DEFAULT_VARIANTS.items():
        db.add(
            ExperimentVariant(
                experiment_id=experiment.id,
                key=variant_key,
                name=payload["name"],
                config=payload["config"],
                is_control=payload["is_control"],
            )
        )
    db.commit()
    db.refresh(experiment)
    return db.scalar(select(Experiment).options(selectinload(Experiment.variants)).where(Experiment.id == experiment.id))


def get_active_experiment(db: Session) -> Experiment:
    experiment = db.scalar(
        select(Experiment).options(selectinload(Experiment.variants)).where(Experiment.status == "active").order_by(Experiment.id.desc())
    )
    return experiment or ensure_default_experiment(db)


def list_experiments(db: Session) -> list[Experiment]:
    experiments = db.scalars(select(Experiment).options(selectinload(Experiment.variants)).order_by(Experiment.id.desc())).all()
    if not experiments:
        return [ensure_default_experiment(db)]
    return list(experiments)


def choose_variant_key(user_id: int, experiment_key: str, variant_keys: list[str]) -> str:
    if not variant_keys:
        raise ValueError("Experiment must have at least one variant")
    digest = hashlib.sha256(f"{user_id}:{experiment_key}".encode("utf-8")).hexdigest()
    bucket = int(digest[:8], 16) % len(variant_keys)
    return sorted(variant_keys)[bucket]


def get_assignment(db: Session, user: User, experiment: Experiment | None = None) -> UserExperimentAssignment:
    experiment = experiment or get_active_experiment(db)
    assignment = db.scalar(
        select(UserExperimentAssignment).where(
            UserExperimentAssignment.user_id == user.id,
            UserExperimentAssignment.experiment_id == experiment.id,
        )
    )
    if assignment:
        return assignment

    variant_key = choose_variant_key(user.id, experiment.key, [variant.key for variant in experiment.variants])
    assignment = UserExperimentAssignment(user_id=user.id, experiment_id=experiment.id, variant_key=variant_key)
    db.add(assignment)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        assignment = db.scalar(
            select(UserExperimentAssignment).where(
                UserExperimentAssignment.user_id == user.id,
                UserExperimentAssignment.experiment_id == experiment.id,
            )
        )
        return assignment
    db.refresh(assignment)
    return assignment


def get_variant_config(experiment: Experiment, variant_key: str) -> dict:
    for variant in experiment.variants:
        if variant.key == variant_key:
            return variant.config
    return DEFAULT_VARIANTS["A"]["config"]


def update_variant_weights(db: Session, variant_key: str, weights: dict[str, float]) -> ExperimentVariant:
    experiment = get_active_experiment(db)
    variant = db.scalar(
        select(ExperimentVariant).where(ExperimentVariant.experiment_id == experiment.id, ExperimentVariant.key == variant_key)
    )
    if variant is None:
        raise ValueError(f"Unknown variant {variant_key}")
    config = dict(variant.config)
    config["weights"] = weights
    variant.config = config
    db.add(variant)
    db.commit()
    db.refresh(variant)
    return variant


def create_experiment(db: Session, key: str, name: str, description: str) -> Experiment:
    existing = db.scalar(select(Experiment).where(Experiment.key == key))
    if existing:
        raise ValueError(f"Experiment {key} already exists")

    experiment = Experiment(key=key, name=name, description=description, status="paused")
    db.add(experiment)
    db.flush()
    for variant_key, payload in DEFAULT_VARIANTS.items():
        db.add(
            ExperimentVariant(
                experiment_id=experiment.id,
                key=variant_key,
                name=payload["name"],
                config=payload["config"],
                is_control=payload["is_control"],
            )
        )
    db.commit()
    return db.scalar(select(Experiment).options(selectinload(Experiment.variants)).where(Experiment.id == experiment.id))


def set_experiment_status(db: Session, experiment_key: str, status: str) -> Experiment:
    experiment = db.scalar(select(Experiment).options(selectinload(Experiment.variants)).where(Experiment.key == experiment_key))
    if experiment is None:
        raise ValueError(f"Experiment {experiment_key} not found")
    if status == "active":
        for row in db.scalars(select(Experiment).where(Experiment.id != experiment.id)).all():
            row.status = "paused"
            db.add(row)
    experiment.status = status
    db.add(experiment)
    db.commit()
    db.refresh(experiment)
    return db.scalar(select(Experiment).options(selectinload(Experiment.variants)).where(Experiment.id == experiment.id))
