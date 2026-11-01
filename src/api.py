"""Phase 4 — REST API (FastAPI).

Endpoints
    GET  /health     liveness check + index/model info (used by Cloud Run and graders)
    POST /query      {"question": "...", "top_k": 5}  → answer, sources, latency, trace_id
    POST /feedback   {"trace_id": "...", "helpful": true}  → stored as a Langfuse score
    GET  /docs       interactive Swagger UI (generated automatically by FastAPI)

Run locally from the project root:
    uvicorn src.api:app --reload --port 8080
then open http://localhost:8080/docs
"""
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field

from src.config import DEFAULT_TOP_K, PORT
from src.tracing import ENABLED as LANGFUSE_ENABLED
from src.tracing import flush, score

# ---------------------------------------------------------------------------
# Startup / shutdown: load the index + clients ONCE, not on every request
# ---------------------------------------------------------------------------




# ---------------------------------------------------------------------------
# Request / response schemas (these also generate the /docs page)
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------