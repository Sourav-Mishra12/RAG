# document_ingestion/text_chunker.py

from typing import List

from app_core.settings import CHUNK_SIZE, CHUNK_OVERLAP
from app_core.app_logger import get_logger

logger = get_logger("TEXT_CHUNKER")


class TextChunker:
    """
    Splits text into overlapping chunks.
    Single Responsibility: raw text -> list of chunks
    """

    def __init__(
        self,
        chunk_size: int = CHUNK_SIZE,
        chunk_overlap: int = CHUNK_OVERLAP,
    ):
        if chunk_overlap >= chunk_size:
            raise ValueError("chunk_overlap must be smaller than chunk_size")

        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def split_text(self, text: str) -> List[str]:
        """
        Splits input text into overlapping chunks.
        """
        if not text or not text.strip():
            raise ValueError("Input text is empty")

        chunks: List[str] = []
        start = 0
        text_length = len(text)

        while start < text_length:
            end = start + self.chunk_size
            chunk = text[start:end].strip()

            if chunk:
                chunks.append(chunk)

            start = end - self.chunk_overlap

        logger.info("Text split into %d chunks", len(chunks))
        return chunks
