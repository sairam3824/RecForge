from __future__ import annotations

from pydantic import BaseModel, ConfigDict, EmailStr


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    full_name: str
    preferred_genres: list[str]
    is_admin: bool


class UserPreferencesUpdate(BaseModel):
    preferred_genres: list[str]
    liked_item_ids: list[int] = []
    disliked_item_ids: list[int] = []
