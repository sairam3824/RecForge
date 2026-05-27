from __future__ import annotations

from collections import defaultdict
from uuid import uuid4

import numpy as np
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from apps.api.app.core.config import settings
from apps.api.app.models import Interaction, Item, Rating, RecommendationImpression, User
from apps.api.app.services.cache_service import delete_key, get_json, set_json
from apps.api.app.services.experiment_service import get_active_experiment, get_assignment, get_variant_config
from apps.api.app.services.item_service import serialize_item
from recforge_ml import ContentIndexer, FaissService, HybridRanker, HybridWeights, OpenRouterReranker, build_explanation
from recforge_ml.collaborative import CollaborativeTrainer


class RecommendationService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.collaborative = CollaborativeTrainer()
        self.content = ContentIndexer()
        self.faiss = FaissService()
        self.reranker = OpenRouterReranker(
            api_key=settings.openrouter_api_key,
            model=settings.openrouter_model,
            base_url=settings.openrouter_base_url,
            timeout_seconds=settings.openrouter_timeout_seconds,
        )

    def _seen_item_ids(self, user_id: int) -> set[int]:
        ratings = set(self.db.scalars(select(Rating.item_id).where(Rating.user_id == user_id)).all())
        explicit_feedback = set(
            self.db.scalars(
                select(Interaction.item_id).where(
                    Interaction.user_id == user_id,
                    Interaction.interaction_type.in_(["save", "onboarding_like", "onboarding_dislike"]),
                )
            ).all()
        )
        return ratings | explicit_feedback

    def _feedback_profile(self, user_id: int) -> dict:
        interactions = self.db.scalars(select(Interaction).where(Interaction.user_id == user_id)).all()
        disliked_item_ids = set(self.db.scalars(select(Rating.item_id).where(Rating.user_id == user_id, Rating.rating <= 2.5)).all())
        hidden_item_ids = set()
        onboarding_liked_ids = set()
        suppressed_genres: dict[str, int] = defaultdict(int)

        for interaction in interactions:
            payload = interaction.payload or {}
            genres = payload.get("genres", [])
            if interaction.interaction_type in {"hide", "not_interested", "onboarding_dislike"}:
                disliked_item_ids.add(interaction.item_id)
            if interaction.interaction_type == "hide":
                hidden_item_ids.add(interaction.item_id)
            if interaction.interaction_type == "onboarding_like":
                onboarding_liked_ids.add(interaction.item_id)
            if interaction.interaction_type in {"show_less_like_this", "onboarding_dislike", "not_interested"}:
                for genre in genres:
                    suppressed_genres[genre] += 1

        return {
            "disliked_item_ids": disliked_item_ids,
            "hidden_item_ids": hidden_item_ids,
            "onboarding_liked_ids": onboarding_liked_ids,
            "suppressed_genres": suppressed_genres,
        }

    def _recent_liked_items(self, user_id: int) -> list[Item]:
        liked_ids = set(
            self.db.scalars(
                select(Rating.item_id)
                .where(Rating.user_id == user_id, Rating.rating >= 4.0)
                .order_by(Rating.created_at.desc())
                .limit(5)
            ).all()
        )
        liked_ids.update(
            self.db.scalars(
                select(Interaction.item_id)
                .where(Interaction.user_id == user_id, Interaction.interaction_type == "onboarding_like")
                .order_by(Interaction.created_at.desc())
                .limit(5)
            ).all()
        )
        if not liked_ids:
            return []
        return list(
            self.db.scalars(
                select(Item).options(joinedload(Item.metadata_row)).where(Item.id.in_(list(liked_ids)))
            ).all()
        )

    def _all_active_items(self) -> list[Item]:
        return list(self.db.scalars(select(Item).options(joinedload(Item.metadata_row)).where(Item.is_active.is_(True))).all())

    def _popularity_scores(self) -> dict[int, float]:
        item_ids = [item.id for item in self._all_active_items()]
        if not item_ids:
            return {}
        rating_scores = {
            row[0]: float(row[1] or 0.0)
            for row in self.db.execute(
                select(Rating.item_id, func.avg(Rating.rating)).group_by(Rating.item_id)
            ).all()
        }
        click_scores = {
            row[0]: float(row[1] or 0)
            for row in self.db.execute(
                select(Interaction.item_id, func.count(Interaction.id))
                .where(Interaction.interaction_type.in_(["click", "save", "view"]))
                .group_by(Interaction.item_id)
            ).all()
        }
        max_clicks = max(click_scores.values(), default=1.0)
        return {
            item_id: min(1.0, ((rating_scores.get(item_id, 0.0) / 5.0) * 0.7) + ((click_scores.get(item_id, 0.0) / max_clicks) * 0.3))
            for item_id in item_ids
        }

    def _content_scores(self, user: User, candidate_items: list[Item]) -> tuple[dict[int, float], dict[int, str]]:
        _, embeddings, item_ids = self.content.load()
        index, faiss_item_ids = self.faiss.load()
        scores: dict[int, float] = defaultdict(float)
        similar_source: dict[int, str] = {}
        if embeddings is None or item_ids is None or index is None or faiss_item_ids is None:
            return scores, similar_source

        recent_items = self._recent_liked_items(user.id)
        if recent_items:
            id_to_position = {int(item_id): idx for idx, item_id in enumerate(item_ids.tolist())}
            for item in recent_items:
                idx = id_to_position.get(item.id)
                if idx is None:
                    continue
                query_embedding = np.expand_dims(embeddings[idx], axis=0)
                for similar_item_id, score in self.faiss.search(query_embedding, top_k=8):
                    if similar_item_id == item.id:
                        continue
                    if score > scores.get(similar_item_id, 0.0):
                        scores[similar_item_id] = float(score)
                        similar_source[similar_item_id] = item.title
        else:
            for item in candidate_items:
                overlap = len(set(item.genres) & set(user.preferred_genres))
                scores[item.id] = overlap / max(1, len(item.genres))

        return scores, similar_source

    def _row_from_item(
        self,
        item: Item,
        user: User,
        collaborative_score: float,
        content_score: float,
        popularity_score: float,
        recency_score: float,
        similar_source: str | None,
        suppressed_genres: dict[str, int],
    ) -> dict:
        genre_overlap = len(set(item.genres) & set(user.preferred_genres)) / max(1, len(item.genres))
        suppression_penalty = min(0.75, sum(suppressed_genres.get(genre, 0) for genre in item.genres) * 0.18)
        adjusted_content = max(0.0, content_score * (1.0 - suppression_penalty))
        adjusted_cf = max(0.0, collaborative_score * (1.0 - (suppression_penalty * 0.6)))
        adjusted_genre_overlap = max(0.0, genre_overlap - suppression_penalty)
        novelty_score = max(0.0, 1.0 - popularity_score)
        reason_codes = []
        if adjusted_cf >= 0.75:
            reason_codes.append("cf_signal")
        if adjusted_content >= 0.25:
            reason_codes.append("similar_item")
        if adjusted_genre_overlap >= 0.4:
            reason_codes.append("preferred_genre")
        if popularity_score >= 0.6:
            reason_codes.append("trending")
        if suppression_penalty > 0:
            reason_codes.append("suppressed_genre")

        return {
            "id": item.id,
            "title": item.title,
            "overview": item.metadata_row.overview if item.metadata_row else item.description,
            "genres": item.genres,
            "tags": item.tags,
            "item": item,
            "collaborative_score": adjusted_cf,
            "content_score": adjusted_content,
            "popularity_score": popularity_score,
            "recency_score": recency_score,
            "genre_overlap_score": adjusted_genre_overlap,
            "novelty_score": novelty_score,
            "suppression_penalty": suppression_penalty,
            "reason_codes": reason_codes or ["hybrid"],
            "similar_source": similar_source,
        }

    def _candidate_rows(self, user: User, variant_config: dict, seen_override: set[int] | None = None) -> tuple[list[dict], dict[int, str]]:
        seen = seen_override if seen_override is not None else self._seen_item_ids(user.id)
        feedback_profile = self._feedback_profile(user.id)
        excluded = seen | feedback_profile["disliked_item_ids"] | feedback_profile["hidden_item_ids"]
        items = [item for item in self._all_active_items() if item.id not in excluded]
        popularity = self._popularity_scores()
        collaborative_scores = self.collaborative.score_candidates(user.id, [item.id for item in items])
        content_scores, similar_source = self._content_scores(user, items)
        max_year = max((item.year for item in items), default=2024)
        min_year = min((item.year for item in items), default=2018)
        popularity_values = list(popularity.values()) or [1.0]
        max_popularity = max(popularity_values)

        candidates = []
        for item in items:
            popularity_score = popularity.get(item.id, 0.0) / max_popularity if max_popularity else 0.0
            collaborative_score = max(0.0, min(collaborative_scores.get(item.id, 0.0) / 5.0, 1.0))
            content_score = max(0.0, min(content_scores.get(item.id, 0.0), 1.0))
            recency_score = (item.year - min_year) / max(1, max_year - min_year)
            candidates.append(
                self._row_from_item(
                    item=item,
                    user=user,
                    collaborative_score=collaborative_score,
                    content_score=content_score,
                    popularity_score=popularity_score,
                    recency_score=recency_score,
                    similar_source=similar_source.get(item.id),
                    suppressed_genres=feedback_profile["suppressed_genres"],
                )
            )
        return candidates, similar_source

    def rank_candidates_for_variant(
        self,
        user: User,
        variant_config: dict,
        limit: int | None = None,
        allow_llm: bool = True,
        seen_override: set[int] | None = None,
    ) -> list[dict]:
        candidates, _ = self._candidate_rows(user, variant_config, seen_override=seen_override)
        weights = HybridWeights(**variant_config["weights"])
        ranker = HybridRanker(weights)
        ranked = ranker.score(candidates)
        if allow_llm:
            ranked = self._apply_rerank(user, ranked, variant_config)
        return ranked[:limit] if limit is not None else ranked

    def _apply_rerank(self, user: User, ranked: list[dict], variant_config: dict) -> list[dict]:
        if not variant_config.get("llm_enabled") or not settings.llm_rerank_enabled:
            return ranked
        top_candidates = ranked[:6]
        recent_titles = [item.title for item in self._recent_liked_items(user.id)]
        disliked_genres = [genre for genre, count in self._feedback_profile(user.id)["suppressed_genres"].items() if count > 0]
        result = self.reranker.rerank(
            user_profile={
                "favorite_genres": user.preferred_genres,
                "recent_liked_items": recent_titles,
                "disliked_genres": disliked_genres,
            },
            candidates=top_candidates,
        )
        if not result:
            return ranked

        by_id = {candidate["id"]: candidate for candidate in top_candidates}
        reranked = []
        for item_id in result["ranked_ids"]:
            candidate = dict(by_id[item_id])
            rationale = result["rationale_by_id"].get(str(item_id)) or result["rationale_by_id"].get(item_id)
            if rationale:
                candidate["llm_hint"] = rationale
            reranked.append(candidate)
        remainder = [candidate for candidate in ranked if candidate["id"] not in result["ranked_ids"]]
        return reranked + remainder

    def _to_payload(
        self,
        rail: str,
        ranked: list[dict],
        variant_key: str,
        strategy: str,
        favorite_genres: list[str],
        debug: bool,
    ) -> list[dict]:
        payload = []
        for row in ranked:
            item = row["item"]
            explanation = build_explanation(
                title=row.get("similar_source") or item.title,
                genres=item.genres,
                reason_codes=row["reason_codes"],
                favorite_genres=favorite_genres,
                llm_hint=row.get("llm_hint"),
            )
            if row.get("similar_source"):
                explanation = f"Because you liked {row['similar_source']}, this shares nearby themes and tone."
            payload.append(
                {
                    "item": serialize_item(item),
                    "score": round(float(row["hybrid_score"]), 4),
                    "strategy": strategy,
                    "variant_key": variant_key,
                    "explanation": explanation,
                    "reason_codes": row["reason_codes"],
                    "debug": {
                        "collaborative_score": row["collaborative_score"],
                        "content_score": row["content_score"],
                        "popularity_score": row["popularity_score"],
                        "recency_score": row["recency_score"],
                        "genre_overlap_score": row["genre_overlap_score"],
                        "novelty_score": row["novelty_score"],
                    }
                    if debug
                    else None,
                }
            )
        return payload

    def _log_impressions(self, user: User, variant_key: str, strategy: str, request_id: str, rail: str, items: list[dict]) -> None:
        for row in items:
            self.db.add(
                RecommendationImpression(
                    request_id=request_id,
                    user_id=user.id,
                    item_id=row["item"]["id"],
                    rail=rail,
                    strategy=strategy,
                    variant_key=variant_key,
                    score=row["score"],
                    reason_codes=row["reason_codes"],
                )
            )
        self.db.commit()

    def home(self, user: User, debug: bool = False) -> dict:
        experiment = get_active_experiment(self.db)
        assignment = get_assignment(self.db, user, experiment)
        variant_config = get_variant_config(experiment, assignment.variant_key)
        cache_key = f"recforge:home:{user.id}:{assignment.variant_key}:debug={str(debug).lower()}"
        cached = get_json(cache_key)
        if cached:
            return cached

        ranked = self.rank_candidates_for_variant(user, variant_config)

        top_picks = ranked[:8]
        because_you_liked = [row for row in ranked if "similar_item" in row["reason_codes"]][:8]
        trending = sorted(ranked, key=lambda row: row["popularity_score"], reverse=True)[:8]
        new_for_you = sorted(ranked, key=lambda row: row["recency_score"], reverse=True)[:8]

        request_id = str(uuid4())
        strategy = variant_config.get("strategy", "hybrid")
        rails = [
            {
                "rail": "top_picks",
                "items": self._to_payload("top_picks", top_picks, assignment.variant_key, strategy, user.preferred_genres, debug),
            },
            {
                "rail": "because_you_liked",
                "items": self._to_payload(
                    "because_you_liked",
                    because_you_liked,
                    assignment.variant_key,
                    strategy,
                    user.preferred_genres,
                    debug,
                ),
            },
            {
                "rail": "trending_now",
                "items": self._to_payload("trending_now", trending, assignment.variant_key, strategy, user.preferred_genres, debug),
            },
            {
                "rail": "new_for_you",
                "items": self._to_payload("new_for_you", new_for_you, assignment.variant_key, strategy, user.preferred_genres, debug),
            },
        ]
        payload = {"request_id": request_id, "variant_key": assignment.variant_key, "rails": rails}

        for rail in rails:
            self._log_impressions(user, assignment.variant_key, strategy, request_id, rail["rail"], rail["items"])

        set_json(cache_key, payload, settings.recommendation_cache_ttl_seconds)
        return payload

    def similar(self, user: User, item_id: int, debug: bool = False) -> list[dict]:
        item = self.db.scalar(select(Item).options(joinedload(Item.metadata_row)).where(Item.id == item_id))
        if item is None:
            return []
        _, embeddings, item_ids = self.content.load()
        if embeddings is None or item_ids is None:
            return []
        index_map = {int(value): idx for idx, value in enumerate(item_ids.tolist())}
        idx = index_map.get(item.id)
        if idx is None:
            return []
        results = self.faiss.search(np.expand_dims(embeddings[idx], axis=0), top_k=10)
        candidate_items = {
            row.id: row
            for row in self.db.scalars(
                select(Item).options(joinedload(Item.metadata_row)).where(Item.id.in_([item_id for item_id, _ in results]))
            ).all()
        }
        payload = []
        for similar_id, score in results:
            if similar_id == item.id or similar_id not in candidate_items:
                continue
            similar_item = candidate_items[similar_id]
            payload.append(
                {
                    "item": serialize_item(similar_item),
                    "score": round(float(score), 4),
                    "strategy": "content_similarity",
                    "variant_key": "similar",
                    "explanation": f"Similar themes to {item.title} across genres, tags, and overview signals.",
                    "reason_codes": ["similar_item", "content_match"],
                    "debug": {"content_score": score} if debug else None,
                }
            )
        return payload[:8]

    def explain_item(self, user: User, item_id: int) -> dict:
        item = self.db.scalar(select(Item).options(joinedload(Item.metadata_row)).where(Item.id == item_id))
        if item is None:
            return {"user_id": user.id, "item_id": item_id, "variant_key": "n/a", "explanation": "Item not found", "reason_codes": [], "contributions": {}}

        experiment = get_active_experiment(self.db)
        assignment = get_assignment(self.db, user, experiment)
        variant_config = get_variant_config(experiment, assignment.variant_key)
        ranked = self.rank_candidates_for_variant(user, variant_config, allow_llm=False)
        candidate = next((row for row in ranked if row["id"] == item_id), None)
        excluded = False
        if candidate is None:
            excluded = True
            popularity = self._popularity_scores()
            content_scores, similar_sources = self._content_scores(user, [item])
            max_year = max((row.year for row in self._all_active_items()), default=item.year)
            min_year = min((row.year for row in self._all_active_items()), default=item.year)
            candidate = self._row_from_item(
                item=item,
                user=user,
                collaborative_score=min(self.collaborative.score_candidates(user.id, [item.id]).get(item.id, 0.0) / 5.0, 1.0),
                content_score=min(content_scores.get(item.id, 0.0), 1.0),
                popularity_score=popularity.get(item.id, 0.0),
                recency_score=(item.year - min_year) / max(1, max_year - min_year),
                similar_source=similar_sources.get(item.id),
                suppressed_genres=self._feedback_profile(user.id)["suppressed_genres"],
            )
            weights = HybridWeights(**variant_config["weights"])
            candidate["hybrid_score"] = float(HybridRanker(weights).score([candidate])[0]["hybrid_score"])

        explanation = build_explanation(
            title=candidate.get("similar_source") or item.title,
            genres=item.genres,
            reason_codes=candidate["reason_codes"],
            favorite_genres=user.preferred_genres,
            llm_hint=candidate.get("llm_hint"),
        )
        if candidate.get("similar_source"):
            explanation = f"Because you liked {candidate['similar_source']}, this matches nearby themes and metadata signals."

        return {
            "user_id": user.id,
            "item_id": item.id,
            "variant_key": assignment.variant_key,
            "title": item.title,
            "explanation": explanation,
            "reason_codes": candidate["reason_codes"],
            "contributions": {
                "hybrid_score": round(float(candidate.get("hybrid_score", 0.0)), 4),
                "collaborative_score": round(float(candidate.get("collaborative_score", 0.0)), 4),
                "content_score": round(float(candidate.get("content_score", 0.0)), 4),
                "popularity_score": round(float(candidate.get("popularity_score", 0.0)), 4),
                "recency_score": round(float(candidate.get("recency_score", 0.0)), 4),
                "genre_overlap_score": round(float(candidate.get("genre_overlap_score", 0.0)), 4),
                "novelty_score": round(float(candidate.get("novelty_score", 0.0)), 4),
                "suppression_penalty": round(float(candidate.get("suppression_penalty", 0.0)), 4),
            },
            "excluded": excluded,
        }

    def invalidate_user_cache(self, user_id: int) -> None:
        experiment = get_active_experiment(self.db)
        for variant in experiment.variants:
            delete_key(f"recforge:home:{user_id}:{variant.key}:debug=false")
            delete_key(f"recforge:home:{user_id}:{variant.key}:debug=true")
