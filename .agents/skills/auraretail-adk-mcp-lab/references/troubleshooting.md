# Project 5 Troubleshooting Reference

## 1. MCP Toolbox Suppresses `postgres-sql` or `bigquery-sql` Tools on Startup
* **Symptom:** Agent says `alloydb_get_executive_kpis` or `bq_get_vip_fulfillment_risk_summary` does not exist.
* **Root Cause:** In MCP Toolbox, when a source sets `readOnly: true`, predefined SQL tools default to `readOnlyHint: false` and are automatically suppressed unless explicitly annotated!
* **Fix:** Confirm every read-only tool in `toolbox/tools.template.yaml` includes:
  ```yaml
  annotations:
    readOnlyHint: true
  ```
  Run `python3 tests/validate_project.py` to verify automatically.

## 2. AlloyDB Connection Error from MCP Toolbox (`alloydb-postgres`)
* **Symptom:** `failed to dial alloydb` or `iam permission denied` in Toolbox logs.
* **Fix:**
  1. Ensure your local ADC credentials are active: `gcloud auth application-default login` (or Cloud Run runtime SA has `roles/alloydb.client` + `roles/serviceusage.serviceUsageConsumer`).
  2. Confirm `ALLOYDB_PASSWORD` in `.env` (or Secret Manager on Cloud Run) matches your Part 4 `postgres` password.
  3. Confirm your Part 4 AlloyDB instance has inbound public IP enabled (`ASSIGN_IPV4`), matching `ipType: public` in `toolbox/tools.template.yaml`.

## 3. Gemini Enterprise Agent Platform `404 NOT_FOUND` or Auth Error in ADK
* **Symptom:** `404 NOT_FOUND: Publisher model ... locations/us-central1/publishers/google/models/gemini-3.8-flash` or `403 Permission Denied`.
* **Fix:**
  1. For Gemini 3.x models (`gemini-3.8-flash`), set **`GOOGLE_CLOUD_LOCATION="global"`** in `.env` (keep `REGION="us-central1"` for AlloyDB and Cloud Run!).
  2. Confirm `aiplatform.googleapis.com` is enabled (`./infra/01_enable_apis_and_iam.sh`).
  3. Confirm `.env` sets `GOOGLE_GENAI_USE_VERTEXAI="TRUE"` and `GOOGLE_CLOUD_PROJECT="${PROJECT_ID}"`.
  4. Confirm your user or Cloud Run runtime SA has `roles/aiplatform.user`.

## 4. Cloud Run Container Timeout / Startup Failure
* **Symptom:** Cloud Run revision fails healthcheck on port `8080`.
* **Fix:** Inspect logs via:
  ```bash
  gcloud run services logs read "${CLOUD_RUN_SERVICE}" --region="${REGION}" --project="${PROJECT_ID}" --limit=50
  ```
  Common causes: `ALLOYDB_SECRET_NAME` missing `roles/secretmanager.secretAccessor` on `auraretail-part5-sa`, or a typo in `ALLOYDB_CLUSTER_ID` / `ALLOYDB_INSTANCE_ID` preventing MCP Toolbox from starting on port `5000`.
