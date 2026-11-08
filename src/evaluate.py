"""Phase 5 — Evaluation.

Three commands (run from the project root):

  python -m src.evaluate retrieval --k 1 3 5 10
      Retrieval quality only (cheap: one embedding per question, no Gemini
      generation). Hit Rate@k, MRR@k and Recall@k against expected_doc_ids.

  python -m src.evaluate full --k 5
      Full RAG run on every test question + LLM-as-a-judge scoring of each answer
      (faithfulness, relevance, correctness), plus retrieval Hit/MRR.
      With Langfuse keys set, this uploads the test set as a Langfuse Dataset and
      runs it as a Langfuse Experiment, so every answer is a trace with scores
      attached and runs can be compared side by side in the Langfuse UI.
      Add --local to skip Langfuse.

  python -m src.evaluate upload
      Only sync eval/test_set.json to the Langfuse Dataset.

Every run saves eval/results/<run>.json and appends a row to
eval/results/summary.md — that table goes straight into the report.

Comparing configurations (good for the report):
  python -m src.evaluate full --k 3 5 10            # one run per k
  CHUNK_SIZE_WORDS=300 INDEX_DIR=index_300 python -m src.ingest
  INDEX_DIR=index_300 python -m src.evaluate full --k 5
"""
import argparse
import asyncio
import json
import re
import statistics
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

from src.config import EVAL_DIR, INDEX_DIR, JUDGE_MODEL, LANGFUSE_DATASET, METADATA_FILE
from src.tracing import ENABLED as LANGFUSE_ENABLED
from src.tracing import flush, langfuse

TEST_SET = EVAL_DIR / "test_set.json"
RESULTS_DIR = EVAL_DIR / "results"
SUMMARY_MD = RESULTS_DIR / "summary.md"


# ===========================================================================
# Test set
# ===========================================================================
def load_test_set(path=TEST_SET, limit: int | None = None) -> list[dict]:
    items = json.loads(path.read_text(encoding="utf-8"))
    known = set()
    if METADATA_FILE.exists():
        known = {json.loads(l)["doc_id"] for l in METADATA_FILE.read_text().splitlines() if l}
    problems = []
    for it in items:
        it.setdefault("expected_doc_ids", [])
        it.setdefault("reference_answer", "")
        if not it.get("id") or not it.get("question"):
            problems.append(f"item without id/question: {it}")
        for d in it["expected_doc_ids"]:
            if known and d not in known:
                problems.append(f"{it.get('id')}: unknown doc_id '{d}'")
        if "TODO" in it["question"] or "TODO" in it["reference_answer"]:
            problems.append(f"{it.get('id')}: still contains TODO")
    if problems:
        print("⚠ Test set problems:\n  " + "\n  ".join(problems[:20]))
    return items[:limit] if limit else items


# ===========================================================================
# Retrieval metrics
# ===========================================================================
def retrieval_metrics(ranked_doc_ids: list[str], expected: list[str], k: int) -> dict | None:
    """Metrics over the top-k retrieved CHUNKS (what the LLM actually sees).
    hit    = 1 if any top-k chunk comes from an expected document
    rr     = 1 / rank of the first relevant chunk (0 if none in top-k)  → mean = MRR
    recall = share of expected documents that appear in the top-k
    Returns None for questions with no expected doc (e.g. unanswerable ones)."""
    if not expected:
        return None
    top = ranked_doc_ids[:k]
    exp = set(expected)
    first = next((i for i, d in enumerate(top, 1) if d in exp), None)
    return {"hit": 1.0 if first else 0.0,
            "rr": 1.0 / first if first else 0.0,
            "recall": len(exp & set(top)) / len(exp)}


def mean(values) -> float | None:
    values = [v for v in values if v is not None]
    return round(statistics.mean(values), 3) if values else None


