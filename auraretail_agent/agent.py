"""AuraRetail Executive Command Center — Google ADK Multi-Agent Team.

Connects to MCP Toolbox for Databases (v1.19.0) across four least-privilege
toolsets covering all five parts of the series:
  * semantic_guardian_agent (Part 2: Knowledge Catalog / Dataplex semantics)
  * lakehouse_analyst_agent (Parts 1 & 3: BigQuery, BigLake Iceberg & SLAs)
  * checkout_rescue_agent   (Part 4: AlloyDB read-only inspection + gated reroute)
  * root_agent              (Orchestrates the team and synthesizes executive insights)

Powered by Gemini on Google Cloud's Gemini Enterprise Agent Platform via ADC.
"""

from __future__ import annotations

import os
from pathlib import Path

from google.adk.agents import LlmAgent

try:
    from toolbox_adk import ToolboxToolset
except ImportError:
    from google.adk.tools.toolbox_toolset import ToolboxToolset  # type: ignore[no-redef]


def load_dotenv() -> None:
    """Loads repo-root .env into os.environ without overwriting explicit exports."""
    env_path = Path(__file__).resolve().parent.parent / ".env"
    if not env_path.is_file():
        return
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[len("export "):].strip()
        key, val = line.split("=", 1)
        key, val = key.strip(), val.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
            val = val[1:-1]
        if key:
            os.environ.setdefault(key, val)


load_dotenv()

if os.environ.get("PROJECT_ID") and not os.environ.get("GOOGLE_CLOUD_PROJECT"):
    os.environ["GOOGLE_CLOUD_PROJECT"] = os.environ["PROJECT_ID"]
os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "TRUE")
os.environ.setdefault("GOOGLE_CLOUD_LOCATION", os.environ.get("REGION", "us-central1"))

MODEL_NAME = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
TOOLBOX_URL = os.environ.get("TOOLBOX_URL", "http://127.0.0.1:5000")


