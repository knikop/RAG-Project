#!/usr/bin/env bash
# One-time Google Cloud setup for the RAG API (macOS / Linux / Git Bash).
# Same steps as setup_gcp.ps1. Safe to re-run.
#
#   ./deploy/setup_gcp.sh PROJECT_ID [REGION]
set -euo pipefail

PROJECT_ID="${1:?usage: $0 PROJECT_ID [REGION]}"
REGION="${2:-northamerica-northeast1}"
BUCKET="${BUCKET:-${PROJECT_ID}-rag-docs}"
REPO="${REPO:-rag-repo}"
SA_NAME="${SA_NAME:-rag-api-sa}"
ENV_FILE="${ENV_FILE:-.env}"
SA_EMAIL="${SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"

run() { echo "> gcloud $*" >&2; gcloud "$@"; }
exists() { gcloud "$@" >/dev/null 2>&1; }
env_val() {  # read KEY from .env (strips quotes and CR)
  grep -E "^[[:space:]]*$1[[:space:]]*=" "$ENV_FILE" 2>/dev/null | tail -1 | cut -d= -f2- |
    tr -d '\r' | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//' -e 's/^"\(.*\)"$/\1/' -e "s/^'\(.*\)'$/\1/" || true
}
set_secret() {
  local name="$1" value="$2"
  if [[ -z "$value" || "$value" == your-* || "$value" == *... ]]; then
    echo "WARNING: skipping secret $name (no real value in $ENV_FILE)" >&2; return
  fi
  if exists secrets describe "$name" --project "$PROJECT_ID"; then
    printf '%s' "$value" | run secrets versions add "$name" --data-file=- --project "$PROJECT_ID"
  else
    printf '%s' "$value" | run secrets create "$name" --data-file=- \
      --replication-policy=automatic --project "$PROJECT_ID"
  fi
  run secrets add-iam-policy-binding "$name" --member="serviceAccount:$SA_EMAIL" \
    --role=roles/secretmanager.secretAccessor --project "$PROJECT_ID" --quiet >/dev/null
}

[[ -f "$ENV_FILE" ]] || { echo "Cannot find $ENV_FILE - run from the project root." >&2; exit 1; }
ACCOUNT="$(gcloud auth list --filter=status:ACTIVE --format='value(account)' | head -1)"
[[ -n "$ACCOUNT" ]] || { echo "Not logged in. Run: gcloud auth login" >&2; exit 1; }
echo "Logged in as $ACCOUNT"

echo -e "\n[1/6] Project + APIs"
run config set project "$PROJECT_ID"
run services enable run.googleapis.com artifactregistry.googleapis.com cloudbuild.googleapis.com \
  secretmanager.googleapis.com storage.googleapis.com compute.googleapis.com --project "$PROJECT_ID"

echo -e "\n[2/6] Artifact Registry repository '$REPO'"
if exists artifacts repositories describe "$REPO" --location "$REGION" --project "$PROJECT_ID"; then
  echo "  already exists"
else
  run artifacts repositories create "$REPO" --repository-format=docker --location "$REGION" \
    --description="RAG API images" --project "$PROJECT_ID"
fi

echo -e "\n[3/6] Cloud Storage bucket gs://$BUCKET"
if exists storage buckets describe "gs://$BUCKET" --project "$PROJECT_ID"; then
  echo "  already exists"
else
  run storage buckets create "gs://$BUCKET" --location "$REGION" --uniform-bucket-level-access \
    --project "$PROJECT_ID"
fi

echo -e "\n[4/6] Service account $SA_EMAIL"
if exists iam service-accounts describe "$SA_EMAIL" --project "$PROJECT_ID"; then
  echo "  already exists"
else
  run iam service-accounts create "$SA_NAME" --display-name="RAG API (Cloud Run)" --project "$PROJECT_ID"
  echo "  waiting 15s for the new account to propagate..."; sleep 15
fi
run storage buckets add-iam-policy-binding "gs://$BUCKET" --member="serviceAccount:$SA_EMAIL" \
  --role=roles/storage.objectViewer --project "$PROJECT_ID" >/dev/null

echo -e "\n[5/6] Secrets from $ENV_FILE"
set_secret gemini-api-key "$(env_val GEMINI_API_KEY)"
set_secret langfuse-public-key "$(env_val LANGFUSE_PUBLIC_KEY)"
set_secret langfuse-secret-key "$(env_val LANGFUSE_SECRET_KEY)"

echo -e "\n[6/6] Cloud Build permissions"
PROJECT_NUMBER="$(gcloud projects describe "$PROJECT_ID" --format='value(projectNumber)')"
BUILD_SA="${PROJECT_NUMBER}-compute@developer.gserviceaccount.com"
if gcloud projects add-iam-policy-binding "$PROJECT_ID" --member="serviceAccount:$BUILD_SA" \
     --role=roles/cloudbuild.builds.builder --condition=None --quiet >/dev/null 2>&1; then
  echo "  granted Cloud Build role to $BUILD_SA"
else
  echo "WARNING: could not grant the Cloud Build role to $BUILD_SA (fine if your first build works)" >&2
fi

cat <<EOF

Setup complete.
  Region:          $REGION
  Bucket:          gs://$BUCKET
  Image repo:      $REGION-docker.pkg.dev/$PROJECT_ID/$REPO
  Service account: $SA_EMAIL

Next: ./deploy/deploy.sh $PROJECT_ID $REGION
EOF