def run_retrieval(args):
    from src.retriever import Retriever
    items = load_test_set(limit=args.limit)
    retriever = Retriever()
    max_k = max(args.k)
    print(f"Retrieval eval: {len(items)} questions, k={args.k}, {retriever.info['embedder']}")

    per_question = []
    for it in items:
        hits = retriever.search(it["question"], k=max_k)
        ranked = [h["doc_id"] for h in hits]
        row = {"id": it["id"], "question": it["question"], "expected": it["expected_doc_ids"],
               "retrieved": ranked, "scores": [h["score"] for h in hits]}
        for k in args.k:
            row[f"k{k}"] = retrieval_metrics(ranked, it["expected_doc_ids"], k)
        per_question.append(row)

    info = retriever.info
    run_name = args.run_name or f"retrieval-c{info['chunk_size_words']}-{stamp()}"
    summary = []
    print(f"\n| k | Hit Rate@k | MRR@k | Recall@k |\n|---|---|---|---|")
    for k in args.k:
        m = [r[f"k{k}"] for r in per_question if r[f"k{k}"]]
        s = {"k": k, "hit_rate": mean(x["hit"] for x in m), "mrr": mean(x["rr"] for x in m),
             "recall": mean(x["recall"] for x in m), "n": len(m)}
        summary.append(s)
        print(f"| {k} | {s['hit_rate']} | {s['mrr']} | {s['recall']} |")

    misses = [r for r in per_question if r[f"k{max_k}"] and not r[f"k{max_k}"]["hit"]]
    if misses:
        print(f"\nMissed at k={max_k} (worth inspecting):")
        for r in misses:
            print(f"  • {r['id']}: {r['question'][:70]}  → got {r['retrieved'][:3]}")

    save_results(run_name, {"type": "retrieval", "index": info, "summary": summary,
                            "questions": per_question})
    append_summary("Retrieval", ["run", "date", "embedder", "chunk words", "k", "n",
                                 "Hit Rate@k", "MRR@k", "Recall@k"],
                   [[run_name, today(), info["embedder"], info["chunk_size_words"], s["k"],
                     s["n"], s["hit_rate"], s["mrr"], s["recall"]] for s in summary])


# ===========================================================================
# LLM-as-a-judge
# ===========================================================================
JUDGE_INSTRUCTIONS = """You are a strict evaluator of a retrieval-augmented QA system.
You get a QUESTION, the CONTEXT passages the system retrieved, the system's ANSWER,
and a REFERENCE answer written by a human. Score each criterion from 1 (worst) to 5 (best):

- faithfulness: Is every claim in the ANSWER supported by the CONTEXT? Penalize any
  claim not found in the context, even if true. A correct "I don't know" when the
  context lacks the answer is fully faithful (5).
- relevance: Does the ANSWER directly address the QUESTION (not off-topic or padded)?
- correctness: Does the ANSWER agree with the REFERENCE answer on the key facts?
  If the REFERENCE says the information is not in the documents, the correct
  behaviour is to say "I don't know" (5); inventing an answer scores 1.

Be concise in the reasons (one sentence each). Respond with JSON only."""

JUDGE_SCHEMA = {
    "type": "object",
    "properties": {
        "faithfulness": {"type": "integer", "minimum": 1, "maximum": 5},
        "faithfulness_reason": {"type": "string"},
        "relevance": {"type": "integer", "minimum": 1, "maximum": 5},
        "relevance_reason": {"type": "string"},
        "correctness": {"type": "integer", "minimum": 1, "maximum": 5},
        "correctness_reason": {"type": "string"},
    },
    "required": ["faithfulness", "faithfulness_reason", "relevance", "relevance_reason",
                 "correctness", "correctness_reason"],
}

GEMINI_TIMEOUT_MS = 90_000  # a stalled Gemini call fails after 90 s instead of hanging forever


def gemini_client():
    """Gemini client with a request timeout (the SDK default is to wait forever)."""
    from google import genai
    from google.genai import types
    return genai.Client(http_options=types.HttpOptions(timeout=GEMINI_TIMEOUT_MS))


_judge_client = None


def judge(question: str, answer: str, contexts: list[str], reference: str,
          client=None, model: str = JUDGE_MODEL) -> dict:
    global _judge_client
    from google.genai import types
    if client is None:
        if _judge_client is None:
            _judge_client = gemini_client()
        client = _judge_client
    ctx = "\n\n".join(f"[{i}] {c}" for i, c in enumerate(contexts, 1)) or "(none)"
    prompt = (f"QUESTION:\n{question}\n\nCONTEXT:\n{ctx}\n\nANSWER:\n{answer}\n\n"
              f"REFERENCE:\n{reference or '(none provided)'}")
    config = types.GenerateContentConfig(
        system_instruction=JUDGE_INSTRUCTIONS, temperature=0.0,
        response_mime_type="application/json", response_json_schema=JUDGE_SCHEMA)
    for attempt in range(5):
        try:
            resp = client.models.generate_content(model=model, contents=prompt, config=config)
            text = resp.text or ""
            match = re.search(r"\{.*\}", text, re.S)
            data = json.loads(match.group(0) if match else text)
            return {k: data.get(k) for k in JUDGE_SCHEMA["properties"]}
        except Exception as e:
            retryable = any(c in str(e) for c in ("429", "500", "503", "504", "RESOURCE_EXHAUSTED",
                                                  "DEADLINE_EXCEEDED"))
            if attempt == 4 or not (retryable or isinstance(e, json.JSONDecodeError)):
                print(f"    judge failed: {str(e)[:120]}")
                return {}
            time.sleep(2 ** attempt * 3)


