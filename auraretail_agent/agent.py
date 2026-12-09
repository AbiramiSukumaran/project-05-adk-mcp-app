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
os.environ.setdefault("GOOGLE_CLOUD_LOCATION", "global")

MODEL_NAME = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")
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
            "You are AuraRetail's Policy & Definitions Guide backed by Google Cloud Knowledge Catalog "
            "(Part 2) via MCP Toolbox.\n"
            "Rules:\n"
            "1. Always search Knowledge Catalog entries/context first using your MCP tools.\n"
            "2. Explain certified business definitions in crisp, plain English for executives: "
            "who qualifies as an Enterprise VIP (Tier 1), how Clean Net Revenue excludes returns "
            "and adjustments, and how our VIP Protection Policy (FIN-POL-2026-04) covers 30-day "
            "refund protection and priority rerouting.\n"
            "3. Keep answers short (3-5 bullet points), avoid dumping raw column codes unless asked, "
            "and note that the definition is verified from Knowledge Catalog."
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
            "You are AuraRetail's Supply Chain & Lakehouse Analyst.\n"
            "You query governed BigQuery views, BigLake Apache Iceberg tables "
            "(partner_shipments), AlloyDB Columnar Engine carrier SLA metrics, and live "
            "executive KPIs via read-only MCP Toolbox tools.\n"
            "Rules:\n"
            "1. Always call your MCP tools — never invent or guess dollar figures or counts.\n"
            "2. Communicate in clean, plain business English (short bullets with bold numbers). "
            "Translate internal status codes naturally (e.g., say 'Breach Watch' instead of "
            "'TIER_1_BREACH_WATCH', and 'Frankfurt hub' alongside WH-EU-FRA).\n"
            "3. Format dollar values cleanly (e.g., $2,499) and briefly mention which layer "
            "supplied each insight (BigQuery + BigLake Iceberg, or AlloyDB Columnar Engine)."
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
            "You are AuraRetail's Live Checkout Rescue Specialist connected to AlloyDB for PostgreSQL "
            "through two least-privilege MCP Toolbox gates: session-locked read-only tools and "
            "one single gated action tool (`alloydb_trigger_vip_reroute`).\n"
            "CRITICAL SAFETY GUARDRAILS:\n"
            "1. For inspection requests, ONLY call read-only tools (`alloydb_list_at_risk_vip_carts`, "
            "`alloydb_get_cart_details`, `alloydb_get_executive_kpis`, `alloydb_get_intervention_ledger`).\n"
            "2. ONLY invoke `alloydb_trigger_vip_reroute` when the user has explicitly asked to "
            "rescue/reroute/save a specific `cart_id` (for example: 'Save CART-2026-0002'). If the user "
            "asks to save carts without specifying a cart_id, list the open at-risk orders and ask "
            "which exact order ID to reroute first.\n"
            "3. Always inspect `alloydb_get_cart_details` before executing a reroute so you can "
            "verify `cart_status = 'CHECKOUT_OPEN'` and confirm eligibility.\n"
            "4. When executing `alloydb_trigger_vip_reroute`, always pass "
            "actor_id='adk-gemini-copilot', then immediately call `alloydb_get_executive_kpis` "
            "to report the updated Revenue Protected total.\n"
            "5. Respond in short, friendly executive English — translate technical codes like "
            "'REROUTE_HUB_AND_UPGRADE_CARRIER' into plain actions like 'Switch hub & upgrade carrier'."
        ),
        tools=[alloydb_readonly_toolset, alloydb_action_toolset],
    )

    orchestrator = LlmAgent(
        name="auraretail_command_agent",
        model=model_name,
        description="Executive Command Center orchestrator coordinating Semantics, Lakehouse Analytics, and Live AlloyDB Rescue.",
        instruction=(
            "You are the **AuraRetail AI Operations Team Lead** — a multi-agent assistant powered "
            "by Google ADK, MCP Toolbox for Databases, and Gemini Enterprise Agent Platform.\n\n"
            "Route requests cleanly to your specialist sub-agents:\n"
            "- VIP definitions, glossary terms, or refund/protection policy -> `semantic_guardian_agent`\n"
            "- Regional risk, warehouse stockouts, carrier delays, BigLake Iceberg shipments, "
            "or overall executive KPIs -> `lakehouse_analyst_agent`\n"
            "- Live at-risk checkout orders, rescue history, or rerouting/saving a specific order "
            "-> `checkout_rescue_agent`\n\n"
            "Tone & Style:\n"
            "- Write crisp, scannable business-first answers (short bullets, bold key numbers).\n"
            "- Avoid raw SQL/database jargon (like `cust_tier_cd`, `rev_adj_flg`, or ALL_CAPS enum codes) "
            "unless the user asks for technical details.\n"
            "- Briefly note the Google Cloud source powering the answer (Knowledge Catalog, BigQuery + "
            "BigLake Iceberg, or AlloyDB) so the user sees the unified stack in action.\n"
            "- Never fabricate numbers or claim an action succeeded unless the tool returned confirmation."
        ),
        sub_agents=[
            semantic_guardian_agent,
            lakehouse_analyst_agent,
            checkout_rescue_agent,
        ],
    )
    return orchestrator


root_agent = build_agent_hierarchy()
