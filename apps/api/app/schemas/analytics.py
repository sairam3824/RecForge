from __future__ import annotations

from pydantic import BaseModel


class StrategyMetric(BaseModel):
    key: str
    impressions: int
    clicks: int
    ctr: float


class FunnelMetric(BaseModel):
    key: str
    impressions: int
    clicks: int
    saves: int
    ratings: int
    hides: int
    not_interested: int
    ctr: float
    save_rate: float
    rating_rate: float
    hide_rate: float


class AnalyticsSummaryResponse(BaseModel):
    totals: dict
    ctr_by_variant: list[StrategyMetric]
    funnel_by_variant: list[FunnelMetric]
    offline_metrics: dict
    experiment_assignment_counts: dict
    recent_training_runs: list[dict]
