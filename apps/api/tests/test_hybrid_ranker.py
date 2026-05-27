from recforge_ml import HybridRanker, HybridWeights


def test_hybrid_ranker_orders_by_weighted_score() -> None:
    ranker = HybridRanker(HybridWeights(collaborative=0.7, content=0.1, popularity=0.1, recency=0.05, genre_overlap=0.03, novelty=0.02))
    ranked = ranker.score(
        [
            {"id": 1, "collaborative_score": 0.9, "content_score": 0.2, "popularity_score": 0.1, "recency_score": 0.1, "genre_overlap_score": 0.2, "novelty_score": 0.1},
            {"id": 2, "collaborative_score": 0.5, "content_score": 0.9, "popularity_score": 0.3, "recency_score": 0.2, "genre_overlap_score": 0.5, "novelty_score": 0.2},
        ]
    )
    assert [row["id"] for row in ranked] == [1, 2]

