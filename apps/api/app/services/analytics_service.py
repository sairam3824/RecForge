from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from apps.api.app.models import (
    Interaction,
    Item,
    Rating,
    RecommendationImpression,
    TrainingRun,
    User,
    UserExperimentAssignment,
)


def get_summary(db: Session) -> dict:
    totals = {
        "users": db.scalar(select(func.count(User.id))) or 0,
        "items": db.scalar(select(func.count(Item.id))) or 0,
        "ratings": db.scalar(select(func.count(Rating.id))) or 0,
        "interactions": db.scalar(select(func.count(Interaction.id))) or 0,
        "impressions": db.scalar(select(func.count(RecommendationImpression.id))) or 0,
        "saves": db.scalar(select(func.count(Interaction.id)).where(Interaction.interaction_type == "save")) or 0,
        "clicks": db.scalar(select(func.count(Interaction.id)).where(Interaction.interaction_type == "click")) or 0,
        "views": db.scalar(select(func.count(Interaction.id)).where(Interaction.interaction_type == "view")) or 0,
        "not_interested": db.scalar(select(func.count(Interaction.id)).where(Interaction.interaction_type == "not_interested")) or 0,
        "hides": db.scalar(select(func.count(Interaction.id)).where(Interaction.interaction_type == "hide")) or 0,
    }

    impression_counts = {
        (row[0] or "unassigned"): int(row[1] or 0)
        for row in db.execute(
            select(RecommendationImpression.variant_key, func.count(RecommendationImpression.id))
            .group_by(RecommendationImpression.variant_key)
        ).all()
    }
    click_counts = {
        (row[0] or "unassigned"): int(row[1] or 0)
        for row in db.execute(
            select(Interaction.variant_key, func.count(Interaction.id))
            .where(Interaction.interaction_type == "click")
            .group_by(Interaction.variant_key)
        ).all()
    }
    ctr_by_variant = [
        {
            "key": variant_key,
            "impressions": impressions,
            "clicks": click_counts.get(variant_key, 0),
            "ctr": round((click_counts.get(variant_key, 0) / impressions), 4) if impressions else 0.0,
        }
        for variant_key, impressions in sorted(impression_counts.items())
    ]

    interaction_counts = {
        (row[0] or "unassigned", row[1]): int(row[2] or 0)
        for row in db.execute(
            select(Interaction.variant_key, Interaction.interaction_type, func.count(Interaction.id))
            .group_by(Interaction.variant_key, Interaction.interaction_type)
        ).all()
    }
    funnel_by_variant = []
    for variant_key, impressions in sorted(impression_counts.items()):
        clicks = interaction_counts.get((variant_key, "click"), 0)
        saves = interaction_counts.get((variant_key, "save"), 0)
        ratings = interaction_counts.get((variant_key, "rate"), 0)
        hides = interaction_counts.get((variant_key, "hide"), 0)
        not_interested = interaction_counts.get((variant_key, "not_interested"), 0)
        funnel_by_variant.append(
            {
                "key": variant_key,
                "impressions": impressions,
                "clicks": clicks,
                "saves": saves,
                "ratings": ratings,
                "hides": hides,
                "not_interested": not_interested,
                "ctr": round((clicks / impressions), 4) if impressions else 0.0,
                "save_rate": round((saves / impressions), 4) if impressions else 0.0,
                "rating_rate": round((ratings / impressions), 4) if impressions else 0.0,
                "hide_rate": round(((hides + not_interested) / impressions), 4) if impressions else 0.0,
            }
        )

    assignment_counts = {
        row[0]: int(row[1] or 0)
        for row in db.execute(
            select(UserExperimentAssignment.variant_key, func.count(UserExperimentAssignment.id))
            .group_by(UserExperimentAssignment.variant_key)
        ).all()
    }
    latest_training = db.scalars(
        select(TrainingRun).where(TrainingRun.status == "completed").order_by(TrainingRun.started_at.desc()).limit(5)
    ).all()
    offline_metrics = latest_training[0].metrics if latest_training else {}
    return {
        "totals": totals,
        "ctr_by_variant": ctr_by_variant,
        "funnel_by_variant": funnel_by_variant,
        "offline_metrics": offline_metrics,
        "experiment_assignment_counts": assignment_counts,
        "recent_training_runs": [
            {
                "id": run.id,
                "job_type": run.job_type,
                "status": run.status,
                "started_at": run.started_at.isoformat() if hasattr(run.started_at, "isoformat") else str(run.started_at),
                "completed_at": run.completed_at.isoformat() if run.completed_at else None,
                "metrics": run.metrics,
                "notes": run.notes,
            }
            for run in latest_training
        ],
    }
