from app_core.settings import EMBEDDING_MODEL_NAME, CHUNK_SIZE
from app_core.app_logger import get_logger

logger = get_logger("STEP1_TEST")

logger.info("Embedding model: %s", EMBEDDING_MODEL_NAME)
logger.info("Chunk size: %s", CHUNK_SIZE)

print("STEP 1 working fine ✅")
