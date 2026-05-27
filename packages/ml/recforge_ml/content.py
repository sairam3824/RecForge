from __future__ import annotations

import pickle
from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

from .artifacts import artifact_path
from .preprocess import build_item_corpus


@dataclass
class ContentArtifacts:
    vectorizer_path: str
    embeddings_path: str
    item_ids_path: str


class ContentIndexer:
    def __init__(self) -> None:
        self.vectorizer_path = str(artifact_path("tfidf_vectorizer.pkl"))
        self.embeddings_path = str(artifact_path("content_embeddings.npy"))
        self.item_ids_path = str(artifact_path("content_item_ids.npy"))

    def fit(self, items_df: pd.DataFrame) -> tuple[ContentArtifacts, np.ndarray]:
        items = build_item_corpus(items_df)
        vectorizer = TfidfVectorizer(max_features=4096, ngram_range=(1, 2), stop_words="english")
        embeddings = vectorizer.fit_transform(items["content_text"]).astype(np.float32).toarray()
        norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
        embeddings = embeddings / np.clip(norms, 1e-9, None)

        with open(self.vectorizer_path, "wb") as handle:
            pickle.dump(vectorizer, handle)
        np.save(self.embeddings_path, embeddings)
        np.save(self.item_ids_path, items["id"].to_numpy(dtype=np.int64))

        return (
            ContentArtifacts(
                vectorizer_path=self.vectorizer_path,
                embeddings_path=self.embeddings_path,
                item_ids_path=self.item_ids_path,
            ),
            embeddings,
        )

    def load(self) -> tuple[TfidfVectorizer | None, np.ndarray | None, np.ndarray | None]:
        try:
            with open(self.vectorizer_path, "rb") as handle:
                vectorizer = pickle.load(handle)
            embeddings = np.load(self.embeddings_path)
            item_ids = np.load(self.item_ids_path)
            return vectorizer, embeddings, item_ids
        except FileNotFoundError:
            return None, None, None

