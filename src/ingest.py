"""Phase 2 — Chunk, embed and index the cleaned documents.

Reads data/processed/ (output of src.collect) and writes:

    index/faiss.index     the vector index (cosine similarity via inner product)
    index/chunks.jsonl    one line per chunk: text + doc_id/title/source; line i = vector i
    index/index_info.json which embedding model built the index + settings

    python -m src.ingest              # full build (calls the embedding API)
    python -m src.ingest --dry-run    # only chunk and print stats — free, use to tune sizes
"""
import argparse
import json
import re
import statistics
from datetime import datetime, timezone

import faiss

from src.config import (CHUNK_OVERLAP_WORDS, CHUNK_SIZE_WORDS, INDEX_DIR, METADATA_FILE,
                        PROCESSED_DIR)
from src.embeddings import get_embedder


def split_into_units(text: str, max_words: int) -> list[str]:
    """Split into paragraphs; break any paragraph longer than max_words into sentences."""
    units = []
    for para in re.split(r"\n\s*\n", text):
        para = para.strip()
        if not para:
            continue
        if len(para.split()) <= max_words:
            units.append(para)
            continue
        for sent in re.split(r"(?<=[.!?])\s+", para):
            words = sent.split()
            # A single giant "sentence" (e.g. a table) gets hard-split by words.
            for i in range(0, len(words), max_words):
                units.append(" ".join(words[i:i + max_words]))
    return units
