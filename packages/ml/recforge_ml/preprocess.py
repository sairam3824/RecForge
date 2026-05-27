from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from .artifacts import DATA_DIR


def load_seed_frames(base_dir: Path | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    seed_dir = (base_dir or DATA_DIR) / "seeds"
    items = pd.read_json(seed_dir / "items.json")
    ratings = pd.read_csv(seed_dir / "ratings.csv")
    return items, ratings


def build_item_corpus(items_df: pd.DataFrame) -> pd.DataFrame:
    items = items_df.copy()
    items["genres"] = items["genres"].apply(lambda x: x if isinstance(x, list) else json.loads(x))
    items["tags"] = items["tags"].apply(lambda x: x if isinstance(x, list) else json.loads(x))
    items["cast"] = items["cast"].apply(lambda x: x if isinstance(x, list) else json.loads(x))
    items["content_text"] = items.apply(
        lambda row: " ".join(
            [
                row["title"],
                row.get("overview", ""),
                " ".join(row["genres"]),
                " ".join(row["tags"]),
                " ".join(row["cast"]),
            ]
        ),
        axis=1,
    )
    return items

