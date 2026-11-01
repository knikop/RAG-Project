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

# ---------------------------------------------------------------------------
# 1. System instructions — rules the model must follow, independent of the question
# ---------------------------------------------------------------------------
SYSTEM_INSTRUCTIONS = """You are a question-answering assistant for a document collection.

Rules:
- Answer ONLY with information found in the CONTEXT provided in the user message.
  Do not use outside knowledge, even if you know the answer.
- If the context does not contain the answer, reply exactly:
  "I don't know based on the available documents." Optionally add one sentence
  on what related information the context does contain.
- Cite the context passages you used with their numbers in square brackets,
  e.g. [1] or [2][4], right after the sentence they support.
- Be concise: a direct answer first, then supporting detail if useful.
  Use bullet points only for lists of items or steps.
- If passages disagree, say so and cite both."""

NO_ANSWER = "I don't know based on the available documents."


# ---------------------------------------------------------------------------
# 2 + 3. Retrieved context and user query
# ---------------------------------------------------------------------------
def build_context(hits: list[dict]) -> str:
    blocks = []
    for i, h in enumerate(hits, 1):
        header = f"[{i}] Title: {h['title']} | Source: {h['source']}"
        blocks.append(f"{header}\n{h['text'].strip()}")
    return "\n\n---\n\n".join(blocks)


def build_user_message(question: str, hits: list[dict]) -> str:
    return ("=== RETRIEVED CONTEXT ===\n"
            f"{build_context(hits) if hits else '(no relevant passages found)'}\n"
            "=== END OF CONTEXT ===\n\n"
            "=== USER QUERY ===\n"
            f"{question.strip()}")


def cited_numbers(answer: str, n_sources: int) -> set[int]:
    """Which [n] markers the model actually used (handles [1], [1][3] and [1, 3])."""
    nums = set()
    for group in re.findall(r"\[(\d+(?:\s*,\s*\d+)*)\]", answer):
        nums.update(int(n) for n in re.split(r"\s*,\s*", group))
    return {n for n in nums if 1 <= n <= n_sources}


