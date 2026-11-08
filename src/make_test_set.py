"""Phase 5 — Draft test questions from our own chunks.

Picks chunks spread across your documents, asks Gemini to write one specific
question + short answer per chunk, and saves them to eval/test_set_draft.json
with the correct expected_doc_ids already filled in.

    python -m src.make_test_set --n 30

IMPORTANT: these are drafts. Read every one, rewrite questions so they sound like
a real user (not "according to the passage..."), fix the answers, delete weak ones,
add a few hand-written questions of your own and 3–5 UNANSWERABLE ones (the
template entries at the end), then save the file as eval/test_set.json.
"""
import argparse
import json
import random
import re
import time

from src.config import EVAL_DIR, INDEX_DIR, JUDGE_MODEL

PROMPT = """Write ONE question that a real user of this document collection might ask,
which is answered by the passage below, plus a short reference answer (1–3 sentences)
taken only from the passage.

Rules: the question must be specific and self-contained (never mention "the passage",
"the text" or "the document"); it must not be answerable by a yes/no; prefer facts,
definitions, numbers, steps or reasons stated in the passage.

Document title: {title}

PASSAGE:
{text}

Respond as JSON: {{"question": "...", "answer": "..."}}"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=30, help="number of questions to draft")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--min-words", type=int, default=120, help="skip very short chunks")
    args = ap.parse_args()

    from google import genai
    from google.genai import types
    client = genai.Client()

    chunks = [json.loads(l) for l in (INDEX_DIR / "chunks.jsonl").read_text().splitlines() if l]
    chunks = [c for c in chunks if c["n_words"] >= args.min_words]
    rng = random.Random(args.seed)
    by_doc = {}
    for c in chunks:
        by_doc.setdefault(c["doc_id"], []).append(c)
    docs = list(by_doc)
    rng.shuffle(docs)
    # round-robin over documents so questions cover as many docs as possible
    picked = []
    while len(picked) < args.n and any(by_doc.values()):
        for d in docs:
            if by_doc[d] and len(picked) < args.n:
                picked.append(by_doc[d].pop(rng.randrange(len(by_doc[d]))))

    config = types.GenerateContentConfig(temperature=0.7, response_mime_type="application/json")
    drafts = []
    for i, c in enumerate(picked, 1):
        for attempt in range(4):
            try:
                resp = client.models.generate_content(
                    model=JUDGE_MODEL, config=config,
                    contents=PROMPT.format(title=c["title"], text=c["text"]))
                m = re.search(r"\{.*\}", resp.text or "", re.S)
                data = json.loads(m.group(0))
                break
            except Exception as e:
                if attempt == 3:
                    print(f"  ✗ skipped {c['chunk_id']}: {str(e)[:80]}")
                    data = None
                else:
                    time.sleep(2 ** attempt * 3)
        if not data:
            continue
        drafts.append({"id": f"q{i:03d}", "question": data["question"],
                       "expected_doc_ids": [c["doc_id"]],
                       "reference_answer": data["answer"], "category": "factual",
                       "source_chunk_id": c["chunk_id"], "reviewed": False})
        print(f"  ✓ q{i:03d} ({c['title'][:40]}): {data['question'][:70]}")

    for j in range(1, 4):
        drafts.append({"id": f"u{j:03d}",
                       "question": "TODO: a question on your topic that the documents do NOT answer",
                       "expected_doc_ids": [],
                       "reference_answer": "The documents do not contain this information.",
                       "category": "unanswerable", "reviewed": False})

    out = EVAL_DIR / "test_set_draft.json"
    EVAL_DIR.mkdir(exist_ok=True)
    out.write_text(json.dumps(drafts, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nWrote {len(drafts)} drafts to {out}\n→ Review/edit them, then save as "
          f"eval/test_set.json")


if __name__ == "__main__":
    main()