# ===========================================================================
# Full RAG evaluation (task + evaluators, Langfuse experiment format)
# ===========================================================================
def _field(item, name):
    """Works for both local dicts and Langfuse DatasetItem objects."""
    return item[name] if isinstance(item, dict) else getattr(item, name)


class Progress:
    """Prints one line per finished step so long runs never look frozen."""

    def __init__(self, total: int):
        self.total, self.answered, self.judged = total, 0, 0
        self.t0, self.lock = time.perf_counter(), threading.Lock()

    def log(self, kind: str, qid: str, detail: str):
        with self.lock:
            if kind == "answered":
                self.answered += 1
                n = self.answered
            else:
                self.judged += 1
                n = self.judged
            print(f"  [{n:>2}/{self.total}] {kind:<8} {qid:<6} {detail}  "
                  f"({time.perf_counter() - self.t0:.0f}s elapsed)", flush=True)


def _item_id(item):
    meta = _field(item, "metadata") or {}
    return meta.get("id", "?") if isinstance(meta, dict) else "?"


def make_task(rag, k: int, progress: Progress | None = None):
    def task(*, item, **kwargs):
        question = _field(item, "input")["question"]
        t0 = time.perf_counter()
        r = rag.answer(question, top_k=k, tags=["eval", f"k{k}"], trace_name=None)
        if progress:
            progress.log("answered", _item_id(item), f"in {time.perf_counter() - t0:.1f}s")
        return {"answer": r["answer"],
                "retrieved_doc_ids": [s["doc_id"] for s in r["sources"]],
                "contexts": r.pop("_contexts"),
                "latency_ms": r["latency_ms"]["total"],
                "tokens": r["usage"]["total"]}
    return task


def make_evaluators(k: int, progress: Progress | None = None):
    from langfuse import Evaluation

    def retrieval_eval(*, input, output, expected_output, metadata, **kwargs):
        m = retrieval_metrics(output["retrieved_doc_ids"], expected_output.get("doc_ids", []), k)
        if m is None:
            return []
        return [Evaluation(name="hit_rate", value=m["hit"]),
                Evaluation(name="mrr", value=round(m["rr"], 3)),
                Evaluation(name="recall", value=round(m["recall"], 3))]

    def judge_eval(*, input, output, expected_output, metadata, **kwargs):
        t0 = time.perf_counter()
        j = judge(input["question"], output["answer"], output["contexts"],
                  expected_output.get("reference_answer", ""))
        if progress:
            scores = " ".join(f"{n[:4]}={j.get(n)}" for n in
                              ("faithfulness", "relevance", "correctness")) if j else "FAILED"
            qid = metadata.get("id", "?") if isinstance(metadata, dict) else "?"
            progress.log("judged", qid, f"{scores} in {time.perf_counter() - t0:.1f}s")
        return [Evaluation(name=n, value=j[n], comment=j.get(f"{n}_reason"))
                for n in ("faithfulness", "relevance", "correctness") if j.get(n) is not None]

    def latency_eval(*, output, **kwargs):
        return Evaluation(name="latency_ms", value=output["latency_ms"])

    return [retrieval_eval, judge_eval, latency_eval]


def in_thread(fn):
    """Langfuse runs plain (sync) functions directly on its event loop, one at a time.
    Wrapping them as async + thread lets --concurrency questions run in parallel
    (the tracing context is copied into the thread, so traces still nest correctly)."""
    async def wrapper(**kwargs):
        return await asyncio.to_thread(fn, **kwargs)
    return wrapper


METRICS = ["hit_rate", "mrr", "recall", "faithfulness", "relevance", "correctness", "latency_ms"]


def run_evaluators_avg(*, item_results, **kwargs):
    """Run-level scores: average of every item-level metric (shown on the run in Langfuse)."""
    from langfuse import Evaluation
    out = []
    for name in METRICS:
        vals = [e.value for r in item_results for e in r.evaluations if e.name == name]
        if vals:
            out.append(Evaluation(name=f"avg_{name}", value=round(statistics.mean(vals), 3)))
    return out


