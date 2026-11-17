"""Cached sentence-transformer embedding model."""
from functools import lru_cache
from typing import List

import numpy as np
from sentence_transformers import SentenceTransformer

from app_core.settings import EMBEDDING_MODEL_NAME


@lru_cache(maxsize=1)
def _model() -> SentenceTransformer:
    return SentenceTransformer(EMBEDDING_MODEL_NAME)


def embedding_dimension() -> int:
    return int(_model().get_sentence_embedding_dimension())


class EmbeddingGenerator:
    def __init__(self):
        self.model = _model()

    def generate(self, texts: List[str]) -> np.ndarray:
        if not texts:
            raise ValueError("No text provided for embedding")
        return self.model.encode(texts, show_progress_bar=False, convert_to_numpy=True, normalize_embeddings=True)
