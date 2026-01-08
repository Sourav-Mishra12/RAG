# document_ingestion/pdf_text_loader.py

from typing import List
from pypdf import PdfReader

from app_core.app_logger import get_logger

logger = get_logger("PDF_LOADER")


class PDFTextLoader:
    """
    Responsible for loading and extracting text from PDF files.
    Single Responsibility: PDF -> raw text
    """

    def __init__(self, file_path: str):
        self.file_path = file_path

    def load_text(self) -> str:
        """
        Extracts text from all pages of the PDF.
        Returns combined clean text.
        """
        try:
            reader = PdfReader(self.file_path)
        except Exception as exc:
            logger.error("Failed to open PDF: %s", exc)
            raise RuntimeError("Invalid or corrupted PDF file")

        extracted_pages: List[str] = []

        for page_number, page in enumerate(reader.pages):
            try:
                text = page.extract_text()
                if text:
                    cleaned_text = self._clean_text(text)
                    extracted_pages.append(cleaned_text)
                else:
                    logger.warning(
                        "Empty text on page %d of %s",
                        page_number,
                        self.file_path,
                    )
            except Exception as exc:
                logger.warning(
                    "Failed to extract page %d: %s",
                    page_number,
                    exc,
                )

        if not extracted_pages:
            raise RuntimeError("No readable text found in PDF")

        full_text = "\n".join(extracted_pages)
        logger.info("Successfully extracted text from PDF")
        return full_text

    @staticmethod
    def _clean_text(text: str) -> str:
        """
        Basic cleaning:
        - Remove extra spaces
        - Normalize newlines
        """
        text = text.replace("\xa0", " ")
        text = " ".join(text.split())
        return text
