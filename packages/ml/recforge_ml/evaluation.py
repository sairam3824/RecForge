from __future__ import annotations

import math
from collections import defaultdict

import pandas as pd


def _safe_div(numerator: float, denominator: float) -> float:
    return numerator / denominator if denominator else 0.0


def evaluate_holdout(
    test_df: pd.DataFrame,
    recommendations: dict[int, list[int]],
    k: int = 10,
    catalog_size: int | None = None,
    item_popularity: dict[int, int] | None = None,
) -> dict[str, float]:
    relevant_by_user: dict[int, set[int]] = defaultdict(set)
    for row in test_df.itertuples():
        if getattr(row, "rating", 0) >= 4.0:
            relevant_by_user[int(row.user_id)].add(int(row.item_id))

    precisions = []
    recalls = []
    ndcgs = []
    diversities = []
    novelties = []
    coverage_items = set()
    total_slots = 0

    for user_id, recommended in recommendations.items():
        recommended_k = recommended[:k]
        relevant = relevant_by_user.get(user_id, set())
        hits = [1 if item_id in relevant else 0 for item_id in recommended_k]
        coverage_items.update(recommended_k)
        total_slots += len(recommended_k)
        precisions.append(_safe_div(sum(hits), len(recommended_k) or k))
        recalls.append(_safe_div(sum(hits), len(relevant)))
        dcg = sum(hit / math.log2(idx + 2) for idx, hit in enumerate(hits))
        ideal_hits = [1] * min(len(relevant), k)
        idcg = sum(hit / math.log2(idx + 2) for idx, hit in enumerate(ideal_hits))
        ndcgs.append(_safe_div(dcg, idcg))
        diversities.append(_safe_div(len(set(recommended_k)), len(recommended_k)))
        if item_popularity:
            novelties.append(
                sum(1 / math.log2(item_popularity.get(item_id, 1) + 2) for item_id in recommended_k) / max(1, len(recommended_k))
            )

    effective_catalog_size = max(catalog_size or len(coverage_items) or 1, 1)
    coverage = _safe_div(len(coverage_items), effective_catalog_size)
    aggregate_diversity = _safe_div(len(coverage_items), total_slots)
    novelty = sum(novelties) / max(1, len(novelties)) if novelties else aggregate_diversity

    return {
        "precision_at_k": round(sum(precisions) / max(1, len(precisions)), 4),
        "recall_at_k": round(sum(recalls) / max(1, len(recalls)), 4),
        "ndcg_at_k": round(sum(ndcgs) / max(1, len(ndcgs)), 4),
        "coverage": round(min(1.0, coverage), 4),
        "diversity": round(min(1.0, max(0.0, (sum(diversities) / max(1, len(diversities)) + aggregate_diversity) / 2)), 4),
        "novelty": round(min(1.0, max(0.0, novelty)), 4),
    }
