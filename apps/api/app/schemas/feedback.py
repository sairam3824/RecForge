from __future__ import annotations

from pydantic import BaseModel, Field


class RatingRequest(BaseModel):
    item_id: int
    rating: float = Field(ge=0.5, le=5.0)
    variant_key: str | None = None


class InteractionRequest(BaseModel):
    item_id: int
    interaction_type: str
    variant_key: str | None = None
    session_id: str | None = None
    dwell_ms: int | None = None
    metadata: dict = Field(default_factory=dict)
