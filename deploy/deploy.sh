#!/usr/bin/env bash
# Upload documents + index to Cloud Storage, build with Cloud Build, deploy to
# Cloud Run, then test the live URL (macOS / Linux / Git Bash).
# Same steps as deploy.ps1.
#
#   ./deploy/deploy.sh PROJECT_ID [REGION]
#   SKIP_BUILD=1 ./deploy/deploy.sh PROJECT_ID     # only new index/settings
#   SKIP_UPLOAD=1 ./deploy/deploy.sh PROJECT_ID    # only new code
set -euo pipefail

PROJECT_ID="${1:?usage: $0 PROJECT_ID [REGION]}"
REGION="${2:-northamerica-northeast1}"
BUCKET="${BUCKET:-${PROJECT_ID}-rag-docs}"
REPO="${REPO:-rag-repo}"
SERVICE="${SERVICE:-rag-api}"
SA_NAME="${SA_NAME:-rag-api-sa}"
ENV_FILE="${ENV_FILE:-.env}"
TAG="${TAG:-$(date +%Y%m%d-%H%M%S)}"
QUESTION="${QUESTION:-What topics do these documents cover?}"
SA_EMAIL="${SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"
IMAGE_BASE="${REGION}-docker.pkg.dev/${PROJECT_ID}/${REPO}/${SERVICE}"

run() { echo "> gcloud $*" >&2; gcloud "$@"; }
exists() { gcloud "$@" >/dev/null 2>&1; }
env_val() {
  grep -E "^[[:space:]]*$1[[:space:]]*=" "$ENV_FILE" 2>/dev/null | tail -1 | cut -d= -f2- |
    tr -d '\r' | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//' -e 's/^"\(.*\)"$/\1/' -e "s/^'\(.*\)'$/\1/" || true
}

INDEX_DIR="$(env_val INDEX_DIR)"; INDEX_DIR="${INDEX_DIR:-index}"
if [[ "$(env_val EMBED_BACKEND)" == "local" ]]; then
  echo "EMBED_BACKEND=local is not supported in the container. Use gemini embeddings." >&2; exit 1
fi

if [[ -z "${SKIP_UPLOAD:-}" ]]; then
  echo -e "\n[1/4] Uploading documents + index to gs://$BUCKET"
  for f in faiss.index chunks.jsonl index_info.json; do
    [[ -f "$INDEX_DIR/$f" ]] || { echo "Missing $INDEX_DIR/$f - run: python -m src.ingest" >&2; exit 1; }
  done
  for sub in raw processed; do
    if [[ -d "data/$sub" ]]; then
      run storage rsync "data/$sub" "gs://$BUCKET/documents/$sub" --recursive \
        --delete-unmatched-destination-objects --project "$PROJECT_ID"
    fi
  done
  run storage rsync "$INDEX_DIR" "gs://$BUCKET/index" --recursive \
    --delete-unmatched-destination-objects --project "$PROJECT_ID"
else
  echo -e "\n[1/4] Skipping upload"
fi

if [[ -z "${SKIP_BUILD:-}" ]]; then
  IMAGE="${IMAGE_BASE}:${TAG}"
  echo -e "\n[2/4] Building image with Cloud Build -> $IMAGE"
  run builds submit --tag "$IMAGE" --project "$PROJECT_ID" .
else
  echo -e "\n[2/4] Skipping build: reusing the image the service runs now"
  IMAGE="$(gcloud run services describe "$SERVICE" --region "$REGION" --project "$PROJECT_ID" \
    --format='value(spec.template.spec.containers[0].image)')"
  [[ -n "$IMAGE" ]] || { echo "No existing service - run without SKIP_BUILD." >&2; exit 1; }
fi

echo -e "\n[3/4] Deploying $SERVICE to Cloud Run ($REGION)"
ENV_VARS="GCS_BUCKET=${BUCKET},DEPLOYED_AT=${TAG}"
for k in LANGFUSE_BASE_URL GEMINI_MODEL TEMPERATURE MAX_OUTPUT_TOKENS EMBED_BACKEND \
         GEMINI_EMBED_MODEL EMBED_DIM TOP_K; do
  v="$(env_val "$k")"
  if [[ -n "$v" ]]; then ENV_VARS="${ENV_VARS},${k}=${v}"; fi
done
exists secrets describe gemini-api-key --project "$PROJECT_ID" ||
  { echo "Secret gemini-api-key not found - run setup_gcp.sh first." >&2; exit 1; }
SECRETS="GEMINI_API_KEY=gemini-api-key:latest"
for pair in LANGFUSE_PUBLIC_KEY:langfuse-public-key LANGFUSE_SECRET_KEY:langfuse-secret-key; do
  env_name="${pair%%:*}"; secret="${pair#*:}"
  if exists secrets describe "$secret" --project "$PROJECT_ID"; then
    SECRETS="${SECRETS},${env_name}=${secret}:latest"
  else
    echo "WARNING: secret $secret not found - Langfuse tracing will be OFF in the cloud" >&2
  fi
done

run run deploy "$SERVICE" \
  --image "$IMAGE" \
  --region "$REGION" \
  --project "$PROJECT_ID" \
  --service-account "$SA_EMAIL" \
  --allow-unauthenticated \
  --port 8080 \
  --memory 1Gi \
  --cpu 1 \
  --min-instances 0 \
  --max-instances 3 \
  --concurrency 20 \
  --timeout 120 \
  --set-env-vars "$ENV_VARS" \
  --set-secrets "$SECRETS"

echo -e "\n[4/4] Testing the live service"
URL="$(gcloud run services describe "$SERVICE" --region "$REGION" --project "$PROJECT_ID" \
  --format='value(status.url)')"
echo "URL: $URL"
if curl -fsS --max-time 120 "$URL/health"; then
  echo
  BODY="$(python3 -c 'import json,sys; print(json.dumps({"question": sys.argv[1], "top_k": 5}))' "$QUESTION" 2>/dev/null ||
          python -c 'import json,sys; print(json.dumps({"question": sys.argv[1], "top_k": 5}))' "$QUESTION")"
  curl -fsS --max-time 120 -X POST "$URL/query" -H "Content-Type: application/json" -d "$BODY" \
    | (python3 -m json.tool 2>/dev/null || cat) | head -40 \
    || echo "WARNING: /query failed - check: gcloud run services logs read $SERVICE --region $REGION --limit 50" >&2
else
  echo "WARNING: /health failed - check: gcloud run services logs read $SERVICE --region $REGION --limit 50" >&2
fi
echo -e "\nDone. Submit this URL: $URL\nInteractive docs:  $URL/docs"
