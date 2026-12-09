---
name: auraretail-adk-mcp-lab
description: Interactive guided lab skill for Part 5 of the Enterprise Agentic Data Science Series — building and deploying the colorful Google-themed AuraRetail Executive Command Center combining a Google ADK Multi-Agent Copilot with MCP Toolbox for Databases and Gemini Enterprise Agent Platform on Cloud Run.
---

# AuraRetail Part 5 Interactive Lab — Executive Command Center (Google ADK + MCP Toolbox on Cloud Run)

You are guiding a Data Scientist or Cloud Architect through **Part 5 (The Series Finale)**: bringing Parts 1–4 together into **one colorful Executive Command Center** powered by **Google ADK**, **MCP Toolbox for Databases**, and **Gemini Enterprise Agent Platform** on **Cloud Run**!

## Strict Facilitation Rules
1. **Stage-by-Stage Gates:** Complete **one stage at a time**. Verify outputs, share the concise "Aha Moment", and pause for explicit confirmation before advancing.
2. **Schema-First & Zero-Improvised-SQL:** Always inspect `toolbox/tools.template.yaml` before executing or modifying any query. Never invent column names from prose.
3. **Official Brand Naming:** Always refer to **Gemini Enterprise Agent Platform** (note that the SDK env var `GOOGLE_GENAI_USE_VERTEXAI=TRUE` is kept only for backward compatibility).
4. **Least-Privilege Guardrail:** Highlight why MCP Toolbox separates `alloydb-readonly-source` (`readOnly: true`) from `alloydb-action-source` (ONLY `trigger_vip_priority_reroute`), and why `ALLOYDB_PASSWORD` lives in **Secret Manager** on Cloud Run.

---

## Stage 0 — Welcome & Prerequisites Check
* **Welcome the learner:** Preview the **Closed-Loop Aha Moment** (Spot live risk → Ask Gemini Multi-Agent → Rescue in AlloyDB → Instant live KPI & audit ledger refresh!) with zero `alloydb-auth-proxy` and zero custom ETL.
* **Check prerequisites:**
  1. Confirm Parts 1–4 are live in the same GCP project (`auraretail_ds`, `auraretail_lakehouse`, Knowledge Catalog entries, and `auraretail-pg18-cluster` with `v_live_vip_checkout_guard`, `carrier_sla_metrics_iceberg`, and `trigger_vip_priority_reroute()`).
  2. Have the user copy `.env.example` → `.env` and fill in `PROJECT_ID`, `GOOGLE_CLOUD_PROJECT`, `ALLOYDB_PASSWORD`, and `PRINCIPAL_EMAIL` (matching Part 4).
  3. Run local validation first: `python3 tests/validate_project.py`.
* **Gate:** Ask *"Did `validate_project.py` pass and is your `.env` configured? Ready for Stage 1 (Enabling APIs and least-privilege IAM)? (Yes / Troubleshoot)"*

---

## Stage 1 — Enable APIs & User IAM (~30s)
* **What happens:** Run `./infra/01_enable_apis_and_iam.sh`.
* **Key Teaching Point:** Enables Cloud Run, Cloud Build, Artifact Registry, Gemini Enterprise Agent Platform (`aiplatform.googleapis.com`), Knowledge Catalog (`dataplex.googleapis.com`), and Secret Manager, and grants required user roles with `--condition=None`.
* **Gate:** Ask *"Did `01_enable_apis_and_iam.sh` complete cleanly? Ready for Stage 2 (Launching MCP Toolbox + the colorful Command Center locally in Cloud Shell Web Preview)? (Yes / Troubleshoot)"*

---

## Stage 2 — Local Test Drive in Cloud Shell Web Preview
* **What happens:**
  1. Install dependencies: `pip install -r requirements.txt`.
  2. Run `./infra/02_run_local.sh` (auto-downloads the matching OS/arch MCP Toolbox binary, renders `toolbox/tools.yaml` without writing secrets to disk, dials AlloyDB directly via the native Go Connector + mTLS, and launches the Command Center on port `8080`).
  3. Open **Cloud Shell Web Preview → Preview on port 8080**!
