"""Phase 1 — Spot-check the cleaned documents.

Prints corpus statistics, flags documents that look suspicious, and shows the
start of N random documents so you can eyeball the cleaning quality.

    python -m src.check_docs            # 10 random samples
    python -m src.check_docs --n 5 --chars 1500
"""
import argparse
import json
import random
import statistics

from src.config import METADATA_FILE, PROCESSED_DIR


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=10, help="number of random docs to show")
    ap.add_argument("--chars", type=int, default=800, help="characters to show per doc")
    ap.add_argument("--seed", type=int, default=None)
    args = ap.parse_args()

    docs = [json.loads(l) for l in METADATA_FILE.read_text(encoding="utf-8").splitlines() if l]
    words = [d["n_words"] for d in docs]
    # document num changed for testing
    print(f"Documents: {len(docs)}   (need ≥ 50)")
    print(f"Words: total {sum(words):,} | min {min(words)} | median {int(statistics.median(words))}"
          f" | max {max(words)}")
    print("By type:", {t: sum(d["source_type"] == t for d in docs)
                       for t in sorted({d["source_type"] for d in docs})})

    # Heuristic red flags worth a manual look
    print("\nPossible problems:")
    flagged = 0
    for d in docs:
        text = (PROCESSED_DIR / f"{d['doc_id']}.txt").read_text(encoding="utf-8")
        alpha_ratio = sum(c.isalpha() or c.isspace() for c in text) / max(len(text), 1)
        lines = [l for l in text.split("\n") if l.strip()]
        short_line_ratio = sum(len(l) < 25 for l in lines) / max(len(lines), 1)
        issues = []
        if alpha_ratio < 0.80:
            issues.append(f"lots of symbols/numbers ({alpha_ratio:.0%} letters)")
        if short_line_ratio > 0.5:
            issues.append(f"{short_line_ratio:.0%} very short lines (menus? tables?)")
        if d["n_words"] > 20000:
            issues.append("very long — check it's one document")
        if issues:
            flagged += 1
            print(f"  • {d['doc_id']}: {'; '.join(issues)}")
    if not flagged:
        print("  none detected")

    rng = random.Random(args.seed)
    print(f"\n{'=' * 70}\nRandom sample of {min(args.n, len(docs))} documents\n{'=' * 70}")
    for d in rng.sample(docs, min(args.n, len(docs))):
        text = (PROCESSED_DIR / f"{d['doc_id']}.txt").read_text(encoding="utf-8")
        print(f"\n### {d['title']}\n    {d['source']}  ·  {d['n_words']} words\n")
        print(text[: args.chars] + ("…" if len(text) > args.chars else ""))


if __name__ == "__main__":
    main()
