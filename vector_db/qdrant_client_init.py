# vector_db/qdrant_client_init.py

from qdrant_client import QdrantClient
from app_core.settings import QDRANT_PATH
from app_core.app_logger import get_logger

logger = get_logger("QDRANT_CLIENT")


def get_qdrant_client() -> QdrantClient:
    logger.info("Using local Qdrant at path: %s", QDRANT_PATH)
    return QdrantClient(path=QDRANT_PATH)
