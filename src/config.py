"""Central settings for the RAG project. Everything else imports from here.

Values can be overridden with environment variables (or a .env file at the
project root), so you can experiment without editing code, e.g.:
    CHUNK_SIZE_WORDS=300 python -m src.ingest
"""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

# ---------- Paths ----------
RAW_DIR = ROOT / "data" / "raw"              # puts PDFs / .md / .txt / .html here
URLS_FILE = ROOT / "data" / "urls.txt"       # optional: web pages to download
PROCESSED_DIR = ROOT / "data" / "processed"  # cleaned text, one .txt per document
METADATA_FILE = PROCESSED_DIR / "metadata.jsonl"
# FAISS index + chunk metadata. Override to keep several indexes side by side
# for experiments, e.g. INDEX_DIR=index_300 for a 300-word-chunk build.
INDEX_DIR = Path(os.getenv("INDEX_DIR", str(ROOT / "index")))
if not INDEX_DIR.is_absolute():
    INDEX_DIR = ROOT / INDEX_DIR
EVAL_DIR = ROOT / "eval"                     # test set + evaluation results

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

# ---------- Phase 3: generation ----------
# Check https://ai.google.dev/gemini-api/docs/models if a model gets retired.
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")   # cheap + fast
TEMPERATURE = float(os.getenv("TEMPERATURE", "0.2"))  # low = sticks closer to the context
MAX_OUTPUT_TOKENS = int(os.getenv("MAX_OUTPUT_TOKENS", "1024"))

# ---------- Phase 4: API ----------
PORT = int(os.getenv("PORT", "8080"))  # Cloud Run sets PORT automatically

# ---------- Phase 6: GCP ----------
# When GCS_BUCKET is set, the API downloads the index from gs://<bucket>/<prefix>/
# at startup (that's how the Cloud Run container gets it). Leave unset locally.
GCS_BUCKET = os.getenv("GCS_BUCKET", "").removeprefix("gs://").strip("/")
GCS_INDEX_PREFIX = os.getenv("GCS_INDEX_PREFIX", "index").strip("/")
ON_CLOUD_RUN = bool(os.getenv("K_SERVICE"))  # Cloud Run sets K_SERVICE in every container

# ---------- Phase 5: evaluation ----------
JUDGE_MODEL = os.getenv("JUDGE_MODEL", "gemini-3.8-flash")  # stronger model grades answers
LANGFUSE_DATASET = os.getenv("LANGFUSE_DATASET", "rag-test-set")
