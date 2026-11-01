"""Phase 5 — Draft test questions from our own chunks (you then review them).

Picks chunks spread across our documents, asks Gemini to write one specific
question + short answer per chunk, and saves them to eval/test_set_draft.json
with the correct expected_doc_ids already filled in.

    python -m src.make_test_set --n 30

IMPORTANT: these are drafts. Read every one, rewrite questions so they sound like
a real user (not "according to the passage..."), fix the answers, delete weak ones,
add a few hand-written questions of your own and 3–5 UNANSWERABLE ones (the
template entries at the end), then save the file as eval/test_set.json.
A test set you checked by hand is what makes your evaluation numbers meaningful.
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

