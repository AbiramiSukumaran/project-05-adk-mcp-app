#!/usr/bin/env bash
# Deploys the unified AuraRetail Executive Command Center (MCP Toolbox loopback
# + Google ADK Multi-Agent App) to Google Cloud Run with:
#   * Dedicated least-privilege runtime service account (--condition=None)
#   * AlloyDB password stored safely in Secret Manager (never plain env var!)
#   * Native AlloyDB Go Connector (mTLS) — zero VPC connector or Auth Proxy sidecar
set -euo pipefail

if [[ -f ".env" ]]; then
  set -a
  # shellcheck disable=SC1091
  source ".env"
  set +a
fi

PROJECT_ID="${PROJECT_ID:?Set PROJECT_ID in .env or environment}"
REGION="${REGION:-us-central1}"
BQ_LOCATION="${BQ_LOCATION:-US}"
BQ_DATASET="${BQ_DATASET:-auraretail_ds}"
LAKEHOUSE_CATALOG_ID="${LAKEHOUSE_CATALOG_ID:-auraretail_lakehouse}"
ICEBERG_NAMESPACE="${ICEBERG_NAMESPACE:-fulfillment}"
ALLOYDB_CLUSTER_ID="${ALLOYDB_CLUSTER_ID:-auraretail-pg18-cluster}"
ALLOYDB_INSTANCE_ID="${ALLOYDB_INSTANCE_ID:-auraretail-pg18-primary}"
ALLOYDB_DATABASE="${ALLOYDB_DATABASE:-postgres}"
ALLOYDB_USER="${ALLOYDB_USER:-postgres}"
ALLOYDB_PASSWORD="${ALLOYDB_PASSWORD:?Set ALLOYDB_PASSWORD in .env}"
GEMINI_MODEL="${GEMINI_MODEL:-gemini-3.8-flash}"
GOOGLE_CLOUD_LOCATION="${GOOGLE_CLOUD_LOCATION:-global}"
CLOUD_RUN_SERVICE="${CLOUD_RUN_SERVICE:-auraretail-command-center}"
CLOUD_RUN_SA_NAME="${CLOUD_RUN_SA_NAME:-auraretail-part5-sa}"
ALLOYDB_SECRET_NAME="${ALLOYDB_SECRET_NAME:-auraretail-alloydb-password}"

RUNTIME_SA="${CLOUD_RUN_SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"

echo "==> [1/4] Creating least-privilege Cloud Run runtime service account '${RUNTIME_SA}'..."
if gcloud iam service-accounts describe "${RUNTIME_SA}" --project="${PROJECT_ID}" >/dev/null 2>&1; then
  echo "    Service account already exists; continuing."
else
  gcloud iam service-accounts create "${CLOUD_RUN_SA_NAME}" \
    --project="${PROJECT_ID}" \
    --display-name="AuraRetail Part 5 Command Center Runtime SA"
  for _ in 1 2 3 4 5 6; do
    if gcloud iam service-accounts describe "${RUNTIME_SA}" --project="${PROJECT_ID}" >/dev/null 2>&1; then
      break
    fi
    sleep 5
  done
fi

ROLES=(
  "roles/aiplatform.user"
  "roles/alloydb.client"
  "roles/bigquery.user"
  "roles/bigquery.dataViewer"
  "roles/biglake.viewer"
  "roles/dataplex.viewer"
  "roles/serviceusage.serviceUsageConsumer"
)
for ROLE in "${ROLES[@]}"; do
  echo "    Runtime SA -> ${ROLE}"
  for ATTEMPT in 1 2 3 4; do
    if gcloud projects add-iam-policy-binding "${PROJECT_ID}" \
      --member="serviceAccount:${RUNTIME_SA}" \
      --role="${ROLE}" \
      --condition=None \
      --quiet >/dev/null 2>&1; then
      break
    fi
    if [ "${ATTEMPT}" -eq 4 ]; then
      gcloud projects add-iam-policy-binding "${PROJECT_ID}" \
        --member="serviceAccount:${RUNTIME_SA}" \
        --role="${ROLE}" \
        --condition=None \
        --quiet >/dev/null
    fi
    sleep 5
  done
