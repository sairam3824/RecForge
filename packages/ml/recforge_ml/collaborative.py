from __future__ import annotations

import pickle
from dataclasses import dataclass

import pandas as pd
from surprise import Dataset, Reader, SVD

from .artifacts import artifact_path


@dataclass
class CollaborativeArtifacts:
    model_path: str
    metrics: dict[str, float]


class CollaborativeTrainer:
    def __init__(self, model_path: str | None = None) -> None:
        self.model_path = model_path or str(artifact_path("collaborative.pkl"))

    def train(self, ratings_df: pd.DataFrame) -> CollaborativeArtifacts:
        reader = Reader(rating_scale=(0.5, 5.0))
        dataset = Dataset.load_from_df(ratings_df[["user_id", "item_id", "rating"]], reader)
        trainset = dataset.build_full_trainset()
        algo = SVD(n_factors=40, n_epochs=30, reg_all=0.02, lr_all=0.005, random_state=42)
        algo.fit(trainset)
        with open(self.model_path, "wb") as handle:
            pickle.dump(algo, handle)
        return CollaborativeArtifacts(model_path=self.model_path, metrics={"n_ratings": float(len(ratings_df))})

    def load(self) -> SVD | None:
        try:
            with open(self.model_path, "rb") as handle:
                return pickle.load(handle)
        except FileNotFoundError:
            return None

    def score_candidates(self, user_id: int, item_ids: list[int]) -> dict[int, float]:
        model = self.load()
        if model is None:
            return {item_id: 0.0 for item_id in item_ids}
        return {item_id: float(model.predict(str(user_id), str(item_id)).est) for item_id in item_ids}

