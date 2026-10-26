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


def chunk_text(text: str, size: int = CHUNK_SIZE_WORDS,
               overlap: int = CHUNK_OVERLAP_WORDS) -> list[str]:
    """Greedily pack paragraphs into ~`size`-word chunks. Each new chunk starts
    with the last `overlap` words of the previous one so ideas that straddle a
    boundary still appear whole in at least one chunk."""
    chunks, current, current_len = [], [], 0
    for unit in split_into_units(text, max(size - overlap, 1)):  # leaves room for the overlap
        n = len(unit.split())
        if current and current_len + n > size:
            chunks.append("\n\n".join(current))
            tail = " ".join(chunks[-1].split()[-overlap:]) if overlap else ""
            current, current_len = ([tail], len(tail.split())) if tail else ([], 0)
        current.append(unit)
        current_len += n
    if current:
        last = "\n\n".join(current)
        # Avoid a tiny final chunk that is mostly overlap: merge it backwards.
        if chunks and len(last.split()) < overlap * 2:
            chunks[-1] += "\n\n" + " ".join(last.split()[overlap:])
        else:
            chunks.append(last)
    return chunks


def build_chunks() -> list[dict]:
    docs = [json.loads(l) for l in METADATA_FILE.read_text(encoding="utf-8").splitlines() if l]
    records = []
    for doc in docs:
        text = (PROCESSED_DIR / f"{doc['doc_id']}.txt").read_text(encoding="utf-8")
        for i, chunk in enumerate(chunk_text(text)):
            records.append({
                "chunk_id": f"{doc['doc_id']}::{i:03d}",
                "doc_id": doc["doc_id"], "title": doc["title"], "source": doc["source"],
                "date": doc.get("date"), "chunk_index": i,
                "n_words": len(chunk.split()), "text": chunk,
            })
    return records
