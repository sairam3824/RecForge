from __future__ import annotations

import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
ML_PACKAGE = ROOT / "packages" / "ml"

for candidate in (ROOT, ML_PACKAGE):
    candidate_str = str(candidate)
    if candidate_str not in sys.path:
        sys.path.insert(0, candidate_str)