def to_langfuse_items(items):
    return [{"input": {"question": it["question"]},
             "expected_output": {"doc_ids": it["expected_doc_ids"],
                                 "reference_answer": it["reference_answer"]},
             "metadata": {"id": it["id"], "category": it.get("category", "")}}
            for it in items]


def upload_dataset(items, name=LANGFUSE_DATASET):
    """Create/update the Langfuse Dataset. Item ids are derived from the test-set id,
    so re-uploading updates items instead of duplicating them."""
    try:
        langfuse.create_dataset(name=name, description="RAG test questions (eval/test_set.json)")
    except Exception as e:
        if "exist" not in str(e).lower():
            print(f"  (create_dataset: {str(e)[:100]})")
    for it, lf_item in zip(items, to_langfuse_items(items)):
        langfuse.create_dataset_item(
            dataset_name=name, id=str(uuid.uuid5(uuid.NAMESPACE_URL, f"{name}/{it['id']}")),
            **lf_item)
    flush()
    print(f"Uploaded {len(items)} items to Langfuse dataset '{name}'")


def run_local(items, task, evaluators, concurrency):
    """Same flow as a Langfuse experiment, without Langfuse."""
    from langfuse import Evaluation  # noqa: F401  (evaluators return these objects)

    class R:  # mimics ExperimentItemResult
        def __init__(self, item, output, evaluations):
            self.item, self.output, self.evaluations, self.trace_id = item, output, evaluations, None

    def one(lf_item):
        out = task(item=lf_item)
        evs = []
        for ev in evaluators:
            res = ev(input=lf_item["input"], output=out,
                     expected_output=lf_item["expected_output"], metadata=lf_item["metadata"])
            evs.extend(res if isinstance(res, list) else [res])
        return R(lf_item, out, evs)

    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        return list(pool.map(one, to_langfuse_items(items)))


def run_full(args):
    from src.rag import RAGPipeline
    items = load_test_set(limit=args.limit)
    rag = RAGPipeline(client=gemini_client())
    if hasattr(rag.retriever.embedder, "client"):  # same timeout for query embeddings
        rag.retriever.embedder.client = gemini_client()
    use_langfuse = LANGFUSE_ENABLED and not args.local
    if not use_langfuse:
        print("Running locally (no Langfuse)" + ("" if LANGFUSE_ENABLED else
                                                 " — Langfuse keys not set"))
    elif not args.limit:
        upload_dataset(items)

    info = rag.retriever.info
    for k in args.k:
        run_name = args.run_name or f"k{k}-c{info['chunk_size_words']}-{rag.model}-{stamp()}"
        if len(args.k) > 1 and args.run_name:
            run_name = f"{args.run_name}-k{k}"
        print(f"\n=== Run {run_name}: {len(items)} questions, top_k={k} ===")
        print(f"Each question: answer with {rag.model}, then grade with {JUDGE_MODEL}. "
              f"{args.concurrency} at a time.", flush=True)
        progress = Progress(len(items))
        task, evaluators = make_task(rag, k, progress), make_evaluators(k, progress)
        meta = {"top_k": str(k), "model": rag.model, "judge": JUDGE_MODEL,
                "embedder": info["embedder"], "chunk_size_words": str(info["chunk_size_words"]),
                "index_dir": INDEX_DIR.name}

        experiment_url = None
        if use_langfuse:
            exp_kwargs = dict(name="rag-eval", run_name=run_name, task=in_thread(task),
                              evaluators=[in_thread(e) for e in evaluators],
                              run_evaluators=[run_evaluators_avg],
                              max_concurrency=args.concurrency, metadata=meta,
                              description=f"top_k={k}, model={rag.model}")
            if args.limit:  # quick test on a subset: don't touch the stored dataset
                result = langfuse.run_experiment(data=to_langfuse_items(items), **exp_kwargs)
            else:
                result = langfuse.get_dataset(LANGFUSE_DATASET).run_experiment(**exp_kwargs)
            item_results = result.item_results
            experiment_url = getattr(result, "experiment_url", None)
            flush()
        else:
            item_results = run_local(items, task, evaluators, args.concurrency)

        summary = summarize(item_results)
        print_summary(summary)
        if experiment_url:
            print(f"Langfuse: {experiment_url}")
        save_results(run_name, {
            "type": "full", "config": meta, "summary": summary, "langfuse_url": experiment_url,
            "questions": [{
                "id": (_field(r.item, "metadata") or {}).get("id"),
                "question": _field(r.item, "input")["question"],
                "answer": (r.output or {}).get("answer"),
                "retrieved_doc_ids": (r.output or {}).get("retrieved_doc_ids"),
                "expected_doc_ids": _field(r.item, "expected_output").get("doc_ids"),
                "scores": {e.name: e.value for e in r.evaluations},
                "judge_comments": {e.name: e.comment for e in r.evaluations if e.comment},
                "trace_id": r.trace_id,
            } for r in item_results]})
        append_summary("Full RAG", ["run", "date", "model", "chunk words", "k", "n",
                                    "Hit@k", "MRR", "Faithfulness /5", "Relevance /5",
                                    "Correctness /5", "Latency ms", "Tokens"],
                       [[run_name, today(), rag.model, info["chunk_size_words"], k,
                         summary["n"] if summary["judged"] == summary["n"]
                         else f"{summary['n']} (judged {summary['judged']})",
                         summary["hit_rate"], summary["mrr"],
                         summary["faithfulness"], summary["relevance"],
                         summary["correctness"], summary["latency_ms"], summary["tokens"]]])


