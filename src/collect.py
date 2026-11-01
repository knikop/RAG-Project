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


# --------------------------------------------------------------------------
# Cleaning helpers
# --------------------------------------------------------------------------
def clean_text(text: str) -> str:
    """Normalize whitespace and remove common extraction junk."""
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("­", "")
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)          # re-join words hyphenated across lines
    lines = []
    for line in text.split("\n"):
        line = re.sub(r"[ \t]+", " ", line).strip()
        if re.fullmatch(r"(page\s*)?\d+(\s*(of|/)\s*\d+)?", line, re.I):
            continue                                       # bare page numbers
        lines.append(line)
    text = "\n".join(lines)
    # Join lines broken mid-sentence (typical for PDFs): a line not ending in
    # punctuation followed by a line starting lowercase.
    text = re.sub(r"(?<=[^\n.!?:;])\n(?=[a-z(])", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)                 # max one blank line
    return text.strip()


def strip_markdown(md: str) -> str:
    """Keep headings and text, drop images, link URLs, HTML tags and front matter."""
    md = re.sub(r"\A---\n.*?\n---\n", "", md, flags=re.S)  # YAML front matter
    md = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", md)           # images
    md = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", md)       # [text](url) -> text
    md = re.sub(r"<[^>]+>", "", md)                        # inline HTML
    md = re.sub(r"^\s*[-*_]{3,}\s*$", "", md, flags=re.M)  # horizontal rules
    md = re.sub(r"(\*\*|__)(.+?)\1", r"\2", md)            # bold
    return md


def remove_repeated_lines(pages: list[str], threshold: float = 0.5, edge: int = 3) -> list[str]:
    """Drop running headers/footers: lines within the first/last `edge` lines of a
    page that recur (ignoring digits, e.g. page numbers) on > `threshold` of pages."""
    if len(pages) < 3:
        return pages
    norm = lambda s: re.sub(r"\d+", "#", s.strip().lower())
    split = [[l for l in p.split("\n") if l.strip()] for p in pages]
    counts = Counter()
    for lines in split:
        counts.update({norm(l) for l in lines[:edge] + lines[-edge:]})
    repeated = {l for l, c in counts.items() if c / len(pages) > threshold}
    cleaned = []
    for lines in split:
        keep = [l for i, l in enumerate(lines)
                if not ((i < edge or i >= len(lines) - edge) and norm(l) in repeated)]
        cleaned.append("\n".join(keep))
    return cleaned


def title_from_text(text: str, fallback: str) -> str:
    for line in text.split("\n"):
        line = line.lstrip("# ").strip()
        if 3 <= len(line) <= 120:
            return line
    return fallback


# --------------------------------------------------------------------------
# Loaders: each returns (text, title_or_None, date_or_None)
# --------------------------------------------------------------------------
def load_pdf(path: Path):
    reader = PdfReader(str(path))
    pages = [page.extract_text() or "" for page in reader.pages]
    pages = remove_repeated_lines(pages)
    meta = reader.metadata or {}
    title = (meta.get("/Title") or "").strip() or None
    # Ignore placeholder titles that many PDF tools write ("untitled", "Microsoft Word - x.docx")
    if title and re.match(r"(untitled|microsoft (word|powerpoint)|document\d*$|.*\.(docx?|pptx?)$)",
                          title, re.I):
        title = None
    date = None
    raw_date = meta.get("/CreationDate") or ""
    if m := re.match(r"D:(\d{4})(\d{2})(\d{2})", str(raw_date)):
        date = f"{m[1]}-{m[2]}-{m[3]}"
    return "\n\n".join(pages), title, date


def load_markdown(path: Path):
    return strip_markdown(path.read_text(encoding="utf-8", errors="ignore")), None, None


def load_txt(path: Path):
    return path.read_text(encoding="utf-8", errors="ignore"), None, None


