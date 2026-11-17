"""Hybrid vector + BM25 retrieval combined with reciprocal-rank fusion."""
from typing import Dict, List

from app_core.settings import RETRIEVAL_CANDIDATES, RRF_K, TOP_K_RESULTS
from document_ingestion.embedder_generator import EmbeddingGenerator
from vector_db.collection_manager import COLLECTION_NAME, ensure_collection
from vector_db.lexical_index import search_bm25
from vector_db.qdrant_client_init import get_qdrant_client


class ContextRetriever:
    def __init__(self, collection_name: str = COLLECTION_NAME):
        self.collection_name = collection_name
        self.client = get_qdrant_client()
        self.embedder = EmbeddingGenerator()

    def retrieve(self, query: str, limit: int = TOP_K_RESULTS) -> List[Dict]:
        if not query.strip():
            return []
        ensure_collection(self.collection_name)
        vector = self.embedder.generate([query])[0].tolist()
        points = self.client.query_points(collection_name=self.collection_name, query=vector,
            limit=RETRIEVAL_CANDIDATES, with_payload=True).points
        vector_hits = []
        for point in points:
            payload = point.payload or {}
            if payload.get("text"):
                vector_hits.append({"id": str(point.id), "text": payload["text"],
                    "source": payload.get("source", "Unknown document"), "page": payload.get("page"),
                    "vector_score": float(point.score)})
        lexical_hits = search_bm25(query, RETRIEVAL_CANDIDATES)

        fused: Dict[str, Dict] = {}
        for rank, hit in enumerate(vector_hits, 1):
            hit["rrf_score"] = 1 / (RRF_K + rank)
            hit["retrieval"] = {"vector"}
            fused[hit["id"]] = hit
        for rank, hit in enumerate(lexical_hits, 1):
            key = hit["chunk_id"]
            if key in fused:
                fused[key]["rrf_score"] += 1 / (RRF_K + rank)
                fused[key]["retrieval"].add("BM25")
            else:
                fused[key] = {"id": key, "text": hit["text"], "source": hit["source"],
                    "page": int(hit["page"]), "rrf_score": 1 / (RRF_K + rank),
                    "retrieval": {"BM25"}}
        results = sorted(fused.values(), key=lambda row: row["rrf_score"], reverse=True)[:limit]
        for hit in results:
            hit["retrieval"] = sorted(hit["retrieval"])
        return results