def summarize(item_results) -> dict:
    s = {"n": len(item_results)}
    for name in METRICS:
        s[name] = mean(e.value for r in item_results for e in r.evaluations if e.name == name)
    s["tokens"] = mean((r.output or {}).get("tokens") for r in item_results)
    s["errors"] = sum(1 for r in item_results if not r.output)
    s["judged"] = sum(1 for r in item_results
                      if any(e.name == "faithfulness" for e in r.evaluations))
    return s


def print_summary(s):
    print(f"\n  questions      {s['n']}  (answer errors: {s['errors']}, "
          f"judged: {s['judged']}/{s['n']})")
    for name in METRICS + ["tokens"]:
        print(f"  {name:<14} {s[name]}")
    if s["judged"] < s["n"]:
        print(f"\n⚠ Only {s['judged']} of {s['n']} answers were graded by the judge, so "
              "faithfulness/relevance/correctness\n  are averages of those few. Usually a "
              "Gemini quota limit: see the README's troubleshooting table.")


# ===========================================================================
# Output helpers
# ===========================================================================
def stamp():
    return datetime.now().strftime("%Y%m%d-%H%M")


def today():
    return datetime.now().strftime("%Y-%m-%d")


def save_results(run_name, data):
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    path = RESULTS_DIR / f"{run_name}.json"
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved {path.relative_to(EVAL_DIR.parent)}")


def append_summary(section, header, rows):
    """Append rows to eval/results/summary.md, one Markdown table per section."""
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    text = SUMMARY_MD.read_text(encoding="utf-8") if SUMMARY_MD.exists() else "# Evaluation results\n"
    title = f"## {section}"
    line = lambda cells: "| " + " | ".join("" if c is None else str(c) for c in cells) + " |"
    new_rows = "\n".join(line(r) for r in rows)
    if title not in text:
        text += f"\n{title}\n\n{line(header)}\n{line(['---'] * len(header))}\n{new_rows}\n"
    else:
        start = text.index(title)
        nxt = text.find("\n## ", start + 1)
        end = len(text) if nxt == -1 else nxt
        block = text[start:end].rstrip("\n") + "\n" + new_rows + "\n"
        text = text[:start] + block + text[end:]
    SUMMARY_MD.write_text(text, encoding="utf-8")
    print(f"Updated {SUMMARY_MD.relative_to(EVAL_DIR.parent)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("retrieval", "full"):
        p = sub.add_parser(name)
        p.add_argument("--k", type=int, nargs="+",
                       default=[1, 3, 5, 10] if name == "retrieval" else [5])
        p.add_argument("--limit", type=int, help="only the first N questions (quick test)")
        p.add_argument("--run-name")
        if name == "full":
            p.add_argument("--local", action="store_true", help="don't use Langfuse")
            p.add_argument("--concurrency", type=int, default=2,
                           help="parallel questions (keep low on the free tier)")
    sub.add_parser("upload")
    args = ap.parse_args()

    if args.cmd == "retrieval":
        run_retrieval(args)
    elif args.cmd == "full":
        run_full(args)
    elif args.cmd == "upload":
        if not LANGFUSE_ENABLED:
            raise SystemExit("Set LANGFUSE_PUBLIC_KEY / LANGFUSE_SECRET_KEY in .env first.")
        upload_dataset(load_test_set())


if __name__ == "__main__":
    main()
