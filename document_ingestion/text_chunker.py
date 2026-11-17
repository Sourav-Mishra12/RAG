"""Sentence-aware character chunking with source page metadata."""
import re
from typing import Dict, List

from app_core.settings import CHUNK_OVERLAP, CHUNK_SIZE


class TextChunker:
    def __init__(self, chunk_size: int = CHUNK_SIZE, chunk_overlap: int = CHUNK_OVERLAP):
        if chunk_size < 100 or chunk_overlap < 0 or chunk_overlap >= chunk_size:
            raise ValueError("Require chunk_size >= 100 and 0 <= chunk_overlap < chunk_size")
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def split_text(self, text: str) -> List[str]:
        if not text or not text.strip():
            raise ValueError("Input text is empty")
        return [part["text"] for part in self.split_pages([(1, text)])]

    def split_pages(self, pages) -> List[Dict]:
        chunks = []
        for page_number, text in pages:
            text = " ".join(text.split())
            start = 0
            while start < len(text):
                end = min(start + self.chunk_size, len(text))
                if end < len(text):
                    boundary = max(text.rfind(". ", start, end), text.rfind("? ", start, end), text.rfind("! ", start, end))
                    if boundary > start + self.chunk_size // 2:
                        end = boundary + 1
                fragment = text[start:end].strip()
                if fragment:
                    chunks.append({"text": fragment, "page": int(page_number)})
                if end >= len(text):
                    break
                start = max(start + 1, end - self.chunk_overlap)
        if not chunks:
            raise ValueError("Input contains no text to chunk")
        return chunks
