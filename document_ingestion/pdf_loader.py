"""PDF text extraction that preserves page boundaries for citations."""
from pathlib import Path
from typing import List, Tuple

from pypdf import PdfReader


class PDFTextLoader:
    def __init__(self, file_path: str):
        self.file_path = file_path

    def load_pages(self) -> List[Tuple[int, str]]:
        try:
            reader = PdfReader(self.file_path)
        except Exception as exc:
            raise RuntimeError("Could not open this PDF. It may be invalid or encrypted.") from exc
        pages = []
        for number, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""
            text = " ".join(text.replace("\xa0", " ").split())
            if text:
                pages.append((number, text))
        if not pages:
            raise RuntimeError("No readable text found. Scanned PDFs need OCR before ingestion.")
        return pages

    def load_text(self) -> str:
        return "\n".join(text for _, text in self.load_pages())

    @staticmethod
    def filename(file_path: str) -> str:
        return Path(file_path).name
