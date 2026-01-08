# vector_db/collection_manager.py

from qdrant_client.models import VectorParams, Distance
from vector_db.qdrant_client_init import get_qdrant_client
from app_core.settings import EMBEDDING_DIMENSION
from app_core.app_logger import get_logger

logger = get_logger("COLLECTION_MANAGER")


def recreate_collection(collection_name: str) -> None:
    client = get_qdrant_client()

    try:
        client.get_collection(collection_name)
        client.delete_collection(collection_name)
        logger.info("Deleted collection: %s", collection_name)
    except ValueError:
        logger.info("Collection not found, creating new: %s", collection_name)

    client.create_collection(
        collection_name=collection_name,
        vectors_config=VectorParams(
            size=EMBEDDING_DIMENSION,
            distance=Distance.COSINE,
        ),
    )

    logger.info("Created collection: %s", collection_name)
