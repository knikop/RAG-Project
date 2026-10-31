"""Phase 1 — Document collection and cleaning.

Reads every supported file in data/raw/ (PDF, Markdown, TXT, HTML) plus any
URLs listed in data/urls.txt, cleans the text, and writes:

    data/processed/<doc_id>.txt     one clean text file per document
    data/processed/metadata.jsonl   one JSON line per document (title, source, date, ...)

Run from the project root:
    python -m src.collect
"""
import hashlib
import json
import re
import unicodedata
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import requests
import trafilatura
from bs4 import BeautifulSoup
from pypdf import PdfReader

from src.config import METADATA_FILE, MIN_DOC_WORDS, PROCESSED_DIR, RAW_DIR, URLS_FILE

SUPPORTED = {".pdf", ".md", ".markdown", ".txt", ".html", ".htm"}
HEADERS = {"User-Agent": "Mozilla/5.0 (student RAG project; educational use)"}

