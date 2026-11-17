from typing import Dict, List
from qdrant_client.models import PointStruct

from vector_db.collection_manager import COLLECTION_NAME, ensure_collection
from vector_db.qdrant_client_init import get_qdrant_client


def upsert_vectors(embeddings, records: List[Dict], collection_name: str = COLLECTION_NAME) -> None:
    if len(embeddings) != len(records):
        raise ValueError("Embedding and chunk counts must match")
    ensure_collection(collection_name)
    points = [PointStruct(id=row["id"], vector=embeddings[i].tolist(), payload={"text": row["text"], "source": row["source"], "page": row["page"]}) for i, row in enumerate(records)]
    if points:
        get_qdrant_client().upsert(collection_name=collection_name, points=points, wait=True)
