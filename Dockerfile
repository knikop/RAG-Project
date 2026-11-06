# RAG API container for Google Cloud Run.
#
# The image holds only code. At startup the app downloads the FAISS index from
# Cloud Storage (GCS_BUCKET), so a rebuilt index only needs an upload + redeploy,
# not a new image. API keys come from Secret Manager as environment variables.
#
# Build locally (optional — the deploy script uses Cloud Build instead):
#   docker build -t rag-api .
#   docker run -p 8080:8080 --env-file .env -v "%cd%/index:/app/index" rag-api   (Windows cmd)

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PORT=8080

WORKDIR /app

# Install dependencies first: this layer is cached until requirements change.
COPY requirements-api.txt .
RUN pip install -r requirements-api.txt

# Application code
COPY src/ ./src/

# Run as a non-root user
RUN useradd --create-home --uid 10001 appuser && mkdir -p /app/index && chown -R appuser /app
USER appuser

EXPOSE 8080

# Cloud Run sets $PORT; shell form so the variable is expanded.
CMD exec uvicorn src.api:app --host 0.0.0.0 --port ${PORT} --workers 1 --timeout-keep-alive 30
