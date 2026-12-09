# Implementation Guide — Project 5: Executive Command Center (Google ADK + MCP Toolbox on Cloud Run)

This lightweight 3-script runbook deploys the series finale with **zero `alloydb-auth-proxy`**, **zero custom ETL**, and a **single Cloud Run URL** unifying Knowledge Catalog, BigQuery, BigLake Iceberg, and AlloyDB behind a colorful Multi-Agent Command Center.

---

## Prerequisites
- Parts 1–4 deployed in the same GCP project:
  - **Parts 1 & 2:** BigQuery dataset `auraretail_ds` + Knowledge Catalog glossary/aspects
  - **Part 3:** BigLake Iceberg catalog `auraretail_lakehouse` (`fulfillment.partner_shipments`)
  - **Part 4:** AlloyDB cluster `auraretail-pg18-cluster` / primary instance `auraretail-pg18-primary` with `public.v_live_vip_checkout_guard`, `public.vip_priority_interventions`, `public.carrier_sla_metrics_iceberg`, and `public.trigger_vip_priority_reroute()`
- Cloud Shell (or local environment with `gcloud auth application-default login` active).

---

## Step 1 — Configure `.env` & Validate Locally (~30s)

```bash
cp .env.example .env
# Edit .env with PROJECT_ID, GOOGLE_CLOUD_PROJECT, ALLOYDB_PASSWORD, and PRINCIPAL_EMAIL

python3 tests/validate_project.py
```

---

## Step 2 — Enable APIs & IAM (~30s)

```bash
chmod +x infra/*.sh entrypoint.sh
./infra/01_enable_apis_and_iam.sh
```

Enables Cloud Run, Cloud Build, Artifact Registry, **Gemini Enterprise Agent Platform** (`aiplatform.googleapis.com`), Knowledge Catalog (`dataplex.googleapis.com`), and Secret Manager, and ensures your user has required IAM roles (`--condition=None`).

---

## Step 3 — Local Test Drive in Cloud Shell Web Preview (~2 min)

```bash
pip install -r requirements.txt
./infra/02_run_local.sh
```

What happens automatically:
1. Downloads the matching OS/arch **MCP Toolbox for Databases** binary (`toolbox/toolbox`, gitignored).
2. Renders `toolbox/tools.yaml` keeping `${ALLOYDB_PASSWORD}` as an env var.
3. Starts MCP Toolbox on `127.0.0.1:5000` using the native **AlloyDB Go Connector + mTLS** (**zero `alloydb-auth-proxy` needed!**).
4. Launches the Google-colored Command Center on port `8080`.

In **Cloud Shell**, click **Web Preview → Preview on port 8080**!

Walk through the **4 one-click "Aha Moment" prompts** in the right-hand Gemini chat pane:
1. **Verify Policy (Part 2)** → Watch the **Red `Semantic Guardian`** query Knowledge Catalog (`kc_search_entries` / `kc_lookup_context`).
2. **Lakehouse KPIs (Parts 1 & 3)** → Watch the **Yellow `Lakehouse Analyst`** query BigQuery + 4-part BigLake Iceberg + AlloyDB Columnar Engine carrier SLAs.
3. **Inspect Live Carts (Part 4)** → Watch the **Green `Checkout Rescue Agent`** query session-locked read-only `v_live_vip_checkout_guard`.
4. **Rescue `CART-2026-0002` (Closed Loop!)** → Watch `alloydb_trigger_vip_reroute` commit in AlloyDB, flash the Google-Green confirmation banner, automatically bump **Revenue Protected**, and add the new row to the **Audited Rescue Ledger**!

> *(Optional developer trace view)* While MCP Toolbox is running on port `5000`, you can also launch ADK's built-in trace UI in a second terminal: `adk web --port 8081`.

> 📸 **Screenshot 1 (`ss_01_command_center_pulse.png`):** *Unified Command Center showing the Google-colored Part 1–5 Storyboard, 4 KPI cards, and live AlloyDB + BigLake charts.*

> 📸 **Screenshot 2 (`ss_02_multi_agent_trace.png`):** *Gemini Multi-Agent Copilot showing color-coded specialist badges and the expandable MCP Toolbox trace (`READ-ONLY` vs `GATED ACTION`).*

> 📸 **Screenshot 3 (`ss_03_live_rescue_ledger.png`):** *Google-Green rescue banner after `CART-2026-0002` is rerouted, with updated Revenue Protected KPI and audit ledger row.*

---

## Step 4 — Deploy to Google Cloud Run (~3 min)

Stop the local preview (`Ctrl+C`) and deploy with one command:

```bash
./infra/03_deploy_cloud_run.sh
```

What makes this Cloud Run deployment production-clean:
- Creates dedicated least-privilege runtime SA `auraretail-part5-sa` (never the default Compute Engine SA).
- Stores `ALLOYDB_PASSWORD` in **Secret Manager** and injects it via `--set-secrets`.
- Runs **MCP Toolbox** privately on container loopback (`127.0.0.1:5000`) alongside the Command Center on port `8080`.

> 📸 **Screenshot 4 (`ss_04_cloud_run_live_url.png`):** *Live `https://auraretail-command-center-*.run.app` Cloud Run deployment serving the Command Center.*

---

## Step 5 — Safe Teardown

To delete **only Part 5** resources (Cloud Run service, Secret Manager secret, and runtime SA) while keeping Parts 1–4 intact:
```bash
./infra/99_cleanup.sh
```

> **Billing Reminder:** Remember that Part 4's AlloyDB cluster accrues hourly compute charges unless on a 30-day free trial. When finished with the entire series, also run `../project-04-alloydb-lakehouse-sync/infra/99_cleanup.sh`!
