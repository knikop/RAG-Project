"""Phase 2 — Similarity search over the FAISS index.

In code (later used by the RAG pipeline and the API):
    from src.retriever import Retriever
    retriever = Retriever()                       # load once
    hits = retriever.search("your question", k=5)

From the command line, for manual testing:
    python -m src.retriever "your question" -k 5
    python -m src.retriever                       # interactive mode
    python -m src.retriever --queries data/test_queries.txt --out search_check.md
"""
import argparse
import json

import faiss

from src.config import DEFAULT_TOP_K, INDEX_DIR
from src.embeddings import get_embedder


class Retriever:
    def __init__(self, index_dir=INDEX_DIR, embedder=None):
        self.index = faiss.read_index(str(index_dir / "faiss.index"))
        self.chunks = [json.loads(l) for l in
                       (index_dir / "chunks.jsonl").read_text(encoding="utf-8").splitlines() if l]
        self.info = json.loads((index_dir / "index_info.json").read_text())
        self.embedder = embedder or get_embedder()
        if self.embedder.name != self.info["embedder"]:
            raise RuntimeError(
                f"Index was built with {self.info['embedder']} but the current embedder is "
                f"{self.embedder.name}. Re-run `python -m src.ingest` or fix your settings.")
        assert self.index.ntotal == len(self.chunks), "index and chunks.jsonl are out of sync"

    def search(self, query: str, k: int = DEFAULT_TOP_K, unique_docs: bool = False) -> list[dict]:
        """Return the top-k chunks most similar to `query`, best first.

        unique_docs=True keeps only the best chunk per document, so the k results
        come from k different documents (useful for document-level hit rate).
        """
        q = self.embedder.embed_query(query).reshape(1, -1)
        fetch = min(self.index.ntotal, k * 5 if unique_docs else k)
        scores, ids = self.index.search(q, fetch)
        results, seen = [], set()
        for score, idx in zip(scores[0], ids[0]):
            if idx < 0:
                continue
            chunk = self.chunks[idx]
            if unique_docs and chunk["doc_id"] in seen:
                continue
            seen.add(chunk["doc_id"])
            results.append({"rank": len(results) + 1, "score": round(float(score), 4), **chunk})
            if len(results) == k:
                break
        return results


def format_hits(query: str, hits: list[dict], preview: int = 300) -> str:
    lines = [f"\n## Q: {query}\n"]
    for h in hits:
        snippet = " ".join(h["text"].split())[:preview]
        lines.append(f"{h['rank']}. **{h['title']}**  (score {h['score']:.3f}, {h['chunk_id']})\n"
                     f"   {snippet}…\n")
    return "\n".join(lines)

