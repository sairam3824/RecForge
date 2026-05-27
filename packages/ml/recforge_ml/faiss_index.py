from __future__ import annotations

from dataclasses import dataclass

import faiss
import numpy as np

from .artifacts import artifact_path


@dataclass
class FaissArtifacts:
    index_path: str
    item_ids_path: str


class FaissService:
    def __init__(self) -> None:
        self.index_path = str(artifact_path("content.faiss"))
        self.item_ids_path = str(artifact_path("faiss_item_ids.npy"))

    def build(self, embeddings: np.ndarray, item_ids: np.ndarray) -> FaissArtifacts:
        index = faiss.IndexFlatIP(embeddings.shape[1])
        index.add(embeddings.astype(np.float32))
        faiss.write_index(index, self.index_path)
        np.save(self.item_ids_path, item_ids.astype(np.int64))
        return FaissArtifacts(index_path=self.index_path, item_ids_path=self.item_ids_path)

    def load(self) -> tuple[faiss.Index | None, np.ndarray | None]:
        try:
            index = faiss.read_index(self.index_path)
            item_ids = np.load(self.item_ids_path)
            return index, item_ids
        except RuntimeError:
            return None, None
        except FileNotFoundError:
            return None, None

    def search(self, query_embedding: np.ndarray, top_k: int = 10) -> list[tuple[int, float]]:
        index, item_ids = self.load()
        if index is None or item_ids is None:
            return []
        scores, indices = index.search(query_embedding.astype(np.float32), top_k)
        results: list[tuple[int, float]] = []
        for idx, score in zip(indices[0], scores[0]):
            if idx < 0 or idx >= len(item_ids):
                continue
            results.append((int(item_ids[idx]), float(score)))
        return results

