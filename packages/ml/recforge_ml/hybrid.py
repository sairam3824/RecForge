from __future__ import annotations

from dataclasses import asdict, dataclass

import torch
from torch import nn


@dataclass
class HybridWeights:
    collaborative: float = 0.42
    content: float = 0.28
    popularity: float = 0.12
    recency: float = 0.06
    genre_overlap: float = 0.06
    novelty: float = 0.06

    def as_list(self) -> list[float]:
        return list(asdict(self).values())


class _LinearRanker(nn.Module):
    def __init__(self, weights: HybridWeights) -> None:
        super().__init__()
        self.linear = nn.Linear(6, 1, bias=False)
        weight_tensor = torch.tensor([weights.as_list()], dtype=torch.float32)
        with torch.no_grad():
            self.linear.weight.copy_(weight_tensor)

    def forward(self, features: torch.Tensor) -> torch.Tensor:
        return self.linear(features).squeeze(-1)


class HybridRanker:
    def __init__(self, weights: HybridWeights | None = None) -> None:
        self.weights = weights or HybridWeights()
        self.model = _LinearRanker(self.weights)
        self.model.eval()

    def score(self, candidates: list[dict]) -> list[dict]:
        if not candidates:
            return []
        feature_rows = [
            [
                float(c.get("collaborative_score", 0.0)),
                float(c.get("content_score", 0.0)),
                float(c.get("popularity_score", 0.0)),
                float(c.get("recency_score", 0.0)),
                float(c.get("genre_overlap_score", 0.0)),
                float(c.get("novelty_score", 0.0)),
            ]
            for c in candidates
        ]
        features = torch.tensor(feature_rows, dtype=torch.float32)
        with torch.no_grad():
            scores = self.model(features).tolist()
        ranked = []
        for candidate, score in zip(candidates, scores):
            updated = dict(candidate)
            updated["hybrid_score"] = float(score)
            ranked.append(updated)
        return sorted(ranked, key=lambda row: row["hybrid_score"], reverse=True)

