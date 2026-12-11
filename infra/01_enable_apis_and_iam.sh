#!/usr/bin/env bash
# Enables Part 5 APIs (Cloud Run, Cloud Build, Artifact Registry, Gemini
# Enterprise Agent Platform, Knowledge Catalog, Secret Manager) and grants
# required user roles (--condition=None) for local preview and Cloud Run deploy.
set -euo pipefail

if [[ -f ".env" ]]; then
  set -a
  # shellcheck disable=SC1091
  source ".env"
  set +a
fi

PROJECT_ID="${PROJECT_ID:?Set PROJECT_ID in .env or environment}"
PRINCIPAL_EMAIL="${PRINCIPAL_EMAIL:-}"

echo "==> [1/2] Enabling Part 5 Google Cloud APIs in '${PROJECT_ID}'..."
gcloud services enable \
  run.googleapis.com \
  cloudbuild.googleapis.com \
  artifactregistry.googleapis.com \
  aiplatform.googleapis.com \
  dataplex.googleapis.com \
  secretmanager.googleapis.com \
  --project="${PROJECT_ID}"

echo "==> [2/2] Ensuring required user IAM roles (--condition=None)..."
if [[ -n "${PRINCIPAL_EMAIL}" && "${PRINCIPAL_EMAIL}" != "your-email@example.com" ]]; then
  for ROLE in "roles/aiplatform.user" "roles/alloydb.client" "roles/dataplex.catalogViewer" "roles/serviceusage.serviceUsageConsumer"; do
    echo "    User ${PRINCIPAL_EMAIL} -> ${ROLE}"
    gcloud projects add-iam-policy-binding "${PROJECT_ID}" \
      --member="user:${PRINCIPAL_EMAIL}" \
      --role="${ROLE}" \
      --condition=None \
      --quiet >/dev/null
  done
else
  echo "    Skipping user IAM bindings (PRINCIPAL_EMAIL not set)."
fi

echo "==> Part 5 APIs and IAM are READY! Next: pip install -r requirements.txt && ./infra/02_run_local.sh"
