# document_ingestion/embedding_generator.py

from typing import List
import numpy as np
from sentence_transformers import SentenceTransformer

from app_core.settings import EMBEDDING_MODEL_NAME
from app_core.app_logger import get_logger

logger = get_logger("EMBEDDINGS")


class EmbeddingGenerator:
    """
    Generates vector embeddings from text chunks.
    Single Responsibility: text chunks -> embeddings
    """

    def __init__(self):
        logger.info("Loading embedding model: %s", EMBEDDING_MODEL_NAME)
        self.model = SentenceTransformer(EMBEDDING_MODEL_NAME)

    def generate(self, texts: List[str]) -> np.ndarray:
        """
        Generates embeddings for a list of text chunks.
        """
        if not texts:
            raise ValueError("No text chunks provided for embedding")

        embeddings = self.model.encode(
            texts,
            show_progress_bar=False,
            convert_to_numpy=True,
            normalize_embeddings=True,
        )

        logger.info("Generated embeddings for %d chunks", len(texts))
        return embeddings
