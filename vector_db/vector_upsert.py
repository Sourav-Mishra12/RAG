# vector_db/vector_upserter.py

from typing import List
from qdrant_client.models import PointStruct
from vector_db.qdrant_client_init import get_qdrant_client
from app_core.app_logger import get_logger

logger = get_logger("VECTOR_UPSERTER")


def upsert_vectors(
    embeddings,
    texts: List[str],
    collection_name: str,
) -> None:
    client = get_qdrant_client()

    points = [
        PointStruct(
            id=i,
            vector=embeddings[i].tolist(),
            payload={"text": texts[i]},
        )
        for i in range(len(texts))
    ]

    client.upsert(
        collection_name=collection_name,
        points=points,
    )

    logger.info("Upserted %d vectors into %s", len(points), collection_name)
