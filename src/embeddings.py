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


class GeminiEmbedder:
    """Gemini API embeddings. Reads GEMINI_API_KEY from the environment.

    gemini-embedding-2 takes the task as a text prefix (no task_type field);
    gemini-embedding-001 uses task_type. Both are handled here.
    """

    def __init__(self, model: str = GEMINI_EMBED_MODEL, dim: int = EMBED_DIM):
        from google import genai
        from google.genai import types
        self.client, self.types = genai.Client(), types
        self.model, self.dim = model, dim
        self.name = f"gemini:{model}:{dim}"
        self.v2 = "embedding-2" in model

    def _call(self, texts: list[str], task_type: str | None) -> list[list[float]]:
        t = self.types
        if self.v2:
            # Wrap each text in its own Content so we get one embedding per text
            # (a plain list of strings would be aggregated into ONE embedding).
            contents = [t.Content(parts=[t.Part.from_text(text=s)]) for s in texts]
            config = t.EmbedContentConfig(output_dimensionality=self.dim)
        else:
            contents = texts
            config = t.EmbedContentConfig(output_dimensionality=self.dim, task_type=task_type)
        for attempt in range(6):  # retry with backoff on rate limits / transient errors
            try:
                res = self.client.models.embed_content(model=self.model, contents=contents,
                                                       config=config)
                vecs = [e.values for e in res.embeddings]
                if len(vecs) != len(texts):
                    raise RuntimeError(f"expected {len(texts)} embeddings, got {len(vecs)}")
                return vecs
            except Exception as e:
                msg = str(e)
                if attempt == 5 or not any(c in msg for c in ("429", "500", "503", "RESOURCE_EXHAUSTED")):
                    raise
                wait = 2 ** attempt * 5
                print(f"    rate limited / server error, retrying in {wait}s …")
                time.sleep(wait)

    def embed_documents(self, texts: list[str], titles: list[str] | None = None) -> np.ndarray:
        titles = titles or ["none"] * len(texts)
        if self.v2:
            texts = [f"title: {ti or 'none'} | text: {tx}" for tx, ti in zip(texts, titles)]
        out = []
        for i in range(0, len(texts), EMBED_BATCH_SIZE):
            out.extend(self._call(texts[i:i + EMBED_BATCH_SIZE], "RETRIEVAL_DOCUMENT"))
            print(f"    embedded {min(i + EMBED_BATCH_SIZE, len(texts))}/{len(texts)}")
        return _normalize(out)

    def embed_query(self, query: str) -> np.ndarray:
        if self.v2:
            query = f"task: question answering | query: {query}"
        return _normalize(self._call([query], "QUESTION_ANSWERING"))[0]


class LocalEmbedder:
    """sentence-transformers model running on your own CPU. Free, no API key.
    Requires: pip install sentence-transformers"""

    def __init__(self, model: str = LOCAL_EMBED_MODEL):
        from sentence_transformers import SentenceTransformer
        self.model = SentenceTransformer(model)
        self.name = f"local:{model}"

    def embed_documents(self, texts: list[str], titles: list[str] | None = None) -> np.ndarray:
        return _normalize(self.model.encode(texts, batch_size=32, show_progress_bar=True))

    def embed_query(self, query: str) -> np.ndarray:
        return _normalize(self.model.encode([query]))[0]


def get_embedder(backend: str = EMBED_BACKEND):
    if backend == "gemini":
        return GeminiEmbedder()
    if backend == "local":
        return LocalEmbedder()
    raise ValueError(f"Unknown EMBED_BACKEND '{backend}' (use 'gemini' or 'local')")
