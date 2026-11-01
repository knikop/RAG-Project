"""Phase 3 — Retrieval-Augmented Generation pipeline.

    question → embed → FAISS top-k → build prompt → Gemini → answer + sources

The prompt keeps the three parts the assignment asks for clearly separated:
  1. SYSTEM INSTRUCTIONS  → sent as Gemini's `system_instruction`
  2. RETRIEVED CONTEXT    → numbered chunks inside the user message
  3. USER QUERY           → the question, after the context

Every call is traced in Langfuse (when keys are set) as:
    rag-query                (root span: question in, answer + sources out)
    ├── retrieval            (retriever: top-k chunks, scores, doc ids)
    │   ├── query-embedding  (embedding model call)
    │   └── vector-search    (FAISS lookup)
    └── gemini-generation    (generation: full prompt, answer, model, token usage)

Usage in code:
    from src.rag import RAGPipeline
    rag = RAGPipeline()                    # loads the index once
    result = rag.answer("your question")   # dict: answer, sources, latency_ms, ...

From the command line:
    python -m src.rag "your question" -k 5
    python -m src.rag                      # interactive
"""
import argparse
import re
import time

from src.config import DEFAULT_TOP_K, GEMINI_MODEL, MAX_OUTPUT_TOKENS, TEMPERATURE
from src.retriever import Retriever
from src.tracing import (current_trace_id, flush, observation, observe, propagate_attributes,
                         trace_url, update_generation, update_span)
