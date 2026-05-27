from __future__ import annotations

import math

import numpy as np
from sqlalchemy import String, cast, func, or_, select
from sqlalchemy.orm import Session, joinedload

from apps.api.app.models import Interaction, Item, Rating
from recforge_ml import ContentIndexer


def serialize_item(item: Item) -> dict:
    return {
        "id": item.id,
        "slug": item.slug,
        "title": item.title,
        "description": item.description,
        "genres": item.genres,
        "tags": item.tags,
        "cast_members": item.cast_members,
        "year": item.year,
        "poster_url": item.poster_url,
        "language": item.language,
        "overview": item.metadata_row.overview if item.metadata_row else item.description,
    }


def _semantic_scores(query: str) -> dict[int, float]:
    indexer = ContentIndexer()
    vectorizer, embeddings, item_ids = indexer.load()
    if vectorizer is None or embeddings is None or item_ids is None or not query.strip():
        return {}

    query_vector = vectorizer.transform([query]).astype(np.float32).toarray()
    query_norm = np.linalg.norm(query_vector)
    if query_norm == 0:
        return {}
    query_vector = query_vector / max(query_norm, 1e-9)
    scores = embeddings @ query_vector[0]
    top_indices = np.argsort(scores)[::-1][:40]
    return {
        int(item_ids[idx]): float(scores[idx])
        for idx in top_indices
        if idx < len(item_ids) and float(scores[idx]) > 0
    }


def list_items(db: Session, query: str | None = None, genre: str | None = None, limit: int = 24, offset: int = 0) -> tuple[list[Item], int]:
    stmt = select(Item).options(joinedload(Item.metadata_row)).where(Item.is_active.is_(True))
    count_stmt = select(func.count()).select_from(Item).where(Item.is_active.is_(True))

    if query:
        candidate_rows = db.scalars(stmt).all()
        semantic_scores = _semantic_scores(query)
        normalized_query = query.lower().strip()
        scored_items: list[tuple[float, Item]] = []
        for item in candidate_rows:
            haystack_title = item.title.lower()
            haystack_description = item.description.lower()
            keyword_score = 0.0
            if normalized_query in haystack_title:
                keyword_score += 1.2
            if normalized_query in haystack_description:
                keyword_score += 0.7
            for token in normalized_query.split():
                if token in haystack_title:
                    keyword_score += 0.5
                if token in haystack_description:
                    keyword_score += 0.2
            semantic_score = semantic_scores.get(item.id, 0.0)
            blended_score = keyword_score + semantic_score
            if blended_score > 0:
                scored_items.append((blended_score, item))

        if genre:
            scored_items = [(score, item) for score, item in scored_items if genre in item.genres]
        scored_items.sort(key=lambda pair: (pair[0], pair[1].year), reverse=True)
        items = [item for _, item in scored_items[offset : offset + limit]]
        return items, len(scored_items)

    if genre:
        genre_pattern = f"%{genre}%"
        stmt = stmt.where(cast(Item.genres, String).like(genre_pattern))
        count_stmt = count_stmt.where(cast(Item.genres, String).like(genre_pattern))

    items = db.scalars(stmt.order_by(Item.year.desc(), Item.title.asc()).limit(limit).offset(offset)).all()
    total = db.scalar(count_stmt) or 0
    return list(items), int(total)


def get_item(db: Session, item_id: int) -> Item | None:
    return db.scalar(select(Item).options(joinedload(Item.metadata_row)).where(Item.id == item_id))


def get_saved_items(db: Session, user_id: int) -> list[Item]:
    subquery = (
        select(Interaction.item_id, func.max(Interaction.created_at).label("created_at"))
        .where(Interaction.user_id == user_id, Interaction.interaction_type == "save")
        .group_by(Interaction.item_id)
        .subquery()
    )
    return list(
        db.scalars(
            select(Item)
            .join(subquery, subquery.c.item_id == Item.id)
            .options(joinedload(Item.metadata_row))
            .order_by(subquery.c.created_at.desc())
        ).all()
    )


def get_average_rating(db: Session, item_id: int) -> float:
    avg = db.scalar(select(func.avg(Rating.rating)).where(Rating.item_id == item_id))
    return round(float(avg or 0.0), 2)
