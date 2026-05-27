from __future__ import annotations

from pydantic import BaseModel

from .item import ItemResponse


class RecommendationItem(BaseModel):
    item: ItemResponse
    score: float
    strategy: str
    variant_key: str
    explanation: str
    reason_codes: list[str]
    debug: dict | None = None


class RecommendationRail(BaseModel):
    rail: str
    items: list[RecommendationItem]


class HomeRecommendationsResponse(BaseModel):
    request_id: str
    variant_key: str
    rails: list[RecommendationRail]

