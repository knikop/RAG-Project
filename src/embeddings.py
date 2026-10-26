"""Phase 2 — Embedding models.

Two interchangeable backends with the same interface:

    embedder = get_embedder()
    doc_vecs = embedder.embed_documents(texts, titles)   # (n, dim) float32, L2-normalized
    q_vec    = embedder.embed_query("my question")       # (dim,)  float32, L2-normalized

Vectors are always normalized, so inner product == cosine similarity.
"""
import time

import numpy as np

from src.config import (EMBED_BACKEND, EMBED_BATCH_SIZE, EMBED_DIM, GEMINI_EMBED_MODEL,
                        LOCAL_EMBED_MODEL)


def _normalize(x: np.ndarray) -> np.ndarray:
    x = np.asarray(x, dtype="float32")
    norms = np.linalg.norm(x, axis=-1, keepdims=True)
    return x / np.clip(norms, 1e-12, None)

