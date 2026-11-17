from functools import lru_cache
from pathlib import Path

from qdrant_client import QdrantClient

from app_core.settings import QDRANT_PATH


@lru_cache(maxsize=1)
def get_qdrant_client() -> QdrantClient:
    Path(QDRANT_PATH).parent.mkdir(parents=True, exist_ok=True)
    return QdrantClient(path=QDRANT_PATH)
