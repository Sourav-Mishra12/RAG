"""Application configuration, loaded from environment variables."""
import os
from pathlib import Path
from dotenv import load_dotenv

PROJECT_NAME = "Papertrail — Business AI Workspace"
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")
DATA_DIR = Path(os.getenv("RAG_DATA_DIR", BASE_DIR / "data_store" / "rag"))
DATASET_DIR = BASE_DIR / "data_store" / "datasets"
QDRANT_PATH = str(DATA_DIR / "qdrant")
LEXICAL_DB_PATH = str(DATA_DIR / "lexical.sqlite3")
USAGE_DB_PATH = str(DATA_DIR / "usage.sqlite3")
FRONTEND_DIR = BASE_DIR / "frontend"

EMBEDDING_MODEL_NAME = os.getenv("EMBEDDING_MODEL_NAME", "all-MiniLM-L6-v2")
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "1000"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "160"))
TOP_K_RESULTS = int(os.getenv("TOP_K_RESULTS", "6"))
RETRIEVAL_CANDIDATES = int(os.getenv("RETRIEVAL_CANDIDATES", "20"))
RRF_K = 60

GROQ_BASE_URL = "https://api.groq.com/openai/v1"
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
LLM_TIMEOUT_SECONDS = float(os.getenv("LLM_TIMEOUT_SECONDS", "180"))
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "40"))
MAX_DATASET_MB = int(os.getenv("MAX_DATASET_MB", "20"))
