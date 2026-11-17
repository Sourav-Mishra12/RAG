from qdrant_client.models import Distance, VectorParams

from document_ingestion.embedder_generator import embedding_dimension
from vector_db.qdrant_client_init import get_qdrant_client

COLLECTION_NAME = "business_document_chunks"


def ensure_collection(collection_name: str = COLLECTION_NAME) -> None:
    client = get_qdrant_client()
    if not client.collection_exists(collection_name):
        client.create_collection(collection_name, vectors_config=VectorParams(size=embedding_dimension(), distance=Distance.COSINE))


def recreate_collection(collection_name: str) -> None:
    client = get_qdrant_client()
    if client.collection_exists(collection_name):
        client.delete_collection(collection_name)
    client.create_collection(collection_name, vectors_config=VectorParams(size=embedding_dimension(), distance=Distance.COSINE))
