from __future__ import annotations

from pydantic import BaseModel


class ExperimentVariantResponse(BaseModel):
    key: str
    name: str
    config: dict
    is_control: bool


class ExperimentResponse(BaseModel):
    key: str
    name: str
    description: str
    status: str
    variants: list[ExperimentVariantResponse]
    assignment_variant: str | None = None

