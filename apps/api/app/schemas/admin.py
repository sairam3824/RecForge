from __future__ import annotations

from pydantic import BaseModel


class ExperimentCreateRequest(BaseModel):
    key: str
    name: str
    description: str


class ExperimentStatusUpdateRequest(BaseModel):
    status: str


class WeightUpdateRequest(BaseModel):
    variant_key: str = "A"
    collaborative: float
    content: float
    popularity: float
    recency: float
    genre_overlap: float
    novelty: float


class ExplanationInspectionResponse(BaseModel):
    user_id: int
    item_id: int
    variant_key: str
    title: str
    explanation: str
    reason_codes: list[str]
    contributions: dict
    excluded: bool = False


class ModelRegistryEntryResponse(BaseModel):
    id: int
    model_type: str
    version: str
    artifact_path: str
    metrics: dict
    status: str
    created_at: str


class VariantEvaluationResponse(BaseModel):
    variant_key: str
    variant_name: str
    metrics: dict


class JobResponse(BaseModel):
    status: str
    detail: str
    payload: dict | None = None
