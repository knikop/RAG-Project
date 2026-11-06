"""Phase 6 — Fetch the FAISS index from Cloud Storage.

Bucket layout (the deploy script uploads these with `gcloud storage rsync`):
    gs://<bucket>/documents/raw/...        original documents (PDF, md, txt, html)
    gs://<bucket>/documents/processed/...  cleaned text + metadata.jsonl
    gs://<bucket>/index/faiss.index        ← the API downloads these three files
    gs://<bucket>/index/chunks.jsonl
    gs://<bucket>/index/index_info.json

On Cloud Run the API calls download_index() at startup, authenticated as the
service's service account (needs roles/storage.objectViewer on the bucket).

Manual test (needs `gcloud auth application-default login`):
    python -m src.gcs_sync --bucket YOUR-BUCKET --dest index_from_gcs
"""
import argparse
import time
from pathlib import Path

from src.config import GCS_BUCKET, GCS_INDEX_PREFIX, INDEX_DIR

INDEX_FILES = ("faiss.index", "chunks.jsonl", "index_info.json")


def download_index(bucket: str = GCS_BUCKET, prefix: str = GCS_INDEX_PREFIX,
                   dest: Path = INDEX_DIR, client=None) -> Path:
    from google.cloud import storage
    client = client or storage.Client()
    t0 = time.perf_counter()
    dest.mkdir(parents=True, exist_ok=True)
    b = client.bucket(bucket)
    total = 0
    for name in INDEX_FILES:
        blob = b.blob(f"{prefix}/{name}")
        target = dest / name
        tmp = target.with_suffix(target.suffix + ".part")
        try:
            blob.download_to_filename(str(tmp))
        except Exception as e:
            tmp.unlink(missing_ok=True)
            raise RuntimeError(
                f"Could not download gs://{bucket}/{prefix}/{name}: {e}\n"
                "→ Did you upload the index (deploy script), and does the Cloud Run "
                "service account have Storage Object Viewer on the bucket?") from e
        tmp.replace(target)  # only replace once the download finished
        total += target.stat().st_size
    print(f"Downloaded index from gs://{bucket}/{prefix}/ "
          f"({total / 1e6:.1f} MB in {time.perf_counter() - t0:.1f}s)")
    return dest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bucket", default=GCS_BUCKET, required=not GCS_BUCKET)
    ap.add_argument("--prefix", default=GCS_INDEX_PREFIX)
    ap.add_argument("--dest", default=str(INDEX_DIR))
    args = ap.parse_args()
    download_index(args.bucket.removeprefix("gs://").strip("/"), args.prefix, Path(args.dest))


if __name__ == "__main__":
    main()
