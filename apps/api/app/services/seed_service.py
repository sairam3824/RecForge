from __future__ import annotations

import csv
import json
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from apps.api.app.core.security import hash_password
from apps.api.app.models import Item, ItemMetadata, Rating, User
from apps.api.app.services.experiment_service import ensure_default_experiment


REPO_ROOT = Path(__file__).resolve().parents[4]
SEED_DIR = REPO_ROOT / "data" / "seeds"


def seed_demo_data(db: Session) -> dict:
    users_payload = json.loads((SEED_DIR / "users.json").read_text())
    items_payload = json.loads((SEED_DIR / "items.json").read_text())
    ratings_payload = list(csv.DictReader((SEED_DIR / "ratings.csv").read_text().splitlines()))

    for index, user_payload in enumerate(users_payload, start=1):
        existing = db.scalar(select(User).where(User.email == user_payload["email"]))
        if existing:
            continue
        db.add(
            User(
                id=index,
                email=user_payload["email"],
                full_name=user_payload["full_name"],
                password_hash=hash_password(user_payload["password"]),
                preferred_genres=user_payload["preferred_genres"],
                is_admin=user_payload["is_admin"],
            )
        )
    max_seed_user_id = max(int(row["user_id"]) for row in ratings_payload)
    for user_id in range(len(users_payload) + 1, max_seed_user_id + 1):
        if db.scalar(select(User).where(User.id == user_id)):
            continue
        db.add(
            User(
                id=user_id,
                email=f"demo{user_id}@recforge.dev",
                full_name=f"Demo User {user_id}",
                password_hash=hash_password("RecForge123!"),
                preferred_genres=["Drama", "Sci-Fi"],
                is_admin=False,
            )
        )

    for item_payload in items_payload:
        if db.scalar(select(Item).where(Item.id == item_payload["id"])):
            continue
        item = Item(
            id=item_payload["id"],
            slug=item_payload["slug"],
            title=item_payload["title"],
            description=item_payload["overview"],
            genres=item_payload["genres"],
            tags=item_payload["tags"],
            cast_members=item_payload["cast"],
            year=item_payload["year"],
            poster_url=item_payload["poster_url"],
            language=item_payload["language"],
            domain="movie",
        )
        db.add(item)
        db.flush()
        db.add(
            ItemMetadata(
                item_id=item.id,
                overview=item_payload["overview"],
                runtime_minutes=110,
                language=item_payload["language"],
                extra={"seed": True},
            )
        )

    for rating_payload in ratings_payload:
        exists = db.scalar(
            select(Rating).where(
                Rating.user_id == int(rating_payload["user_id"]),
                Rating.item_id == int(rating_payload["item_id"]),
            )
        )
        if exists:
            continue
        db.add(
            Rating(
                user_id=int(rating_payload["user_id"]),
                item_id=int(rating_payload["item_id"]),
                rating=float(rating_payload["rating"]),
            )
        )

    db.commit()
    experiment = ensure_default_experiment(db)
    return {
        "users": db.scalar(select(func.count(User.id))) or 0,
        "items": len(items_payload),
        "ratings": len(ratings_payload),
        "experiment": experiment.key,
    }
