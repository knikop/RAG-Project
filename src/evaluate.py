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
import json
import re
import statistics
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