done

echo "==> [2/4] Storing ALLOYDB_PASSWORD safely in Secret Manager ('${ALLOYDB_SECRET_NAME}')..."
if gcloud secrets describe "${ALLOYDB_SECRET_NAME}" --project="${PROJECT_ID}" >/dev/null 2>&1; then
  printf '%s' "${ALLOYDB_PASSWORD}" | gcloud secrets versions add "${ALLOYDB_SECRET_NAME}" \
    --project="${PROJECT_ID}" --data-file=- >/dev/null
else
  printf '%s' "${ALLOYDB_PASSWORD}" | gcloud secrets create "${ALLOYDB_SECRET_NAME}" \
    --project="${PROJECT_ID}" \
    --replication-policy="automatic" \
    --data-file=- >/dev/null
fi

gcloud secrets add-iam-policy-binding "${ALLOYDB_SECRET_NAME}" \
  --project="${PROJECT_ID}" \
  --member="serviceAccount:${RUNTIME_SA}" \
  --role="roles/secretmanager.secretAccessor" \
  --condition=None \
  --quiet >/dev/null

echo "==> [3/4] Building & deploying '${CLOUD_RUN_SERVICE}' to Cloud Run (${REGION})..."
ENV_VARS="PROJECT_ID=${PROJECT_ID}"
ENV_VARS+=",REGION=${REGION}"
ENV_VARS+=",BQ_LOCATION=${BQ_LOCATION}"
ENV_VARS+=",BQ_DATASET=${BQ_DATASET}"
ENV_VARS+=",LAKEHOUSE_CATALOG_ID=${LAKEHOUSE_CATALOG_ID}"
ENV_VARS+=",ICEBERG_NAMESPACE=${ICEBERG_NAMESPACE}"
ENV_VARS+=",ALLOYDB_CLUSTER_ID=${ALLOYDB_CLUSTER_ID}"
ENV_VARS+=",ALLOYDB_INSTANCE_ID=${ALLOYDB_INSTANCE_ID}"
ENV_VARS+=",ALLOYDB_DATABASE=${ALLOYDB_DATABASE}"
ENV_VARS+=",ALLOYDB_USER=${ALLOYDB_USER}"
ENV_VARS+=",GOOGLE_GENAI_USE_VERTEXAI=TRUE"
ENV_VARS+=",GOOGLE_CLOUD_PROJECT=${PROJECT_ID}"
ENV_VARS+=",GOOGLE_CLOUD_LOCATION=${GOOGLE_CLOUD_LOCATION}"
ENV_VARS+=",GEMINI_MODEL=${GEMINI_MODEL}"
ENV_VARS+=",TOOLBOX_URL=http://127.0.0.1:5000"

# Note: For private internal deployments, swap --allow-unauthenticated for --no-allow-unauthenticated
gcloud run deploy "${CLOUD_RUN_SERVICE}" \
  --project="${PROJECT_ID}" \
  --region="${REGION}" \
  --source="." \
  --service-account="${RUNTIME_SA}" \
  --allow-unauthenticated \
  --memory="2Gi" \
  --cpu="2" \
  --timeout="300" \
  --min-instances="0" \
  --max-instances="3" \
  --set-env-vars="${ENV_VARS}" \
  --set-secrets="ALLOYDB_PASSWORD=${ALLOYDB_SECRET_NAME}:latest"

echo "==> [4/4] Deployment complete!"
SERVICE_URL="$(gcloud run services describe "${CLOUD_RUN_SERVICE}" \
  --project="${PROJECT_ID}" --region="${REGION}" --format="value(status.url)")"
echo ""
echo "    Live Command Center URL: ${SERVICE_URL}"
