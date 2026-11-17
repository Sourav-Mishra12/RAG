"""Coordinates PDF extraction, chunking, embeddings, and both indexes."""
import io
import uuid
from typing import Dict

from pypdf import PdfReader
from qdrant_client.models import FieldCondition, Filter, MatchValue

from document_ingestion.embedder_generator import EmbeddingGenerator
from document_ingestion.text_chunker import TextChunker
from vector_db.collection_manager import COLLECTION_NAME, ensure_collection
from vector_db.lexical_index import replace_source
from vector_db.qdrant_client_init import get_qdrant_client
from vector_db.vector_upsert import upsert_vectors


def ingest_pdf(filename: str, content: bytes) -> Dict:
    if not filename.lower().endswith(".pdf"):
        raise ValueError("Only PDF documents are supported")
    try:
        reader = PdfReader(io.BytesIO(content))
        pages = []
        for n, page in enumerate(reader.pages, 1):
            text = page.extract_text() or ""
            text = " ".join(text.replace("\xa0", " ").split())
            if text:
                pages.append((n, text))
    except Exception as exc:
        raise ValueError("Could not read the PDF. It may be invalid or encrypted.") from exc
    if not pages:
        raise ValueError("No readable text found. Scanned PDFs need OCR before ingestion.")

    # Filename is the replacement key and is also shown in citations.
    source = filename.replace("\\", "/").split("/")[-1][:200]
    raw_chunks = TextChunker().split_pages(pages)
    records = [{"id": str(uuid.uuid4()), "text": chunk["text"], "source": source,
                "page": chunk["page"]} for chunk in raw_chunks]
    embeddings = EmbeddingGenerator().generate([record["text"] for record in records])

    ensure_collection(COLLECTION_NAME)
    client = get_qdrant_client()
    client.delete(collection_name=COLLECTION_NAME,
                  points_selector=Filter(must=[FieldCondition(key="source", match=MatchValue(value=source))]),
                  wait=True)
    upsert_vectors(embeddings, records, COLLECTION_NAME)
    replace_source(source, records)
    return {"filename": source, "pages": len(pages), "chunks": len(records)}


def remove_pdf(source: str) -> None:
    ensure_collection(COLLECTION_NAME)
    get_qdrant_client().delete(collection_name=COLLECTION_NAME,
        points_selector=Filter(must=[FieldCondition(key="source", match=MatchValue(value=source))]), wait=True)
    from vector_db.lexical_index import delete_source
    delete_source(source)
