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
@asynccontextmanager
async def lifespan(app: FastAPI):
    from src.rag import RAGPipeline
    t0 = time.perf_counter()
    try:
        app.state.rag = RAGPipeline()
    except FileNotFoundError as e:
        raise RuntimeError("Index not found. Build it first with `python -m src.ingest`.") from e
    app.state.load_seconds = round(time.perf_counter() - t0, 2)
    print(f"RAG pipeline ready in {app.state.load_seconds}s "
          f"({app.state.rag.retriever.index.ntotal} chunks)")
    yield
    flush()  # send any buffered Langfuse traces before the container stops


app = FastAPI(
    title="RAG API",
    description="Retrieval-Augmented Generation over our document collection "
                "(FAISS + Gemini, traced with Langfuse).",
    version="1.0.0",
    lifespan=lifespan,
)


# ---------------------------------------------------------------------------
# Request / response schemas (these also generate the /docs page)
# ---------------------------------------------------------------------------
class QueryRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=2000,
                          examples=["What is retrieval-augmented generation?"])
    top_k: int = Field(DEFAULT_TOP_K, ge=1, le=20, description="number of chunks to retrieve")
    session_id: str | None = Field(None, description="optional: groups queries in Langfuse")
    user_id: str | None = None


class Source(BaseModel):
    ref: int
    cited: bool
    score: float
    doc_id: str
    title: str
    source: str
    chunk_id: str
    snippet: str


class QueryResponse(BaseModel):
    question: str
    answer: str
    sources: list[Source]
    model: str
    top_k: int
    usage: dict
    latency_ms: dict
    trace_id: str | None


class FeedbackRequest(BaseModel):
    trace_id: str
    helpful: bool
    comment: str | None = Field(None, max_length=1000)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------
@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse("/docs")


@app.get("/health")
def health(request: Request):
    rag = request.app.state.rag
    return {
        "status": "ok",
        "index": {"chunks": rag.retriever.index.ntotal,
                  "documents": rag.retriever.info.get("n_docs"),
                  "embedder": rag.retriever.info.get("embedder"),
                  "built_at": rag.retriever.info.get("built_at")},
        "model": rag.model,
        "langfuse_tracing": LANGFUSE_ENABLED,
    }


# A plain `def` (not async) endpoint: FastAPI runs it in a thread pool, so slow
# Gemini calls don't block other requests.
@app.post("/query", response_model=QueryResponse)
def query(body: QueryRequest, request: Request):
    try:
        result = request.app.state.rag.answer(
            body.question, top_k=body.top_k, session_id=body.session_id,
            user_id=body.user_id, tags=["api"])
    except Exception as e:
        msg = str(e)
        status = 429 if ("429" in msg or "RESOURCE_EXHAUSTED" in msg) else 502
        raise HTTPException(status_code=status, detail=f"Generation failed: {msg[:300]}")
    result.pop("_contexts", None)
    return result


@app.post("/feedback")
def feedback(body: FeedbackRequest):
    if not LANGFUSE_ENABLED:
        raise HTTPException(status_code=503, detail="Langfuse is not configured")
    score(body.trace_id, name="user_feedback", value=1 if body.helpful else 0,
          comment=body.comment, data_type="BOOLEAN")
    return {"status": "recorded"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("src.api:app", host="0.0.0.0", port=PORT)
