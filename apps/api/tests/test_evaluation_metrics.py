import pandas as pd

from recforge_ml.evaluation import evaluate_holdout


def test_evaluation_metrics_are_bounded() -> None:
    test_df = pd.DataFrame(
        [
            {"user_id": 1, "item_id": 10, "rating": 5.0},
            {"user_id": 2, "item_id": 11, "rating": 4.0},
        ]
    )
    recommendations = {
        1: [10, 12, 13],
        2: [11, 14, 15],
    }

    metrics = evaluate_holdout(
        test_df,
        recommendations,
        k=3,
        catalog_size=20,
        item_popularity={10: 8, 11: 7, 12: 3, 13: 2, 14: 4, 15: 1},
    )

    assert 0.0 <= metrics["coverage"] <= 1.0
    assert 0.0 <= metrics["diversity"] <= 1.0
    assert 0.0 <= metrics["novelty"] <= 1.0
