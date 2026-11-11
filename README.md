# RAG AI Engineering Platform — 420-976-VA

A Retrieval-Augmented Generation (RAG) system that answers questions about RAG and
vector-search tooling, using 57 documentation pages (Google Cloud Vertex AI, Langfuse,
Chroma, LangChain, LlamaIndex, Pinecone, Weaviate, Azure AI Search). It retrieves the
most relevant passages with FAISS, answers with Gemini, and cites its sources. Every
request is traced and evaluated in Langfuse, and the API runs on Google Cloud Run.

**Live API:** https://rag-api-830892801688.northamerica-northeast1.run.app (web interface)
— API docs at [`/docs`](https://rag-api-830892801688.northamerica-northeast1.run.app/docs),
health check at [`/health`](https://rag-api-830892801688.northamerica-northeast1.run.app/health)

**Report:** [`docs/RAG-System-Final-Report.pdf`](docs/RAG-System-Final-Report.pdf) ·
**Presentation:** [`docs/RAG-System-Presentation.pdf`](docs/RAG-System-Presentation.pdf) ·
**AI use:** [`AI_USE_DISCLOSURE.md`](AI_USE_DISCLOSURE.md)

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
14. [Cleaning up (optional)](#cleaning-up)
15. [AI Use Disclosure](#ai-use-disclosure)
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
| Web interface | one HTML page with plain JavaScript, served by the same FastAPI app |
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
src/api.py             Phase 4: FastAPI app (/, /health, /query, /feedback)
src/static/index.html  Phase 4: the web interface served at /
src/make_test_set.py   Phase 5: draft test questions from our chunks
src/evaluate.py        Phase 5: retrieval metrics, LLM-as-a-judge, Langfuse experiments
src/gcs_sync.py        Phase 6: download the index from Cloud Storage at startup

Dockerfile             Phase 6: container image for Cloud Run
requirements.txt       everything for local development
requirements-api.txt   runtime-only dependencies (what the Docker image installs)
deploy/setup_gcp.ps1   Phase 6: one-time Google Cloud setup (PowerShell) — .sh for macOS/Linux
deploy/deploy.ps1      Phase 6: upload → build → deploy → smoke test (PowerShell) — .sh for macOS/Linux
.env.example           template for .env (keys + settings) — .env itself is never committed

docs/RAG-System-Final-Report.pdf     final project report
docs/RAG-System-Presentation.pdf     project presentation slides
docs/report-summary.md               summary of the report
docs/doc-samples.md                  document samples

screenshots/langfuse    screenshots of langfuse tabs, experiments, tracings, etc.
screenshots/gcp         screenshots of gcp/cloud run deployment (Cloud storage, Live API, Registry, metrics, etc.)

README.md              this file
AI_USE_DISCLOSURE.md   AI-use log: what we asked, what was accepted or rejected, how we verified it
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

## Phase 4 — REST API and web interface

Run locally:

```powershell
uvicorn src.api:app --reload --port 8080
```

Then open http://localhost:8080 for the web interface, http://localhost:8080/docs for the
interactive API docs, or call the API from a second PowerShell window:

| Method | Path | Body | Returns |
|---|---|---|---|
| GET | `/` | none | the web interface (`src/static/index.html`) |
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

### Web interface

The API serves a one-page web interface at its root URL, locally and on Cloud Run. It's a
single file, `src/static/index.html`, with no build step or extra dependencies. It calls
`/query`, `/feedback` and `/health` on the same server, so no CORS setup is needed.

What it shows:

- **Question box:** type a question, pick how many passages to retrieve (3, 5, 8 or 10), then press **Ask** or Ctrl + Enter. Four example questions are one click away.
- **Answer:** the answer with its `[n]` citation numbers. Hovering or tabbing to a number highlights the passage it came from.
- **Retrieved passages:** each passage's title (linked to its source page), its similarity score as a bar and a number, whether the answer cited it, and the passage text on demand.
- **Details:** total time, retrieval time, tokens and model for each answer.
- **Feedback:** **Helpful** / **Not helpful** buttons that save a `user_feedback` score to the answer's Langfuse trace.
- **Status:** a line at the top from `/health` showing whether the service is online, with document and passage counts and the model.

Queries from the page are traced in Langfuse like any API call, tagged `api`, with
`user_id = web-ui` and one session id per page load, so a browsing session groups together
under **Sessions**. The page follows the system's light or dark mode and works on a phone.
---

## Phase 5 — Langfuse observability and evaluation

### Tracing

Every query from the CLI, the API or an evaluation creates one Langfuse trace:

```
rag-query                 question in → answer + cited sources out, latency breakdown
├── retrieval             (retriever) top-k chunks, similarity scores, doc ids
│   ├── query-embedding   (embedding) embedding model call
│   └── vector-search     FAISS lookup
└── gemini-generation     (generation) full prompt, answer, model, tokens, cost
```

API traces are tagged `api` and CLI traces `cli`. Evaluation traces use the
`sdk-experiment` environment; change the **Environment** filter in Tracing to see them.

### Test set

`eval/test_set.json` has **15 questions**:
- **12 answerable (`t001`–`t012`):** one per source area. Each lists its expected `doc_id`s (from `data/processed/metadata.jsonl`) and a short reference answer checked against the saved page.
- **3 unanswerable (`u001`–`u003`):** Qdrant, Llama fine-tuning and Milvus pricing. These test whether the system says "I don't know" instead of inventing an answer.

`python -m src.make_test_set --n 20` drafts more questions from random chunks, for review
before adding them.

### Running evaluations

```powershell
python -m src.evaluate retrieval --k 1 3 5 10        # retrieval metrics only (cheap)
python -m src.evaluate full --k 5 --concurrency 1    # full RAG + LLM-as-a-judge, as a Langfuse experiment
python -m src.evaluate full --k 5 --limit 3          # quick smoke test
```

**What each run produces:**
- **Retrieval metrics:** Hit Rate@k, MRR and Recall@k, computed against `expected_doc_ids`.
- **Answer grades:** a judge model scores each answer 1–5 for **faithfulness** (are all claims supported by the context?), **relevance** and **correctness** (does it agree with the reference answer?).
- **In Langfuse:** the test set is uploaded as the dataset `rag-test-set`, and each run becomes an experiment you can compare under **Datasets → rag-test-set → Experiments**.
- **Saved files:** each run writes `eval/results/<run>.json`, with per-question answers, scores and judge comments, and adds a row to `eval/results/summary.md`.

### Results (2026-11-08)

**Retrieval** (12 answerable questions):

| k | Hit Rate@k | MRR@k | Recall@k |
|---|---|---|---|
| 1 | 1.000 | 1.000 | 0.694 |
| 3 | 1.000 | 1.000 | 0.847 |
| 5 | 1.000 | 1.000 | 1.000 |
| 10 | 1.000 | 1.000 | 1.000 |

Recall@1 is below 1.0 only because several questions have 2–3 expected documents, and a
single chunk can only come from one of them.

**Full RAG** (k = 5, all 15 questions graded):

| Hit@5 | MRR | Faithfulness | Relevance | Correctness | Median latency | Avg tokens |
|---|---|---|---|---|---|---|
| 1.0 | 1.0 | 5.0 / 5 | 5.0 / 5 | 5.0 / 5 | ≈1.6 s | ≈7,500 |

- All three unanswerable questions were correctly refused with "I don't know".
- Mean latency was 4.7 s, but that's skewed by one 48 s outlier (a free-tier rate-limit wait and retry). Every other answer took 1–2.5 s.
- **t010 scored 3/5 for correctness on the first run**, although the answer was accurate and faithful. The reference answer described a generic vector upsert, while the saved Pinecone page covers document indexes. After we rewrote the reference to match the page, it scored 5/5.

**Why the judge is `gemini-3.5-flash-lite`:** the stronger `gemini-3.8-flash` ran out of
free-tier quota (429 `RESOURCE_EXHAUSTED`) after a few questions, so we switched the judge
to the same model that generates the answers. See [Known limitations](#known-limitations).

---

## Phase 6 — Deployment on Google Cloud

### Deployed resources

| Resource | Name |
|---|---|
| GCP project | `rag-project-513902` (Montreal region, `northamerica-northeast1`) |
| Cloud Run service | `rag-api` → https://rag-api-830892801688.northamerica-northeast1.run.app |
| Artifact Registry | `northamerica-northeast1-docker.pkg.dev/rag-project-513902/rag-repo/rag-api` |
| Cloud Storage | `gs://rag-project-513902-rag-docs` (`documents/processed/`, `index/`) |
| Secret Manager | `gemini-api-key`, `langfuse-public-key`, `langfuse-secret-key` |
| Service account | `rag-api-sa@rag-project-513902.iam.gserviceaccount.com` (read-only access to the bucket and the secrets) |

Cloud Run settings: 1 vCPU, 1 GiB memory, 0–3 instances, 20 concurrent requests per
instance, 120 s timeout.

### How it works

- **The image contains only code.** Documents and the FAISS index live in Cloud Storage, and each new container downloads the index when it starts. A new index needs an upload and a redeploy, not a rebuild.
- **Keys come from Secret Manager** as environment variables. They are never in the image or in Git.
- **On Cloud Run, the API flushes Langfuse traces before each response returns.** Cloud Run pauses the CPU between requests, so traces left in the buffer could arrive late or not at all.

### Prerequisites

1. **Billing linked** to `rag-project-513902` (Console → Billing), with a budget alert.
2. **Google Cloud CLI** installed with the Windows installer (keep "bundled Python" ticked), then `gcloud init`, choosing `rag-project-513902`.
3. **Restart VS Code completely** after installing, so its terminal can find `gcloud`.
4. **Index built** (`index/` exists) and **`.env` complete**.

```powershell
conda activate rag
gcloud config get-value project      # must print rag-project-513902
```

The Gemini key comes from a different, AI Studio-generated project (`gen-lang-client-…`).
That's fine: the key works from any project, and the setup script copies it into Secret Manager.

### Deploy

```powershell
# one-time: APIs, bucket, Artifact Registry repo, secrets (from .env), service account
powershell -ExecutionPolicy Bypass -File .\deploy\setup_gcp.ps1 -ProjectId rag-project-513902

# every deploy: sync docs + index → Cloud Build → Artifact Registry → Cloud Run → smoke test
powershell -ExecutionPolicy Bypass -File .\deploy\deploy.ps1 -ProjectId rag-project-513902
```

The first deploy took about 5 minutes; the image build itself took about 1 minute.

| When you change… | Run |
|---|---|
| code in `src/` | `deploy.ps1 -ProjectId rag-project-513902 -SkipUpload` |
| documents or the index | `deploy.ps1 -ProjectId rag-project-513902 -SkipBuild` |
| both | `deploy.ps1 -ProjectId rag-project-513902` |

On macOS/Linux, or in the browser's Cloud Shell, use `bash deploy/setup_gcp.sh rag-project-513902`
and `bash deploy/deploy.sh rag-project-513902` instead.

---

### Checking the live service

Open https://rag-api-830892801688.northamerica-northeast1.run.app in a browser to use the
web interface, or check it from PowerShell:


```powershell
$URL = "https://rag-api-830892801688.northamerica-northeast1.run.app"
Invoke-RestMethod "$URL/health"

$body = @{ question = "How does hybrid search work?"; top_k = 5 } | ConvertTo-Json
(Invoke-RestMethod "$URL/query" -Method Post -ContentType "application/json" -Body $body).answer

gcloud run services describe rag-api --region northamerica-northeast1 --format "value(status.url, status.conditions[0].type, status.conditions[0].status)"
gcloud run services logs read rag-api --region northamerica-northeast1 --limit 50
```

The first request after an idle period takes a few seconds, because Cloud Run scales to
zero and has to start a container. Later requests take about 1–2 s.

Cloud Run gives the service two equivalent addresses
(`rag-api-830892801688.northamerica-northeast1.run.app` and `rag-api-zkwkwr7tfa-nn.a.run.app`).
We use the first one.

---

## Design choices

| Setting | Value | Why |
|---|---|---|
| Chunking | paragraph-aware, ~450 words, 60-word overlap | keeps paragraphs intact; the overlap catches ideas split across chunks |
| Embeddings | `gemini-embedding-2`, 768 dims | same ecosystem as the generator; 768 is one of Google's recommended sizes |
| Vector store | FAISS `IndexFlatIP` on normalized vectors | exact cosine similarity; at 205 chunks exact search takes milliseconds; a single file that's easy to ship |
| Generator | `gemini-3.5-flash-lite`, temperature 0.2 | fast and cheap; low temperature keeps answers close to the context |
| Prompt | system instructions separate from context + query; numbered citations | required separation; citations make answers checkable |
| Judge | `gemini-3.5-flash-lite`, temperature 0, JSON schema output | free-tier quota (see limitations); structured output is reliable to parse |
| Hosting | Cloud Run, scale-to-zero, Montreal region | public HTTPS with no servers to manage; idle time costs nothing; close to us |
| Index delivery | downloaded from Cloud Storage at startup | a new index needs no image rebuild; documents and index live together |
| Secrets | Secret Manager + a dedicated service account | keys never touch the image or Git; least-privilege access |
| Web interface | one static HTML page served by the API itself | no second deployment, no CORS setup, nothing extra to install; citations and passage scores make answers checkable at a glance |

---

## Known limitations

- **Small, easy test set.** 15 questions, each aimed at one clearly titled page, so scores are at the ceiling and can't tell configurations apart. Harder questions drafted from chunks deep inside documents would give more realistic numbers.
- **The judge grades its own model's answers.** Because of the free-tier quota, answers and grades both come from `gemini-3.5-flash-lite`, which is a weaker check than an independent, stronger judge.
- **Correctness depends on the reference answers.** A correct answer scored 3/5 until its reference was rewritten to match the source page (t010).
- **Cleaning isn't perfect on JavaScript-heavy pages.** Chroma's "Getting Started" kept some compiled page code in two chunks. Azure's page starts with a sign-in banner. Three home pages (`trychroma.com`, `llamaindex.ai`, `weaviate.io`) have titles in `urls.txt` that don't match their content.
- **Free-tier rate limits** cause occasional long waits (one 48 s answer during evaluation).
- **Cold starts:** scale-to-zero adds a few seconds to the first request after an idle period. The trace of the very first request to a brand-new container didn't reach Langfuse; later requests were traced normally.
- **Dense retrieval only:** no keyword/hybrid search or reranking. Both are covered in our own documents and are natural next steps.

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| A command runs but prints nothing | The module is truncated (no `main()` at the bottom). Replace the whole file |
| `ImportError: cannot import name …` | Same cause: an incomplete file. Replace it |
| `curl` shows a security warning | Use `Invoke-RestMethod` or `curl.exe` |
| `/feedback` returns 503 | Langfuse keys are missing from `.env`. Add them and restart uvicorn |
| Evaluation shows `judge failed: 429 RESOURCE_EXHAUSTED` / `judged: 3/15` | The judge model's free-tier quota is used up. Set `JUDGE_MODEL=gemini-3.5-flash-lite`, use `--concurrency 1`, or enable billing on the Gemini key's project |
| Evaluation seems frozen | It prints a line per answered and graded question. Stalled Gemini calls time out after 90 s |
| `gcloud` is not recognized | Restart VS Code completely after installing, or add `%LOCALAPPDATA%\Google\Cloud SDK\google-cloud-sdk\bin` to PATH |
| `… running scripts is disabled` | Run the scripts with `powershell -ExecutionPolicy Bypass -File …` |
| Setup fails with a billing error | Link billing to `rag-project-513902` and rerun |
| Cloud Build `PERMISSION_DENIED` | Rerun setup, wait a minute, deploy again |
| `/health` fails after deploy | `gcloud run services logs read rag-api --region northamerica-northeast1 --limit 50` |
| `Index was built with … but the current embedder is …` | The embedding settings in `.env` changed after the index was built. Rebuild the index or restore the settings |
| "Invalid characters in Windows file names… Renaming" during upload | Harmless gcloud warning about its own temporary files on Windows |
| The root URL opens `/docs` instead of the web page | `src/static/index.html` is missing from the container. Check it exists, then redeploy with `-SkipUpload` |
| The web page says "The service is not responding" | `/health` failed. Check the logs; the first request after an idle period can take a few seconds |
---

## Cleaning up (optional)

The service costs almost nothing while idle (Cloud Run scales to zero), so this is only
needed once project grading is finished and the service is no longer wanted as a public URL online:

```powershell
gcloud run services delete rag-api --region northamerica-northeast1
gcloud artifacts repositories delete rag-repo --location northamerica-northeast1
gcloud storage rm --recursive gs://rag-project-513902-rag-docs
```

Or delete the whole project in Console → IAM & Admin → Settings → Shut down.

---

## AI use disclosure

Parts of this project's code, deployment scripts, web interface and documentation were
written with the help of an AI assistant (Claude, by Anthropic). We reviewed, ran, tested and
debugged all of it ourselves, collected the document corpus, and wrote and checked the
evaluation test set. The full log of what we asked, what we accepted or rejected, and how we
verified it is in [`AI_USE_DISCLOSURE.md`](AI_USE_DISCLOSURE.md).
