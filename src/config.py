"""Central settings for the RAG project. Everything else imports from here.

Values can be overridden with environment variables (or a .env file at the
project root), so that experimentation can be done without editing code, e.g.:
    CHUNK_SIZE_WORDS=300 python -m src.ingest
"""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

# ---------- Paths ----------
RAW_DIR = ROOT / "data" / "raw"              # put your PDFs / .md / .txt / .html here
URLS_FILE = ROOT / "data" / "urls.txt"       # optional: web pages to download
PROCESSED_DIR = ROOT / "data" / "processed"  # cleaned text, one .txt per document
METADATA_FILE = PROCESSED_DIR / "metadata.jsonl"
INDEX_DIR = ROOT / "index"                   # FAISS index + chunk metadata

# ---------- Phase 1: cleaning ----------
MIN_DOC_WORDS = int(os.getenv("MIN_DOC_WORDS", "100"))  # shorter docs are skipped

# ---------- Phase 2: chunking ----------
# ~0.75 words per token, so 450 words is roughly 600 tokens.
CHUNK_SIZE_WORDS = int(os.getenv("CHUNK_SIZE_WORDS", "450"))
CHUNK_OVERLAP_WORDS = int(os.getenv("CHUNK_OVERLAP_WORDS", "60"))  # ~13% overlap

# ---------- Phase 2: embeddings ----------
# "gemini" = Gemini API (needs GEMINI_API_KEY); "local" = sentence-transformers.
EMBED_BACKEND = os.getenv("EMBED_BACKEND", "gemini")
GEMINI_EMBED_MODEL = os.getenv("GEMINI_EMBED_MODEL", "gemini-embedding-2")
EMBED_DIM = int(os.getenv("EMBED_DIM", "768"))  # Gemini: 768, 1536 or 3072
EMBED_BATCH_SIZE = int(os.getenv("EMBED_BATCH_SIZE", "50"))
LOCAL_EMBED_MODEL = os.getenv("LOCAL_EMBED_MODEL", "sentence-transformers/all-MiniLM-L6-v2")

# ---------- Retrieval ----------
DEFAULT_TOP_K = int(os.getenv("TOP_K", "5"))