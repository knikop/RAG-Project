"""Langfuse helpers shared by the RAG pipeline, API and evaluation.

Langfuse reads its settings from the environment (.env):
    LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY, LANGFUSE_BASE_URL

If the keys are missing, tracing is switched off and everything here becomes a
no-op, so the app still runs (handy for a quick local test). Other files import
`observe` and `propagate_attributes` from here instead of from langfuse.
"""
import contextlib
import os

import src.config  # noqa: F401  (loads .env before Langfuse reads the environment)

