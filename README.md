# RAG AI Engineering Platform — 420-976-VA

A Retrieval-Augmented Generation (RAG) system that answers questions about RAG and
vector-search tooling, using 57 documentation pages (Google Cloud Vertex AI, Langfuse,
Chroma, LangChain, LlamaIndex, Pinecone, Weaviate, Azure AI Search). It retrieves the
most relevant passages with FAISS, answers with Gemini, and cites its sources. Every
request is traced and evaluated in Langfuse, and the API runs on Google Cloud Run.

**Live API:** https://rag-api-830892801688.northamerica-northeast1.run.app
— interactive docs at [`/docs`](https://rag-api-830892801688.northamerica-northeast1.run.app/docs),
health check at [`/health`](https://rag-api-830892801688.northamerica-northeast1.run.app/health)

**Team:** Kosta Nikopoulos, Kunaal Atchamah

---

## Contents

1. [Architecture](#architecture)
2. [Tech stack](#tech-stack)
3. [Repository layout](#repository-layout)
4. [Local setup (Windows + Anaconda)](#local-setup-windows--anaconda)
5. [Phase 1 — Document collection](#phase-1--document-collection)
6. [Phase 2 — Embeddings and similarity search](#phase-2--embeddings-and-similarity-search)
7. [Phase 3 — RAG pipeline](#phase-3--rag-pipeline)
8. [Phase 4 — REST API](#phase-4--rest-api)
9. [Phase 5 — Langfuse observability and evaluation](#phase-5--langfuse-observability-and-evaluation)
10. [Phase 6 — Deployment on Google Cloud](#phase-6--deployment-on-google-cloud)
11. [Design choices](#design-choices)
12. [Known limitations](#known-limitations)
13. [Troubleshooting](#troubleshooting)
14. [Cleaning up](#cleaning-up)

---

## Architecture

```
                         ┌─────────────── Google Cloud · project rag-project-513902 · northamerica-northeast1 ───────────────┐
 user / grader           │                                                                                                    │
 browser, curl ──HTTPS──▶│  Cloud Run service "rag-api"  (FastAPI in a Docker container, scales 0–3)                          │
                         │     │                                                                                              │
                         │     ├── at startup: downloads the FAISS index  ◀── Cloud Storage  gs://rag-project-513902-rag-docs │
                         │     │                                                 documents/processed/  (57 docs + metadata)   │
                         │     │                                                 index/                (faiss.index, chunks)  │
                         │     ├── container image pulled from            ◀── Artifact Registry  rag-repo/rag-api              │
                         │     └── API keys read from                     ◀── Secret Manager  (Gemini + Langfuse keys)         │
                         └─────┼──────────────────────────────────────────────────────────────────────────────────────────────┘
                               ├──▶ Gemini API      query embedding (gemini-embedding-2) + answer (gemini-3.5-flash-lite)
                               └──▶ Langfuse Cloud  traces, user feedback, evaluation datasets and experiments (US region)
```

**Request flow for `POST /query`:**

```
question ─▶ embed (gemini-embedding-2, 768 dims) ─▶ FAISS top-k search ─▶ build prompt
         ─▶ Gemini generates an answer with [n] citations ─▶ answer + sources + latency + trace_id
```

---

## Tech stack

| Layer | Choice |
|---|---|
| Language | Python 3.12 (Anaconda environment `rag`) |
| Document cleaning | trafilatura, BeautifulSoup, pypdf |
| Embeddings | Gemini `gemini-embedding-2`, 768 dimensions |
| Vector store | FAISS `IndexFlatIP` (exact cosine similarity) |
| Generation | Gemini `gemini-3.5-flash-lite`, temperature 0.2 |
| API | FastAPI + Uvicorn |
| Observability + evaluation | Langfuse Cloud (Python SDK v5) |
| Deployment | Docker, Cloud Build, Artifact Registry, Cloud Storage, Secret Manager, Cloud Run |

---

## Repository layout

```
data/urls.txt          the 57 source web pages (one per line, "URL | Title")
data/raw/              original files (unused: all our sources are web pages)
data/processed/        cleaned text, one .txt per document + metadata.jsonl   ← src.collect
index/                 FAISS index + chunks.jsonl + index_info.json           ← src.ingest (not in Git)
eval/test_set.json     15 evaluation questions with expected documents + reference answers
eval/results/          evaluation outputs + summary.md                        ← src.evaluate

src/config.py          all settings (overridable in .env)
src/collect.py         Phase 1: download + clean documents
src/check_docs.py      Phase 1: corpus statistics + random spot-check
src/embeddings.py      Phase 2: Gemini / local embedding backends
src/ingest.py          Phase 2: chunk → embed → build the FAISS index
src/retriever.py       Phase 2: top-k similarity search
src/rag.py             Phase 3: prompt building + Gemini generation
src/tracing.py         Phase 3/5: Langfuse helpers (no-op without keys)
src/api.py             Phase 4: FastAPI app (/health, /query, /feedback)
src/make_test_set.py   Phase 5: draft test questions from our chunks
src/evaluate.py        Phase 5: retrieval metrics, LLM-as-a-judge, Langfuse experiments
src/gcs_sync.py        Phase 6: download the index from Cloud Storage at startup

Dockerfile             Phase 6: container image for Cloud Run
requirements.txt       everything for local development
requirements-api.txt   runtime-only dependencies (what the Docker image installs)
deploy/setup_gcp.ps1   Phase 6: one-time Google Cloud setup (PowerShell) — .sh for macOS/Linux
deploy/deploy.ps1      Phase 6: upload → build → deploy → smoke test (PowerShell) — .sh for macOS/Linux
.env.example           template for .env (keys + settings) — .env itself is never committed
```

---

## Local setup (Windows + Anaconda)

```powershell
conda create -n rag python=3.12 -y
conda activate rag
cd C:\path\to\Data-Mining-Project
pip install -r requirements.txt
copy .env.example .env
```

Fill in `.env`:

```
GEMINI_API_KEY=...                                 # https://aistudio.google.com/apikey
LANGFUSE_PUBLIC_KEY=pk-lf-...                      # Langfuse → project → Settings → API Keys
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_BASE_URL=https://us.cloud.langfuse.com    # our Langfuse project is in the US region
GEMINI_MODEL=gemini-3.5-flash-lite
JUDGE_MODEL=gemini-3.5-flash-lite                  # see "Evaluation" for why
```

# Phase 1 — Document collection

Sources are listed in `data/urls.txt` (one page per line, with a title after `|`).

```powershell
python -m src.collect       # download, clean, save data/processed/*.txt + metadata.jsonl
python -m src.check_docs    # corpus stats, red flags, 10 random samples to eyeball
```

Cleaning strips navigation, footers and boilerplate (trafilatura with a BeautifulSoup
fallback), removes repeated PDF headers/footers and page numbers, re-joins broken lines,
and drops empty or duplicate documents.

**Corpus:** 57 documents, about 70,000 words, from 8 sources:

| Source | Pages |
|---|---|
| Google Cloud (Vertex AI, Vector Search, RAG Engine, architecture guides) | 14 |
| Langfuse | 7 |
| Chroma | 4 |
| LangChain | 5 |
| LlamaIndex | 8 |
| Pinecone | 9 |
| Weaviate | 9 |
| Azure AI Search | 1 |

---

## Phase 2 — Embeddings and similarity search

```powershell
python -m src.ingest --dry-run            # chunk only (free): check chunk sizes
python -m src.ingest                      # embed + save index/
python -m src.retriever "your question"   # top-5 chunks with similarity scores
python -m src.retriever --queries data/test_queries.txt --out search_check.md
```

- **Chunking:** paragraph-aware, about 450 words (≈600 tokens) per chunk, with a 60-word overlap. This produced **205 chunks**.
- **Embeddings:** `gemini-embedding-2` at 768 dimensions, L2-normalized, so inner product equals cosine similarity.
- **Index:** FAISS `IndexFlatIP` (exact search), saved with `chunks.jsonl` (chunk text + `doc_id`, title, source) and `index_info.json` (which model built it).

**Manual check:** we ran 12 test questions, one per source area, and saved the output to
`search_check.md`. For all 12, the top result came from the expected page, with
similarity scores of 0.77–0.84.

---

## Phase 3 — RAG pipeline

```powershell
python -m src.rag "How does hybrid search combine dense and sparse embeddings?"
python -m src.rag            # interactive
```

The prompt keeps three parts separate:

1. **System instructions:** sent through Gemini's `system_instruction` field. The model
   answers only from the context, replies "I don't know based on the available documents"
   when the answer isn't there, and cites passages as `[n]`.
2. **Retrieved context:** the top-k chunks, numbered `[1]…[k]`, each with its title and source.
3. **User query:** the question, placed after the context.

Each answer comes back with its sources (marked `cited: true` when the model referenced
them), token usage, and latency split into retrieval and generation.

---

## Phase 4 — REST API

Run locally:

```powershell
uvicorn src.api:app --reload --port 8080
```

Then open http://localhost:8080/docs, or call it from a second PowerShell window:

| Method | Path | Body | Returns |
|---|---|---|---|
| GET | `/health` | none | status, index size, embedder, model, tracing on/off, index source, revision |
| POST | `/query` | `{"question": "...", "top_k": 5}` | answer, sources, token usage, latency, `trace_id` |
| POST | `/feedback` | `{"trace_id": "...", "helpful": true}` | stores a `user_feedback` score on that trace in Langfuse |

```powershell
Invoke-RestMethod http://localhost:8080/health

$body = @{ question = "What is reranking?"; top_k = 5 } | ConvertTo-Json
$r = Invoke-RestMethod http://localhost:8080/query -Method Post -ContentType "application/json" -Body $body
$r.answer
$r.sources | Format-Table ref, cited, score, title

$fb = @{ trace_id = $r.trace_id; helpful = $true; comment = "Accurate answer" } | ConvertTo-Json
Invoke-RestMethod http://localhost:8080/feedback -Method Post -ContentType "application/json" -Body $fb
```

> In Windows PowerShell, `curl` is an alias for `Invoke-WebRequest`. Use `Invoke-RestMethod`
> (as above) or `curl.exe`.

## Phase 5 — Langfuse observability and evaluation

### Tracing

With the Langfuse keys set, every query (from the CLI, the API or an evaluation)
creates one trace:

```
rag-query                 question in → answer + cited sources out, latency breakdown
├── retrieval             (retriever) top-k chunks, similarity scores, doc ids
│   ├── query-embedding   (embedding) embedding model call
│   └── vector-search     FAISS lookup
└── gemini-generation     (generation) full prompt, answer, model, token usage
```

API calls are tagged `api` and CLI calls `cli`; `session_id` and `user_id` are passed
through when provided. Latency is recorded per span automatically.

### Test set

1. Draft questions from your own chunks (you need the index built first):
   ```bash
   python -m src.make_test_set --n 30      # → eval/test_set_draft.json
   ```
2. **Review every draft by hand.** Reword questions so they sound like a real user,
   correct the reference answers, delete weak ones, and add your own questions,
   including 3–5 unanswerable ones (`expected_doc_ids: []`). Save the result as
   `eval/test_set.json`. Doc ids are listed in `data/processed/metadata.jsonl`.

### Running evaluations

```bash
python -m src.evaluate retrieval --k 1 3 5 10   # Hit Rate@k, MRR@k, Recall@k (cheap)
python -m src.evaluate full --k 5               # full RAG + LLM-as-a-judge
python -m src.evaluate full --k 3 5 10          # one run per k, for comparison
python -m src.evaluate full --k 5 --limit 3     # quick smoke test on 3 questions
python -m src.evaluate full --k 5 --local       # without Langfuse
```

**Metrics.** Retrieval metrics are computed over the top-k chunks against `expected_doc_ids`:
- **Hit Rate@k**: share of questions where at least one top-k chunk comes from an expected document.
- **MRR**: mean of 1 / rank of the first relevant chunk.
- **Recall@k**: share of the expected documents that appear in the top-k.

**Answer quality** is scored 1–5 by `JUDGE_MODEL` on three criteria:
- **Faithfulness**: is every claim supported by the retrieved context?
- **Relevance**: does the answer address the question?
- **Correctness**: does it agree with the reference answer?

**What gets saved.** With Langfuse on, `full` uploads the test set as the Langfuse
Dataset `rag-test-set` and runs it as an Experiment. Every answer becomes a trace
with its scores attached, the run gets `avg_*` scores, and you can compare runs in
**Datasets → rag-test-set → Experiments**. Every run also writes
`eval/results/<run>.json` (per-question answers, scores and judge comments) and
adds a row to `eval/results/summary.md`, which is ready to paste into the report.

**Comparing chunk sizes:**

```bash
CHUNK_SIZE_WORDS=300 CHUNK_OVERLAP_WORDS=40 INDEX_DIR=index_300 python -m src.ingest
INDEX_DIR=index_300 python -m src.evaluate full --k 5
```

## Phase 6 — Deployment on Google Cloud

### Architecture

```
                        ┌──────────── Google Cloud (northamerica-northeast1) ────────────┐
 user / grader          │                                                                │
  curl, browser ──HTTPS──▶  Cloud Run: rag-api  (FastAPI container)                      │
                        │     │  at startup: download index ◀── Cloud Storage bucket     │
                        │     │                                  documents/raw/         │
                        │     │                                  documents/processed/   │
                        │     │                                  index/                 │
                        │     │  image pulled from ◀──────────── Artifact Registry       │
                        │     │  API keys from     ◀──────────── Secret Manager          │
                        └─────┼──────────────────────────────────────────────────────────┘
                              ├──▶ Gemini API     (query embedding + answer generation)
                              └──▶ Langfuse Cloud (traces, scores, evaluations)
```

- The **image contains only code.** Documents and the FAISS index live in Cloud
  Storage, and each new container downloads the index when it starts.
- Keys come from **Secret Manager**. They are never written into the image or the repo.
- On Cloud Run the API **flushes Langfuse traces before each response.** Cloud Run
  pauses the CPU between requests, so traces left in the buffer would arrive late
  or not at all.

### Prerequisites (once per person)

1. Install the [Google Cloud CLI](https://cloud.google.com/sdk/docs/install), then run:
   ```powershell
   gcloud auth login
   ```
2. Create a GCP project (or use your course one) and **link billing** to it, in
   Console → Billing. Set a budget alert while you're there, e.g. $10. This project
   should cost a few dollars at most, since Cloud Run scales to zero when idle.
3. Have `.env` filled in, and the index built (`python -m src.ingest`) with **Gemini
   embeddings**. The container doesn't include the local embedding model.

**Windows note:** PowerShell blocks downloaded scripts by default. Run the scripts
through `powershell -ExecutionPolicy Bypass -File ...` as shown below, or run
`Set-ExecutionPolicy -Scope Process Bypass` once in each new terminal.

### Step 1: one-time setup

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