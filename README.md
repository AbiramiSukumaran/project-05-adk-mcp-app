# Project 5: Executive Command Center — Multi-Agent App with Google ADK & MCP Toolbox on Cloud Run

> **Part 5 (Series Finale) of the 5-Part Enterprise Agentic Data Science Series on Google Cloud**
>
> **Google ADK Multi-Agent Team · MCP Toolbox for Databases · Gemini Enterprise Agent Platform · Deployed on Cloud Run**

![AuraRetail Part 5 Unified Architecture](docs/images/part5_command_center_arch.jpg)

---

## The "Aha Moment": All 5 Parts Alive in One Colorful Tab

Across Parts 1–4, **AuraRetail** predicted Enterprise VIP churn in **BigQuery ML**, aligned business definitions in **Knowledge Catalog**, unified supply chain & finance on **BigLake Apache Iceberg**, and enabled millisecond checkout rescues in **AlloyDB for PostgreSQL**.

**Part 5** brings every layer together into **one unified, Google-colored Executive Command Center** on **Cloud Run**:
1. **Spot (Live Operations & Lakehouse Pulse):** Real-time executive KPIs, interactive Google-colored charts, the open VIP cart risk queue, and the audited rescue ledger—served directly through **MCP Toolbox for Databases**.
2. **Ask (Gemini Multi-Agent Copilot):** A **Google ADK** multi-agent team running on **Gemini Enterprise Agent Platform** and wired across four least-privilege MCP toolsets (**Knowledge Catalog**, **BigQuery + BigLake Iceberg**, **AlloyDB Read-Only**, and **AlloyDB Gated Action**).
3. **Rescue & Refresh (Closed Loop):** Ask Gemini to rescue an at-risk VIP cart (`CART-2026-0002`) under policy `FIN-POL-2026-04`. Watch the confirmation-gated tool commit in AlloyDB, automatically refresh **Revenue Protected**, and log the immutable audit entry live!

![Closed-Loop Aha Moment](docs/images/part5_closed_loop_aha_flow.jpg)

---

## Repository Structure

```text
project-05-adk-mcp-app/
├── .agents/skills/auraretail-adk-mcp-lab/     # Interactive guided lab skill + troubleshooting guide
├── app/
│   └── command_center.py                      # Colorful Google-themed Executive Command Center (Pulse + ADK Chat in 1 tab!)
├── auraretail_agent/
│   ├── __init__.py                            # Exports `root_agent` (also works with `adk web` / `adk run`!)
│   ├── agent.py                               # 4-agent Google ADK hierarchy wired to least-privilege MCP toolsets
│   └── runtime.py                             # Persistent event-loop ADK Runner bridge + live MCP Toolbox KPI loader
├── toolbox/
│   ├── tools.template.yaml                    # Declarative MCP Toolbox config (Knowledge Catalog, BQ, AlloyDB RO & Action)
│   └── render_tools_yaml.py                   # Zero-secret YAML renderer keeping `${ALLOYDB_PASSWORD}` in env vars
├── infra/
│   ├── 01_enable_apis_and_iam.sh              # Enables Part 5 APIs & user IAM roles (--condition=None)
│   ├── 02_run_local.sh                        # Runs MCP Toolbox + Command Center locally (Cloud Shell Web Preview :8080)
│   ├── 03_deploy_cloud_run.sh                 # Deploys to Cloud Run with least-privilege SA + Secret Manager
│   └── 99_cleanup.sh                          # Tears down Part 5 only (preserves Parts 1–4!)
├── docs/
│   ├── IMPLEMENTATION_GUIDE.md                # Step-by-step runbook + Cloud Run deployment + screenshots
│   ├── BLOG_POST.md                           # Full publication-ready Part 5 Finale technical blog post
│   └── images/                                # Vibrant Google-colored architecture, multi-agent & closed-loop diagrams
├── Dockerfile                                 # Bundles the Command Center app and official MCP Toolbox binary
├── entrypoint.sh                              # Renders tools.yaml, boots loopback MCP Toolbox, launches Streamlit on :8080
└── tests/
    └── validate_project.py                    # Zero-dependency validator (AST, YAML schema, bash -n, zero secrets)
```

---

## Quickstart (Builds on Parts 1–4)

```bash
cp .env.example .env
# Edit .env with PROJECT_ID, GOOGLE_CLOUD_PROJECT, ALLOYDB_PASSWORD, and PRINCIPAL_EMAIL (matching Part 4)

# 1. Enable APIs & IAM (~30s)
./infra/01_enable_apis_and_iam.sh

# 2. Test locally in Cloud Shell Web Preview (port 8080) — zero alloydb-auth-proxy needed!
pip install -r requirements.txt
./infra/02_run_local.sh

# 3. Deploy to Google Cloud Run (with dedicated least-privilege SA + Secret Manager!)
./infra/03_deploy_cloud_run.sh
```

> **Optional developer trace UI:** You can also run `adk web` locally against `auraretail_agent/` while MCP Toolbox is running on port `5000`!

Follow **[`docs/IMPLEMENTATION_GUIDE.md`](docs/IMPLEMENTATION_GUIDE.md)** for the full walkthrough and screenshot capture checklist.

---

## Interactive Guided Lab (Antigravity / Agent Skill)

This repository ships with an **interactive Agent Skill** at [`.agents/skills/auraretail-adk-mcp-lab/SKILL.md`](.agents/skills/auraretail-adk-mcp-lab/SKILL.md).

1. Clone this repository and open it in **Antigravity** (or Claude Code / Cursor / Codex).
2. Type:
   > **`Start the lab`** *(or: "Walk me through Project 5 interactively")*
3. The agent guides you stage-by-stage (Stages 0–5) across API setup, local live demo, multi-agent rescue verification, and Cloud Run deployment!

> **Ready to build this on your own GCP project?** Install the standalone open-source skill [`gcp-adk-mcp-data-agent`](https://github.com/AbiramiSukumaran/gcp-agentic-data-skills/tree/main/skills/gcp-adk-mcp-data-agent) in any repository (`npx skills add AbiramiSukumaran/gcp-agentic-data-skills --skill gcp-adk-mcp-data-agent`).

## Local Validation (No Cloud Spend)
```bash
python3 tests/validate_project.py
```

## Security Note
This repository intentionally contains **zero credentials, project IDs, database passwords, or PII**. All cloud identifiers are parameterized via `.env` (gitignored), and Cloud Run loads `ALLOYDB_PASSWORD` exclusively via **Secret Manager**.
