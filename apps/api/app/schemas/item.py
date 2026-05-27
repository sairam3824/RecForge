from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class ItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    slug: str
    title: str
    description: str
    genres: list[str]
    tags: list[str]
    cast_members: list[str]
    year: int
    poster_url: str
    language: str
    overview: str | None = None


class ItemListResponse(BaseModel):
    items: list[ItemResponse]
    total: int

