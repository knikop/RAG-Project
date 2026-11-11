# AI Use Disclosure

**Project:** RAG AI Engineering Platform (420-976-VA)
**Team:** Kosta Nikopoulos, Kunaal Atchamah

**Tool:** Claude (Anthropic), used interactively throughout the project for planning, code
for all six phases, debugging, the deployment scripts, the web interface and the README.
Every command was run by us, locally or on Google Cloud. Every number, log line and
screenshot in this repository and in our report comes from a real run.

## AI-use log

| # | Prompt / Ask | AI response (1-line summary) | Accepted / Rejected | How verified |
|---|---|---|---|---|
| 1 | Shared the brief and asked how to start and complete the project, step by step | Proposed a 7-phase plan with a timeline, repo layout and split of work | Accepted (planning) | Checked each phase against sections 3.1–3.5 and 4 of the brief |
| 2 | Asked for help in planning and creating the code for Phase 1&2 | Helped write `collect.py`, `check_docs.py`, `ingest.py`, `embeddings.py` and `retriever.py` (paragraph-aware chunks, FAISS `IndexFlatIP`) | Accepted (code) | Ran `collect` on our 57 URLs and `check_docs`; built the index (205 chunks) |
| 3 | Asked where the Gemini API key goes | Put it in `.env`, loaded by `config.py`, never in a `.py` file; `.gitignore` excludes `.env` | Accepted (security) | A test embedding call returned a 768-dimension vector |
| 4 | Asked which Python version would be best to use for our Anaconda environment | Recommended 3.12: Langfuse SDK v5 needs 3.11+, and 3.12 matches the Docker base image | Accepted (setup) | `python --version` and an import check in the `rag` environment |
| 5 | `collect.py` failed with `NameError: load_html`; asked if the cause was the empty data folder | Said no: the file had been truncated while copying, losing two functions | Accepted (bug diagnosis) | Replaced the file; collection ran without errors |
| 6 | Asked for help in planning and creating the code for Phases 3 to 5 | Helped write `rag.py` (separate system instructions, context and query; `[n]` citations), `api.py`, `tracing.py`, `evaluate.py` and `make_test_set.py` | Accepted (code) | Ran the RAG CLI and the API locally; traces appeared in Langfuse |
| 7 | Hit `ImportError: current_trace_id`, then `evaluate` printed nothing | Traced both to the same truncated-copy problem; gave a line-count check across `src/` and a complete `src` zip | Accepted (bug diagnosis) | The line-count check flagged the short files; after replacing them, every module imported |
| 8 | `curl` in PowerShell showed a security prompt; asked how to call the API and trigger `/feedback` | Explained `curl` is an alias for `Invoke-WebRequest`; gave `Invoke-RestMethod` commands using `$r.trace_id` | Accepted (tooling) | `/health` returned JSON; `/feedback` returned `recorded` and the `user_feedback` score appeared on the trace |
| 9 | Asked for test questions from our URL list for a manual retrieval check | Wrote 12 questions, one per source area, each with the page it should hit | Accepted (evaluation) | `search_check.md`: all 12 top results came from the expected page (scores 0.77–0.84) |
| 10 | Asked to build `test_set.json` from our `metadata.jsonl` | Produced 15 items with doc ids and reference answers, and flagged two references to verify | Partially accepted | Doc ids checked against `metadata.jsonl`; t002 and t003 checked against the saved pages (a regex listed the task types on the t003 page) |
| 11 | The full evaluation showed no output for 12 minutes | Found that Langfuse ran our sync code serially with no timeout on Gemini calls; added progress lines, a 90 s timeout and parallel threads | Accepted (bug fix) | The rerun printed a line per answered and graded question |
| 12 | The judge (`gemini-3.8-flash`) returned 429 `RESOURCE_EXHAUSTED`, but the summary still showed 5 / 5 | Flagged that the averages came from 1 graded answer; added a "judged x / n" count and warning; offered billing, a lighter judge or waiting | Accepted (we chose the lighter judge) | Reran with `gemini-3.5-flash-lite`: 14 / 15 graded, then 15 / 15 one question at a time |
| 13 | t010 scored 3 / 5 on correctness | Read the judge's comment: our reference described a generic upsert while the page covers document indexes; rewrote the reference | Accepted (data fix) | Rerun scored t010 5 / 5 |
| 14 | Asked what to do after the first clean evaluation run | Suggested adding 15–20 harder questions and comparing k = 3, 5 and 10 | Rejected | Kept 15 questions for time reasons; listed under Known limitations in the README |
| 15 | Asked for help in planning and creating the code for Phase 6 | Wrote the `Dockerfile`, `requirements-api.txt`, startup index download from Cloud Storage, per-request trace flush, and `setup_gcp` / `deploy` scripts | Accepted (deployment) | Deployment succeeded; `/health` shows `index_source: gs://…/index/` and revision `rag-api-00001-qv4` |
| 16 | Asked about deploying without installing the CLI | Offered Cloud Shell and a Console-only route | Rejected | We installed the Google Cloud CLI locally and used the PowerShell scripts instead |
| 17 | `gcloud` was not recognized inside our conda environment | Explained the CLI is a standalone program, not a conda package; VS Code had to be restarted to reload PATH | Accepted (setup) | `gcloud config get-value project` printed `rag-project-513902` |
| 18 | Asked where to put our project id in the deploy scripts | Assumed the Gemini key's AI Studio project (`gen-lang-client-…`) was the deployment project | Rejected (AI error) | We identified the real project, `rag-project-513902`, from the AI Studio keys page and `gcloud init`'s project list |
| 19 | The deployment's first test trace was missing from Langfuse | Suggested searching by trace id and sending a fresh query | Accepted (debugging) | Later cloud queries appeared in Langfuse tagged `api`, with the full span tree |
| 20 | Asked whether the Cloud Run service must be deleted | Said it was optional: keep it through grading, since it costs almost nothing idle | Accepted | Service kept online for grading |
| 21 | Asked for a README rewrite | Rewrote the README from our run outputs, `metadata.jsonl` and the deployment details | Accepted with our edits | Numbers checked against our terminal output and Langfuse; team details added by us |
| 22 | Asked for a draft of the final report, then a Word copy of it | Drafted a report from our run outputs and exported it to `.docx` | Rejected (not used) | Our submitted report (`docs/RAG-System-Final-Report.pdf`) was written by Kunaal Atchamah instead |


## Work completed without AI assistance

- Choosing the domain and selecting the 57 source pages in `data/urls.txt`.
- Creating the Gemini, Langfuse and Google Cloud accounts; GCP project setup, billing, and
  installing and logging in to the Google Cloud CLI.
- Running every command: document collection, indexing, retrieval checks, evaluations and
  deployment. No output in this repository or our report is fabricated.
- Checking reference answers against the saved pages, and the decisions to keep 15 questions
  and to switch the judge model.
- The final report and presentation in `docs/`, and all screenshots and the interpretation of
  results.