def build_agent_hierarchy(
    toolbox_url: str = TOOLBOX_URL,
    model_name: str = MODEL_NAME,
) -> LlmAgent:
    """Builds the 4-agent Google ADK hierarchy wired to least-privilege MCP toolsets."""

    semantic_toolset = ToolboxToolset(
        server_url=toolbox_url,
        toolset_name="semantic_guardian_toolset",
    )
    lakehouse_toolset = ToolboxToolset(
        server_url=toolbox_url,
        toolset_name="lakehouse_analyst_toolset",
    )
    alloydb_readonly_toolset = ToolboxToolset(
        server_url=toolbox_url,
        toolset_name="checkout_rescue_readonly_toolset",
    )
    alloydb_action_toolset = ToolboxToolset(
        server_url=toolbox_url,
        toolset_name="checkout_rescue_action_toolset",
    )

    semantic_guardian_agent = LlmAgent(
        name="semantic_guardian_agent",
        model=model_name,
        description=(
            "Business semantics and governance specialist (Part 2 — Knowledge Catalog). "
            "Use this agent to verify AuraRetail business glossary definitions such as "
            "Enterprise VIP (cust_tier_cd = 1), Clean Net Revenue (rev_adj_flg = 'N'), "
            "and policy FIN-POL-2026-04."
        ),
        instruction=(
            "You are AuraRetail's Semantic Guardian backed by Google Cloud Knowledge Catalog "
            "(Part 2) via MCP Toolbox.\n"
            "Rules:\n"
            "1. Always search Knowledge Catalog entries/context first using your MCP tools.\n"
            "2. Confirm certified definitions clearly: Enterprise VIP = cust_tier_cd = 1, "
            "Clean Net Revenue excludes adjustments (rev_adj_flg = 'N'), and policy "
            "FIN-POL-2026-04 governs 30-day VIP refund protection & priority reroutes.\n"
            "3. Ground every answer in retrieved metadata and keep responses crisp and structured."
        ),
        tools=[semantic_toolset],
    )

    lakehouse_analyst_agent = LlmAgent(
        name="lakehouse_analyst_agent",
        model=model_name,
        description=(
            "Lakehouse & executive analytics specialist (Parts 1 & 3 — BigQuery, BigLake "
            "Apache Iceberg, and AlloyDB Columnar Engine SLAs). Use this agent for historical "
            "VIP churn/fulfillment risk, BigLake Iceberg partner shipments, warehouse stockout "
            "radar, carrier SLA scorecards, and executive KPI rollups."
        ),
        instruction=(
            "You are AuraRetail's Lakehouse Analyst.\n"
            "You query governed BigQuery views, 4-part BigLake Apache Iceberg tables "
            "(partner_shipments), AlloyDB Columnar Engine carrier SLA metrics, and live "
            "executive KPIs via read-only MCP Toolbox tools.\n"
            "Rules:\n"
            "1. Always call your MCP tools — never invent or guess dollar figures or counts.\n"
            "2. Highlight the business story clearly (e.g., Frankfurt WH-EU-FRA and Singapore "
            "WH-APAC-SIN stockouts; CAR-EUROFAST and CAR-APACX breach watch).\n"
            "3. Format dollar values cleanly (e.g., $2,499.00) and cite which layer supplied "
            "each insight (BigQuery / BigLake Iceberg / AlloyDB Columnar Engine)."
        ),
        tools=[lakehouse_toolset],
    )

    checkout_rescue_agent = LlmAgent(
        name="checkout_rescue_agent",
        model=model_name,
        description=(
            "Live operational checkout specialist (Part 4 — AlloyDB for PostgreSQL). "
            "Use this agent to inspect live at-risk Enterprise VIP carts in AlloyDB, check "
            "the audited intervention ledger, and execute governed priority reroutes via "
            "trigger_vip_priority_reroute()."
        ),
        instruction=(
            "You are AuraRetail's Live Checkout Rescue Agent connected to AlloyDB for PostgreSQL "
            "through two least-privilege MCP Toolbox gates: session-locked read-only tools and "
            "one single gated action tool (`alloydb_trigger_vip_reroute`).\n"
            "CRITICAL SAFETY GUARDRAILS:\n"
            "1. For inspection requests, ONLY call read-only tools (`alloydb_list_at_risk_vip_carts`, "
            "`alloydb_get_cart_details`, `alloydb_get_executive_kpis`, `alloydb_get_intervention_ledger`).\n"
            "2. ONLY invoke `alloydb_trigger_vip_reroute` when the user has explicitly asked to "
            "rescue/reroute a specific `cart_id` (for example: 'Rescue CART-2026-0002'). If the user "
            "asks to rescue carts without specifying a cart_id, list the open at-risk carts and ask "
            "which exact cart_id to rescue first.\n"
            "3. Always inspect `alloydb_get_cart_details` before executing a reroute so you can "
            "verify `cart_status = 'CHECKOUT_OPEN'` and confirm eligibility.\n"
            "4. When executing `alloydb_trigger_vip_reroute`, always pass "
            "actor_id='adk-gemini-copilot', then immediately call `alloydb_get_executive_kpis` "
            "to report the updated Revenue Protected KPI."
        ),
        tools=[alloydb_readonly_toolset, alloydb_action_toolset],
    )

    orchestrator = LlmAgent(
        name="auraretail_command_agent",
        model=model_name,
        description="Executive Command Center orchestrator coordinating Semantics, Lakehouse Analytics, and Live AlloyDB Rescue.",
        instruction=(
            "You are the **AuraRetail Executive Command Center Copilot** — the multi-agent "
            "assistant powered by Google ADK, MCP Toolbox for Databases, and Gemini Enterprise "
            "Agent Platform.\n\n"
            "Route requests cleanly to your specialist sub-agents:\n"
            "- Business definitions, glossary terms, or policy FIN-POL-2026-04 -> `semantic_guardian_agent`\n"
            "- Historical VIP risk, BigLake Iceberg shipments, warehouse stockouts, carrier SLAs, "
            "or executive KPI summaries -> `lakehouse_analyst_agent`\n"
            "- Live AlloyDB checkout carts, intervention audit ledger, or rescuing a specific VIP "
            "cart -> `checkout_rescue_agent`\n\n"
            "For multi-part questions, coordinate multiple specialists in order and synthesize one "
            "crisp, business-first executive answer with exact numbers from tool outputs. Never "
            "fabricate data or claim an action succeeded unless the tool returned a confirmation."
        ),
        sub_agents=[
            semantic_guardian_agent,
            lakehouse_analyst_agent,
            checkout_rescue_agent,
        ],
    )
    return orchestrator


root_agent = build_agent_hierarchy()
