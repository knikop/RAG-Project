# Data-Mining-Project-
## VANIER COLLEGE  420-976-VA — Data Mining Project  
## LEA.EU — Artificial Intelligence &amp; Data Science · Fall 2026 
### RAG Project Assignment — RAG AI Engineering Platform 


## Project layout

```
data/raw/              your source files (PDF, .md, .txt, .html) — subfolders OK
data/urls.txt          web pages to download (one per line)
data/processed/        cleaned text + metadata.jsonl        ← src.collect
index/                 FAISS index + chunks.jsonl           ← src.ingest
eval/test_set.json     evaluation questions (you write these)
eval/results/          evaluation outputs + summary.md      ← src.evaluate
src/config.py          all settings (overridable via .env)
src/collect.py         Phase 1: load + clean documents
src/check_docs.py      Phase 1: corpus stats + random spot-check
src/embeddings.py      Phase 2: Gemini / local embedding backends
src/ingest.py          Phase 2: chunk → embed → build FAISS index
src/retriever.py       Phase 2: top-k similarity search
src/rag.py             Phase 3: prompt building + Gemini generation
src/tracing.py         Phase 3/5: Langfuse helpers (no-op without keys)
src/api.py             Phase 4: FastAPI app (/health, /query, /feedback)
src/make_test_set.py   Phase 5: draft test questions from your chunks
src/evaluate.py        Phase 5: retrieval metrics, LLM judge, Langfuse experiments
```

## Phase 1 — Collect and clean documents

1. Put your files in `data/raw/` and/or list web pages in `data/urls.txt`.
2. Run:
   ```bash
   python -m src.collect       # → data/processed/*.txt + metadata.jsonl
   python -m src.check_docs    # stats, red flags, 10 random samples to eyeball
   ```
3. Fix anything that looks wrong (remove the file, or tweak `clean_text()` in
   `src/collect.py`) and re-run. Scanned PDFs produce no text and are skipped
   automatically.

## Phase 2 — Build the index and test search

```bash
python -m src.ingest --dry-run           # chunk only (free): check chunk sizes
python -m src.ingest                     # embed + save index/
python -m src.retriever "your question"  # top-5 chunks with scores
python -m src.retriever                  # interactive mode
python -m src.retriever --queries data/test_queries.txt --out search_check.md
```

## Phase 3 — RAG pipeline

```bash
python -m src.rag "your question"        # answer + cited sources + latency + trace link
python -m src.rag -k 8                   # interactive, 8 chunks of context
```

The prompt has three separate parts:

1. **System instructions** (`SYSTEM_INSTRUCTIONS` in `src/rag.py`), sent through
   Gemini's `system_instruction` field. The model must answer only from the
   context, say "I don't know" when the answer is missing, and cite passages as `[n]`.
2. **Retrieved context**: the top-k chunks, numbered `[1]…[k]`, each with its title and source.
3. **User query**: the question, placed after the context.

Each answer returns its sources, with `cited: true` on the passages the model referenced.

## Phase 4 — API

```bash
uvicorn src.api:app --reload --port 8080
```

Open http://localhost:8080/docs to try the endpoints in the browser.

| Method | Path | Body | Returns |
|---|---|---|---|
| GET | `/health` | none | status, index size, embedder, model, whether tracing is on |
| POST | `/query` | `{"question": "...", "top_k": 5}` | answer, sources, token usage, latency, `trace_id` |
| POST | `/feedback` | `{"trace_id": "...", "helpful": true}` | stores a `user_feedback` score on that trace in Langfuse |

```bash
curl http://localhost:8080/health
curl -X POST http://localhost:8080/query -H "Content-Type: application/json" \
     -d '{"question": "What is ...?", "top_k": 5}'
```

The index and clients load once at startup. Validation errors return 422, Gemini
rate limits return 429, and other generation errors return 502.




### Cleaning up (after grading)

```powershell
gcloud run services delete rag-api --region northamerica-northeast1
gcloud artifacts repositories delete rag-repo --location northamerica-northeast1
gcloud storage rm --recursive gs://YOUR-PROJECT-ID-rag-docs
```

Or delete the whole project from Console → IAM & Admin → Settings.

## Design choices

| Setting | Value | Why |
|---|---|---|
| Chunking | paragraph-aware, ~450 words (~600 tokens), 60-word overlap | keeps paragraphs intact; the overlap catches ideas split across chunks |
| Embeddings | `gemini-embedding-2`, 768 dims | same ecosystem as the generator; 768 is one of Google's recommended sizes |
| Vector store | FAISS `IndexFlatIP` on L2-normalized vectors | exact cosine similarity; a single file that ships easily in a Docker image |
| Generator | `gemini-3.5-flash-lite`, temperature 0.2 | fast and cheap; low temperature keeps answers close to the context |
| Judge | `gemini-3.8-flash`, temperature 0, JSON schema output | a stronger model grades the answers; structured output is easy to parse |
| Hosting | Cloud Run, scale-to-zero, Montreal region | public HTTPS with no servers to manage; idle time costs nothing; close to us |
| Index delivery | downloaded from Cloud Storage at container start | an index update needs no image rebuild; documents and index live together in the bucket |
| Secrets | Secret Manager, mounted as env vars, dedicated service account | keys never touch the image or the repo; the service gets read-only access to only what it needs |

Changing the embedding model or dimension requires re-running `src.ingest`; the
retriever refuses to load an index built with a different model. Model names
change over time. If a model is retired, update `GEMINI_MODEL` or `JUDGE_MODEL` in
`.env` (current list: https://ai.google.dev/gemini-api/docs/models).