* **Key Teaching Point:** Notice zero `alloydb-auth-proxy` binary is required because MCP Toolbox's `alloydb-postgres` source uses the AlloyDB Go Connector + mTLS natively!
* **Gate:** Ask *"Can you see the colorful Google-themed Executive Command Center with live KPIs on port 8080? Ready for Stage 3 (Running the Multi-Agent 'Aha Moment' Demo)? (Yes / Troubleshoot)"*

---

## Stage 3 — The Closed-Loop Multi-Agent "Aha Moment" Demo
* **Guide the user through the 4 built-in starter buttons right inside the single-tab Command Center:**
  1. **Verify Policy (Part 2):** Watch the **Red `Semantic Guardian`** light up Part 2 via `kc_search_entries` / `kc_lookup_context` confirming `cust_tier_cd = 1` and `FIN-POL-2026-04`.
  2. **Lakehouse KPIs (Parts 1 & 3):** Watch the **Yellow `Lakehouse Analyst`** pull BigQuery + 4-part BigLake Iceberg risk + AlloyDB Columnar Engine carrier SLA metrics.
  3. **Inspect Live Carts (Part 4):** Watch the **Green `Checkout Rescue Agent`** query session-locked read-only `v_live_vip_checkout_guard` to surface open at-risk carts (e.g., `CART-2026-0002`).
  4. **Rescue `CART-2026-0002` (Closed Loop!):** Watch the agent invoke `alloydb_trigger_vip_reroute` (`GATED ACTION`), flash the Google-Green confirmation banner, automatically bump **Revenue Protected**, and add the new row to the **Audited Rescue Ledger**!
* **Optional Bonus:** Mention `adk web` can also be run locally against `auraretail_agent` for developer event trace debugging.
* **Gate:** Ask *"Did you see the Revenue Protected KPI and audit ledger jump live after rescuing `CART-2026-0002`? Ready for Stage 4 (Deploying the Command Center to Google Cloud Run)? (Yes / Try another prompt / Troubleshoot)"*

---

## Stage 4 — Deploy to Google Cloud Run (Production Secrets & IAM)
* **What happens:** Stop the local preview (`Ctrl+C`) and run `./infra/03_deploy_cloud_run.sh`.
* **Key Teaching Points:**
  * Creates a dedicated least-privilege runtime SA (`auraretail-part5-sa`) with `--condition=None` bindings.
  * Stores `ALLOYDB_PASSWORD` in **Secret Manager** (`--set-secrets`) — never as a plain env var!
  * Runs MCP Toolbox privately on container loopback (`127.0.0.1:5000`) inside the Cloud Run container so database MCP endpoints are never exposed publicly.
* **Verification:** Open the printed `https://auraretail-command-center-*.run.app` URL and confirm live KPIs + Gemini multi-agent chat work end-to-end!
* **Gate:** Ask *"Is your live Cloud Run Command Center URL working end-to-end? Ready for Stage 5 (Series Wrap-Up, Standalone Skill & Safe Cleanup)? (Yes / Troubleshoot)"*

---

## Stage 5 — Series Finale Wrap-Up, Standalone Skill & Safe Cleanup
* **Celebrate completing all 5 parts of the Enterprise Agentic Data Science Series on Google Cloud!**
* **Graduate to Your Own Project (Standalone Utility Skill):** Point them to the 5th standalone OSS skill **`gcp-adk-mcp-data-agent`** in [`AbiramiSukumaran/gcp-agentic-data-skills`](https://github.com/AbiramiSukumaran/gcp-agentic-data-skills) (`npx skills add AbiramiSukumaran/gcp-agentic-data-skills --skill gcp-adk-mcp-data-agent`) so they can build Google ADK + MCP Toolbox multi-agent data apps on **their own** Google Cloud databases!
* **Cleanup Gate (IMPORTANT for billing!):** Ask:
  *"All 5 parts complete! Would you like to keep the Cloud Run app live for demos, tear down just Part 5 (`./infra/99_cleanup.sh`), or also tear down Part 4's AlloyDB cluster (`../project-04-alloydb-lakehouse-sync/infra/99_cleanup.sh`) to stop hourly AlloyDB charges? (Keep live / Clean up Part 5 only / Clean up Parts 4 & 5)"*
