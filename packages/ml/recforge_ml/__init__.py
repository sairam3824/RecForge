from .artifacts import ensure_artifact_dirs
from .evaluation import evaluate_holdout
from .explanations import build_explanation
from .hybrid import HybridRanker, HybridWeights
from .preprocess import build_item_corpus, load_seed_frames

try:
    from .collaborative import CollaborativeArtifacts, CollaborativeTrainer
except ModuleNotFoundError:  # pragma: no cover - optional in lightweight test envs
    CollaborativeArtifacts = None
    CollaborativeTrainer = None

try:
    from .content import ContentArtifacts, ContentIndexer
except ModuleNotFoundError:  # pragma: no cover - optional in lightweight test envs
    ContentArtifacts = None
    ContentIndexer = None

try:
    from .faiss_index import FaissService
except ModuleNotFoundError:  # pragma: no cover - optional in lightweight test envs
    FaissService = None

try:
    from .llm_reranker import OpenRouterReranker
except ModuleNotFoundError:  # pragma: no cover - optional in lightweight test envs
    OpenRouterReranker = None

__all__ = [
    "CollaborativeArtifacts",
    "CollaborativeTrainer",
    "ContentArtifacts",
    "ContentIndexer",
    "FaissService",
    "HybridRanker",
    "HybridWeights",
    "OpenRouterReranker",
    "build_explanation",
    "build_item_corpus",
    "ensure_artifact_dirs",
    "evaluate_holdout",
    "load_seed_frames",
]