def extract_html(html: str, url: str | None = None):
    """Main-content extraction with trafilatura; BeautifulSoup as a fallback."""
    text = trafilatura.extract(html, url=url, include_comments=False, include_tables=True)
    meta = trafilatura.extract_metadata(html)
    title = meta.title if meta and meta.title else None
    date = meta.date if meta and meta.date else None
    if not text:  # fallback: strip obvious boilerplate tags and take the rest
        soup = BeautifulSoup(html, "html.parser")
        for tag in soup(["script", "style", "nav", "header", "footer", "aside", "form"]):
            tag.decompose()
        text = soup.get_text("\n")
        title = title or (soup.title.string.strip() if soup.title and soup.title.string else None)
    return text, title, date


def load_html(path: Path):
    return extract_html(path.read_text(encoding="utf-8", errors="ignore"))


LOADERS = {".pdf": load_pdf, ".md": load_markdown, ".markdown": load_markdown,
           ".txt": load_txt, ".html": load_html, ".htm": load_html}


def read_url_list() -> list[tuple[str, str | None]]:
    """data/urls.txt: one URL per line, optionally 'URL | Title'. '#' = comment."""
    if not URLS_FILE.exists():
        return []
    items = []
    for line in URLS_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        url, _, title = (p.strip() for p in line.partition("|"))
        items.append((url, title or None))
    return items


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------
def make_doc_id(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:50]
    return f"{slug}-{hashlib.md5(name.encode()).hexdigest()[:6]}"


def main():
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    for old in PROCESSED_DIR.glob("*.txt"):   # rebuild from scratch each run
        old.unlink()

    jobs = []  # (source_label, source_type, callable returning (text, title, date), title_hint)
    for path in sorted(RAW_DIR.rglob("*")):
        if path.is_file() and path.suffix.lower() in SUPPORTED:
            jobs.append((str(path.relative_to(RAW_DIR)), path.suffix.lower().lstrip("."),
                         lambda p=path: LOADERS[p.suffix.lower()](p), path.stem))
    for url, title_hint in read_url_list():
        def fetch(u=url):
            r = requests.get(u, headers=HEADERS, timeout=30)
            r.raise_for_status()
            return extract_html(r.text, url=u)
        jobs.append((url, "web", fetch, title_hint))

    if not jobs:
        print(f"No documents found. Put files in {RAW_DIR} or URLs in {URLS_FILE}.")
        return

    records, seen_hashes, skipped = [], set(), []
    for source, source_type, load, title_hint in jobs:
        try:
            raw_text, title, date = load()
        except Exception as e:  # keep going if one file is broken
            skipped.append((source, f"load error: {e}"))
            continue
        text = clean_text(raw_text or "")
        n_words = len(text.split())
        if n_words < MIN_DOC_WORDS:
            skipped.append((source, f"only {n_words} words (scanned PDF or empty page?)"))
            continue
        content_hash = hashlib.md5(text.encode()).hexdigest()
        if content_hash in seen_hashes:
            skipped.append((source, "duplicate content"))
            continue
        seen_hashes.add(content_hash)

        # Prefer an explicit title from urls.txt, then file metadata, then first line.
        title = (title_hint if source_type == "web" and title_hint else None) or title \
            or title_from_text(text, title_hint or source)
        doc_id = make_doc_id(source)
        (PROCESSED_DIR / f"{doc_id}.txt").write_text(text, encoding="utf-8")
        records.append({
            "doc_id": doc_id, "title": title, "source": source, "source_type": source_type,
            "date": date, "n_words": n_words,
            "collected_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        })
        print(f"  ✓ {doc_id}  ({n_words} words)  {title[:60]}")

    with METADATA_FILE.open("w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    print(f"\nSaved {len(records)} documents to {PROCESSED_DIR}")
    if skipped:
        print(f"Skipped {len(skipped)}:")
        for source, reason in skipped:
            print(f"  ✗ {source}: {reason}")
    if len(records) < 50:
        print(f"\n⚠ The assignment needs at least 50 documents — you have {len(records)}.")


if __name__ == "__main__":
    main()
