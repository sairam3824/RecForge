from __future__ import annotations

import os
from pathlib import Path


def _resolve_repo_root() -> Path:
    configured_root = os.getenv("RECFORGE_REPO_ROOT")
    if configured_root:
        return Path(configured_root).resolve()

    workspace_root = Path("/workspace")
    if (workspace_root / "data").exists():
        return workspace_root

    return Path(__file__).resolve().parents[3]


REPO_ROOT = _resolve_repo_root()
DATA_DIR = REPO_ROOT / "data"
PROCESSED_DIR = DATA_DIR / "processed"
ARTIFACTS_DIR = PROCESSED_DIR / "artifacts"


def ensure_artifact_dirs() -> Path:
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    return ARTIFACTS_DIR


def artifact_path(name: str) -> Path:
    ensure_artifact_dirs()
    return ARTIFACTS_DIR / name
