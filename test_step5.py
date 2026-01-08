from document_ingestion.pdf_loader import PDFTextLoader
from document_ingestion.text_chunker import TextChunker
from document_ingestion.embedder_generator import EmbeddingGenerator
from vector_db.collection_manager import recreate_collection
from vector_db.vector_upsert import upsert_vectors

pdf_path = "data_store/raw_docs/employee_handbook.pdf"

# Load & chunk
text = PDFTextLoader(pdf_path).load_text()
chunks = TextChunker().split_text(text)

# Embed
embedder = EmbeddingGenerator()
embeddings = embedder.generate(chunks)

# Vector DB
recreate_collection()
upsert_vectors(embeddings, chunks)

print("STEP 5 completed successfully ✅")
