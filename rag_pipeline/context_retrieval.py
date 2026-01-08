# rag_pipeline/context_retrieval.py

from typing import List
from vector_db.qdrant_client_init import get_qdrant_client
from document_ingestion.embedder_generator import EmbeddingGenerator
from app_core.settings import TOP_K_RESULTS
from app_core.app_logger import get_logger

logger = get_logger("RETRIEVER")


class ContextRetriever:
    def __init__(self, collection_name: str):
        self.collection_name = collection_name
        self.client = get_qdrant_client()
        self.embedder = EmbeddingGenerator()

    def retrieve(self, query: str) -> List[str]:
        query_vector = self.embedder.generate([query])[0]

        results = self.client.search(
            collection_name=self.collection_name,
            query_vector=query_vector.tolist(),
            limit=TOP_K_RESULTS,
        )

        return [
            hit.payload["text"]
            for hit in results
            if hit.payload and "text" in hit.payload
        ]