# ---------------------------------------------------------------------------
# Pipeline
# ---------------------------------------------------------------------------
class RAGPipeline:
    def __init__(self, retriever: Retriever | None = None, client=None,
                 model: str = GEMINI_MODEL):
        self.retriever = retriever or Retriever()
        if client is None:
            from google import genai
            client = genai.Client()  # reads GEMINI_API_KEY
        self.client = client
        self.model = model

    # ---- retrieval -----------------------------------------------------
    def _embed_query(self, question: str):
        with observation("query-embedding", as_type="embedding", input=question,
                         model=self.retriever.info["embedder"]) as obs:
            vec = self.retriever.embedder.embed_query(question)
            obs.update(output={"dim": int(vec.shape[0])})
        return vec

    @observe(name="vector-search", capture_input=False, capture_output=False)
    def _vector_search(self, q_vec, k: int) -> list[dict]:
        hits = self.retriever.search_by_vector(q_vec, k)
        update_span(input={"top_k": k, "index_size": self.retriever.index.ntotal},
                    output=[{"chunk_id": h["chunk_id"], "score": h["score"]} for h in hits])
        return hits

    @observe(name="retrieval", as_type="retriever", capture_input=False, capture_output=False)
    def retrieve(self, question: str, k: int) -> list[dict]:
        hits = self._vector_search(self._embed_query(question), k)
        update_span(
            input={"query": question, "top_k": k},
            output=[{"rank": h["rank"], "score": h["score"], "doc_id": h["doc_id"],
                     "title": h["title"], "chunk_id": h["chunk_id"],
                     "text": h["text"][:500]} for h in hits],
            metadata={"embedder": self.retriever.info["embedder"],
                      "top_score": hits[0]["score"] if hits else None},
        )
        return hits

    # ---- generation ----------------------------------------------------
    @observe(name="gemini-generation", as_type="generation", capture_input=False,
             capture_output=False)
    def generate(self, question: str, hits: list[dict]) -> dict:
        from google.genai import types
        user_message = build_user_message(question, hits)
        params = {"temperature": TEMPERATURE, "max_output_tokens": MAX_OUTPUT_TOKENS}
        config = types.GenerateContentConfig(system_instruction=SYSTEM_INSTRUCTIONS, **params)

        response = None
        for attempt in range(5):  # retry rate limits / temporary server errors
            try:
                response = self.client.models.generate_content(
                    model=self.model, contents=user_message, config=config)
                break
            except Exception as e:
                if attempt == 4 or not any(c in str(e) for c in
                                           ("429", "500", "503", "RESOURCE_EXHAUSTED")):
                    raise
                time.sleep(2 ** attempt * 3)

        answer = (getattr(response, "text", None) or "").strip()
        finish = None
        if getattr(response, "candidates", None):
            finish = str(getattr(response.candidates[0], "finish_reason", "") or "")
        if not answer:  # blocked or empty
            answer = NO_ANSWER

        u = getattr(response, "usage_metadata", None)
        usage = {
            "input": getattr(u, "prompt_token_count", None) or 0,
            "output": getattr(u, "candidates_token_count", None) or 0,
            "reasoning": getattr(u, "thoughts_token_count", None) or 0,
        }
        usage["total"] = getattr(u, "total_token_count", None) or sum(usage.values())

        update_generation(
            model=self.model,
            model_parameters=params,
            input=[{"role": "system", "content": SYSTEM_INSTRUCTIONS},
                   {"role": "user", "content": user_message}],
            output=answer,
            usage_details={k: v for k, v in usage.items() if v},
            metadata={"finish_reason": finish, "n_context_chunks": len(hits)},
        )
        return {"answer": answer, "usage": usage, "finish_reason": finish}

    # ---- full pipeline -------------------------------------------------
    @observe(name="rag-query", capture_input=False, capture_output=False)
    def answer(self, question: str, top_k: int = DEFAULT_TOP_K,
               session_id: str | None = None, user_id: str | None = None,
               tags: list[str] | None = None, trace_name: str | None = "rag-query") -> dict:
        # trace_name=None keeps the parent's trace name (used inside Langfuse experiments)
        t0 = time.perf_counter()
        with propagate_attributes(trace_name=trace_name, session_id=session_id,
                                  user_id=user_id, tags=tags or ["rag"],
                                  metadata={"model": self.model, "top_k": str(top_k)}):
            hits = self.retrieve(question, top_k)
            t1 = time.perf_counter()
            gen = self.generate(question, hits)
            t2 = time.perf_counter()

        cited = cited_numbers(gen["answer"], len(hits))
        sources = [{
            "ref": i, "cited": i in cited, "score": h["score"],
            "doc_id": h["doc_id"], "title": h["title"], "source": h["source"],
            "chunk_id": h["chunk_id"], "snippet": " ".join(h["text"].split())[:300],
        } for i, h in enumerate(hits, 1)]
        result = {
            "question": question,
            "answer": gen["answer"],
            "sources": sources,
            "model": self.model,
            "top_k": top_k,
            "usage": gen["usage"],
            "latency_ms": {"retrieval": round((t1 - t0) * 1000, 1),
                           "generation": round((t2 - t1) * 1000, 1),
                           "total": round((t2 - t0) * 1000, 1)},
            "trace_id": current_trace_id(),
            # full chunk texts: used by evaluation (LLM judge), not returned by the API
            "_contexts": [h["text"] for h in hits],
        }
        # Root span input/output = what you see at the top of the trace in Langfuse
        update_span(input={"question": question, "top_k": top_k},
                    output={"answer": result["answer"],
                            "sources": [s["title"] for s in sources if s["cited"]]},
                    metadata={"latency_ms": result["latency_ms"]})
        return result


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def print_result(r: dict):
    print(f"\n{r['answer']}\n")
    print("Sources:")
    for s in r["sources"]:
        mark = "✓" if s["cited"] else " "
        print(f"  {mark} [{s['ref']}] {s['title']}  (score {s['score']:.3f}, {s['chunk_id']})")
    lat = r["latency_ms"]
    print(f"\n{lat['total']:.0f} ms total (retrieval {lat['retrieval']:.0f}, generation "
          f"{lat['generation']:.0f}) · {r['usage']['total']} tokens · {r['model']}")
    if url := trace_url(r["trace_id"]):
        print(f"Trace: {url}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("question", nargs="?")
    ap.add_argument("-k", type=int, default=DEFAULT_TOP_K)
    args = ap.parse_args()
    rag = RAGPipeline()
    try:
        if args.question:
            print_result(rag.answer(args.question, args.k, tags=["cli"]))
        else:
            while (q := input("\nQuestion (empty to quit): ").strip()):
                print_result(rag.answer(q, args.k, tags=["cli"]))
    finally:
        flush()  # send buffered traces before the script exits


if __name__ == "__main__":
    main()
