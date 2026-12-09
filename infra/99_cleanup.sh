#!/usr/bin/env bash
# Safely tears down Part 5 resources ONLY (Cloud Run service, Secret Manager
# secret, and Part 5 runtime SA). Preserves Parts 1-4 intact!
set -euo pipefail

if [[ -f ".env" ]]; then
  set -a
  # shellcheck disable=SC1091
  source ".env"
  set +a
fi

PROJECT_ID="${PROJECT_ID:?Set PROJECT_ID in .env or environment}"
REGION="${REGION:-us-central1}"
CLOUD_RUN_SERVICE="${CLOUD_RUN_SERVICE:-auraretail-command-center}"
CLOUD_RUN_SA_NAME="${CLOUD_RUN_SA_NAME:-auraretail-part5-sa}"
ALLOYDB_SECRET_NAME="${ALLOYDB_SECRET_NAME:-auraretail-alloydb-password}"
RUNTIME_SA="${CLOUD_RUN_SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"

echo "==> [1/3] Deleting Cloud Run service '${CLOUD_RUN_SERVICE}'..."
gcloud run services delete "${CLOUD_RUN_SERVICE}" \
  --project="${PROJECT_ID}" --region="${REGION}" --quiet || true

echo "==> [2/3] Deleting Secret Manager secret '${ALLOYDB_SECRET_NAME}'..."
gcloud secrets delete "${ALLOYDB_SECRET_NAME}" \
  --project="${PROJECT_ID}" --quiet || true

echo "==> [3/3] Deleting Part 5 runtime service account '${RUNTIME_SA}'..."
gcloud iam service-accounts delete "${RUNTIME_SA}" --project="${PROJECT_ID}" --quiet || true

echo "==> Part 5 resources cleaned up cleanly! (Parts 1-4 remain intact.)"
