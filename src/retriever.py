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
