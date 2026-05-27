from __future__ import annotations

from datetime import datetime, timezone

import numpy as np
import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from apps.api.app.models import Item, ModelRegistry, Rating, TrainingRun, User
from apps.api.app.services.experiment_service import get_active_experiment
from apps.api.app.services.recommendation_service import RecommendationService
from recforge_ml import (
    CollaborativeTrainer,
    ContentIndexer,
    FaissService,
    evaluate_holdout,
)


def _ratings_frame(db: Session) -> pd.DataFrame:
    ratings = db.scalars(select(Rating)).all()
    return pd.DataFrame([{"user_id": row.user_id, "item_id": row.item_id, "rating": row.rating} for row in ratings])


def _items_frame(db: Session) -> pd.DataFrame:
    items = db.scalars(select(Item).options(joinedload(Item.metadata_row))).all()
    return pd.DataFrame(
        [
            {
                "id": item.id,
                "title": item.title,
                "overview": item.metadata_row.overview if item.metadata_row else item.description,
                "genres": item.genres,
                "tags": item.tags,
                "cast": item.cast_members,
            }
            for item in items
        ]
    )


def _holdout_split(ratings_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    if ratings_df.empty:
        return ratings_df.copy(), ratings_df.copy()
    test_idx = ratings_df.groupby("user_id").tail(1).index
    test_df = ratings_df.loc[test_idx].reset_index(drop=True)
    train_df = ratings_df.drop(index=test_idx).reset_index(drop=True)
    return train_df, test_df


def train_all_models(db: Session) -> dict:
    run = TrainingRun(job_type="full_refresh", status="running", notes="Collaborative + content + FAISS refresh")
    db.add(run)
    db.commit()
    db.refresh(run)

    ratings_df = _ratings_frame(db)
    items_df = _items_frame(db)
    if ratings_df.empty or items_df.empty:
        run.status = "failed"
        run.notes = "Seed data missing"
        run.completed_at = datetime.now(timezone.utc)
        db.add(run)
        db.commit()
        return {"status": "failed", "detail": "Seed data missing"}

    train_df, test_df = _holdout_split(ratings_df)
    trainer = CollaborativeTrainer()
    trainer.train(train_df if not train_df.empty else ratings_df)

    recommendations: dict[int, list[int]] = {}
    rmse_errors = []
    mae_errors = []
    all_item_ids = items_df["id"].tolist()
    for row in test_df.itertuples():
        seen_items = set(train_df[train_df["user_id"] == row.user_id]["item_id"].tolist())
        candidate_ids = [item_id for item_id in all_item_ids if item_id not in seen_items]
        scored = trainer.score_candidates(int(row.user_id), candidate_ids)
        ranked = [item_id for item_id, _ in sorted(scored.items(), key=lambda pair: pair[1], reverse=True)[:10]]
        recommendations[int(row.user_id)] = ranked
        prediction = scored.get(int(row.item_id), 0.0)
        rmse_errors.append((prediction - float(row.rating)) ** 2)
        mae_errors.append(abs(prediction - float(row.rating)))

    popularity_counts = ratings_df["item_id"].value_counts().to_dict()
    offline_metrics = evaluate_holdout(
        test_df,
        recommendations,
        k=10,
        catalog_size=len(all_item_ids),
        item_popularity={int(item_id): int(count) for item_id, count in popularity_counts.items()},
    )
    offline_metrics["rmse"] = round(float(np.sqrt(np.mean(rmse_errors))) if rmse_errors else 0.0, 4)
    offline_metrics["mae"] = round(float(np.mean(mae_errors)) if mae_errors else 0.0, 4)

    trainer.train(ratings_df)
    content_indexer = ContentIndexer()
    _, embeddings = content_indexer.fit(items_df)
    faiss_service = FaissService()
    faiss_service.build(embeddings, items_df["id"].to_numpy(dtype=np.int64))

    version = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    registry_entries = [
        ModelRegistry(model_type="collaborative", version=version, artifact_path=trainer.model_path, metrics=offline_metrics),
        ModelRegistry(model_type="content", version=version, artifact_path=content_indexer.embeddings_path, metrics={"n_items": int(len(items_df))}),
        ModelRegistry(model_type="faiss", version=version, artifact_path=faiss_service.index_path, metrics={"n_vectors": int(len(items_df))}),
    ]
    for entry in registry_entries:
        db.add(entry)

    run.status = "completed"
    run.metrics = offline_metrics
    run.completed_at = datetime.now(timezone.utc)
    db.add(run)
    db.commit()

    return {
        "status": "completed",
        "detail": "Models refreshed",
        "metrics": offline_metrics,
        "artifacts": {
            "collaborative": trainer.model_path,
            "content_embeddings": content_indexer.embeddings_path,
            "faiss_index": faiss_service.index_path,
        },
    }


def rebuild_faiss_index(db: Session) -> dict:
    items_df = _items_frame(db)
    content_indexer = ContentIndexer()
    _, embeddings = content_indexer.fit(items_df)
    faiss_service = FaissService()
    artifacts = faiss_service.build(embeddings, items_df["id"].to_numpy(dtype=np.int64))
    return {"status": "completed", "detail": "FAISS rebuilt", "artifacts": {"index_path": artifacts.index_path}}


def list_model_registry(db: Session) -> list[dict]:
    rows = db.scalars(select(ModelRegistry).order_by(ModelRegistry.created_at.desc(), ModelRegistry.id.desc()).limit(20)).all()
    return [
        {
            "id": row.id,
            "model_type": row.model_type,
            "version": row.version,
            "artifact_path": row.artifact_path,
            "metrics": row.metrics,
            "status": row.status,
            "created_at": row.created_at.isoformat() if hasattr(row.created_at, "isoformat") else str(row.created_at),
        }
        for row in rows
    ]


def compare_variants_offline(db: Session) -> dict:
    ratings_df = _ratings_frame(db)
    items_df = _items_frame(db)
    if ratings_df.empty or items_df.empty:
        return {"variants": []}

    train_df, test_df = _holdout_split(ratings_df)
    popularity_counts = ratings_df["item_id"].value_counts().to_dict()
    user_ids = sorted(test_df["user_id"].unique().tolist())
    users = {
        user.id: user
        for user in db.scalars(select(User).where(User.id.in_(user_ids))).all()
    }
    experiment = get_active_experiment(db)
    recommendation_service = RecommendationService(db)
    variants_payload = []

    for variant in experiment.variants:
        recommendations: dict[int, list[int]] = {}
        for user_id in user_ids:
            user = users.get(int(user_id))
            if user is None:
                continue
            seen_override = set(train_df[train_df["user_id"] == user_id]["item_id"].tolist())
            ranked = recommendation_service.rank_candidates_for_variant(
                user,
                variant.config,
                limit=10,
                allow_llm=False,
                seen_override=seen_override,
            )
            recommendations[int(user_id)] = [row["id"] for row in ranked[:10]]

        metrics = evaluate_holdout(
            test_df,
            recommendations,
            k=10,
            catalog_size=len(items_df),
            item_popularity={int(item_id): int(count) for item_id, count in popularity_counts.items()},
        )
        variants_payload.append({"variant_key": variant.key, "variant_name": variant.name, "metrics": metrics})

    return {"experiment_key": experiment.key, "variants": variants_payload}
