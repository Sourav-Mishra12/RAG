from document_ingestion.pdf_loader import PDFTextLoader

pdf_path = "data_store/raw_docs/employee_handbook.pdf"

loader = PDFTextLoader(pdf_path)
text = loader.load_text()

print("Text length:", len(text))
print(text[:500])  # preview
