from document_ingestion.pdf_loader import PDFTextLoader
from document_ingestion.text_chunker import TextChunker

pdf_path = "data_store/raw_docs/employee_handbook.pdf"

# Load text
loader = PDFTextLoader(pdf_path)
text = loader.load_text()

# Chunk text
chunker = TextChunker()
chunks = chunker.split_text(text)

print("Total chunks:", len(chunks))
print("\n--- First chunk ---\n")
print(chunks[0])
