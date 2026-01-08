from document_ingestion.pdf_loader import PDFTextLoader
from document_ingestion.text_chunker import TextChunker
from document_ingestion.embedder_generator import EmbeddingGenerator

pdf_path = "data_store/raw_docs/employee_handbook.pdf"

# Step 1: Load
text = PDFTextLoader(pdf_path).load_text()

# Step 2: Chunk
chunks = TextChunker().split_text(text)

# Step 3: Embed
embedder = EmbeddingGenerator()
vectors = embedder.generate(chunks)

print("Chunks:", len(chunks))
print("Embeddings shape:", vectors.shape)
print("Sample vector length:", len(vectors[0]))
