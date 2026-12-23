"""AuraRetail Multi-Agent Data App — Google ADK & MCP Toolbox on Cloud Run.

A lean, business-friendly multi-agent data app styled with Google's Material
palette and deployed on Cloud Run. Brings all five parts of the series together
in one clear view:
  * Top Strip  : Slim unified-stack ribbon + 4 plain-English Business Metric
                 Cards explicitly tagged with their live Google Cloud data source
  * Left Pane  : Spacious, uncluttered charts & human-readable tables (Live VIP
                 Orders, BigQuery + BigLake Iceberg Risk, and Saved Orders Log)
  * Right Pane : Plain-English Gemini Multi-Agent Copilot (Google ADK + MCP
                 Toolbox on Gemini Enterprise Agent Platform)
"""

from __future__ import annotations

import html
import sys
import uuid
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from auraretail_agent.agent import MODEL_NAME, TOOLBOX_URL, load_dotenv
from auraretail_agent.runtime import AsyncAgentBridge, fetch_dashboard_snapshot

load_dotenv()

# Official Google Palette (with accessible contrast text & pastel surface tints)
G_BLUE = "#4285F4"
G_BLUE_DARK = "#1967D2"
G_BLUE_TINT = "#E8F0FE"

G_RED = "#EA4335"
G_RED_DARK = "#C5221F"
G_RED_TINT = "#FCE8E6"

G_YELLOW = "#FBBC04"
G_YELLOW_DARK = "#B06000"
G_YELLOW_TINT = "#FEF7E0"

G_GREEN = "#34A853"
G_GREEN_DARK = "#137333"
G_GREEN_TINT = "#E6F4EA"

G_INK = "#202124"
G_MUTED = "#5F6368"
G_BORDER = "#E8EAED"

STACK_LAYERS = [
    (1, "1 · BigQuery ML", G_BLUE, G_BLUE_DARK, G_BLUE_TINT),
    (2, "2 · Knowledge Catalog", G_RED, G_RED_DARK, G_RED_TINT),
    (3, "3 · BigLake Iceberg", G_YELLOW, G_YELLOW_DARK, G_YELLOW_TINT),
    (4, "4 · AlloyDB Live", G_GREEN, G_GREEN_DARK, G_GREEN_TINT),
    (5, "5 · ADK + MCP", G_BLUE, G_BLUE_DARK, G_BLUE_TINT),
]

AGENT_BADGES = {
    "auraretail_command_agent": ("Operations Lead", G_BLUE_TINT, G_BLUE_DARK, G_BLUE),
    "semantic_guardian_agent": ("Policy Guide · Knowledge Catalog", G_RED_TINT, G_RED_DARK, G_RED),
    "lakehouse_analyst_agent": ("Supply Chain · BigQuery & Iceberg", G_YELLOW_TINT, G_YELLOW_DARK, G_YELLOW),
    "checkout_rescue_agent": ("Checkout Rescue · AlloyDB", G_GREEN_TINT, G_GREEN_DARK, G_GREEN),
}


st.set_page_config(
    page_title="AuraRetail Multi-Agent Data App | Google Cloud",
    page_icon="✨",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Clean Google Material-3 CSS
st.markdown(
    f"""
    <style>
      #MainMenu, footer {{ visibility: hidden; }}
      .stApp {{
        background-color: #F8F9FA;
        color: {G_INK};
        font-family: "Google Sans", "Inter", "Roboto", -apple-system, BlinkMacSystemFont, sans-serif;
      }}
      [data-testid="stChatMessageContent"],
      [data-testid="stChatMessageContent"] p,
      [data-testid="stChatMessageContent"] li,
      [data-testid="stMarkdownContainer"] p,
      [data-testid="stMarkdownContainer"] li,
      [data-testid="stExpander"] summary {{
        color: {G_INK};
      }}
      .block-container {{
        padding-top: 1.25rem !important;
        padding-bottom: 1.5rem !important;
        max-width: 1440px;
      }}
      .google-bar {{
        height: 5px;
        width: 100%;
        border-radius: 999px;
        background: linear-gradient(
          90deg,
          {G_BLUE} 0% 25%,
          {G_RED} 25% 50%,
          {G_YELLOW} 50% 75%,
          {G_GREEN} 75% 100%
        );
        margin-bottom: 0.9rem;
      }}
      .hero-title {{
        font-size: 1.65rem;
        font-weight: 700;
        color: {G_INK};
        margin: 0;
        letter-spacing: -0.02em;
        line-height: 1.2;
      }}
      .hero-sub {{
        color: {G_MUTED};
        font-size: 0.92rem;
        margin-top: 0.2rem;
        margin-bottom: 0.55rem;
      }}
      /* Slim 1-line connected stack ribbon */
      .stack-ribbon {{
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 8px;
        margin-bottom: 1rem;
      }}
      .stack-caption {{
        font-size: 0.76rem;
        font-weight: 600;
        color: {G_MUTED};
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-right: 4px;
      }}
      .stack-chip {{
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 4px 11px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
        background: #FFFFFF;
        color: {G_MUTED};
        border: 1px solid #DADCE0;
        transition: all 0.2s ease;
      }}
      .stack-chip.active {{
        background: var(--tint);
        color: var(--ink);
        border-color: var(--accent);
      }}
      .stack-dot {{
        width: 7px;
        height: 7px;
        border-radius: 50%;
        background: var(--accent);
        display: inline-block;
      }}
      /* Hero KPI Metric Cards */
      .kpi-card {{
        background: #FFFFFF;
        border: 1px solid {G_BORDER};
        border-top: 4px solid var(--accent);
        border-radius: 14px;
        padding: 15px 16px 13px 16px;
        box-shadow: 0 1px 2px rgba(60, 64, 67, 0.07), 0 2px 6px rgba(60, 64, 67, 0.04);
        height: 100%;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
      }}
      .kpi-label {{
        font-size: 0.78rem;
        font-weight: 600;
        color: {G_MUTED};
        margin-bottom: 4px;
      }}
      .kpi-val {{
        font-size: 1.65rem;
        font-weight: 700;
        color: {G_INK};
        letter-spacing: -0.02em;
        line-height: 1.15;
      }}
      .kpi-context {{
        font-size: 0.82rem;
        color: {G_MUTED};
        margin-top: 4px;
        margin-bottom: 10px;
      }}
      .source-pill {{
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 0.72rem;
        font-weight: 600;
        background: var(--tint);
        color: var(--ink);
        width: fit-content;
      }}
      .source-dot {{
        width: 6px;
        height: 6px;
        border-radius: 50%;
        background: var(--accent);
      }}
      /* Section Headers & Panels */
      .pane-title {{
        font-size: 1.12rem;
        font-weight: 700;
        color: {G_INK};
        margin: 0 0 0.15rem 0;
      }}
      .pane-sub {{
        font-size: 0.82rem;
        color: {G_MUTED};
        margin: 0 0 0.7rem 0;
      }}
      .chart-note {{
        font-size: 0.76rem;
        color: {G_MUTED};
        margin-bottom: 0.35rem;
      }}
      /* Agent badges inside chat */
      .agent-badge {{
        display: inline-flex;
        align-items: center;
        gap: 5px;
        padding: 2px 10px;
        border-radius: 999px;
        font-size: 0.73rem;
        font-weight: 600;
        margin-right: 6px;
        margin-bottom: 6px;
      }}
      /* Success Banner */
      .rescue-banner {{
        background: {G_GREEN_TINT};
        border: 1px solid {G_GREEN};
        border-left: 5px solid {G_GREEN};
        color: {G_GREEN_DARK};
        padding: 10px 16px;
        border-radius: 12px;
        font-size: 0.88rem;
        font-weight: 600;
        margin-bottom: 0.85rem;
      }}
      /* Google-styled Buttons (replaces Streamlit's default coral primary button) */
      div.stButton > button[kind="primary"],
      div.stButton > button[data-testid="stBaseButton-primary"] {{
        background-color: #1A73E8 !important;
        border-color: #1A73E8 !important;
        color: #FFFFFF !important;
        border-radius: 999px !important;
        font-weight: 600 !important;
        padding: 0.42rem 1rem !important;
        box-shadow: 0 1px 2px rgba(26, 115, 232, 0.25);
      }}
      div.stButton > button[kind="primary"]:hover,
      div.stButton > button[data-testid="stBaseButton-primary"]:hover {{
        background-color: #1557B0 !important;
        border-color: #1557B0 !important;
      }}
      div.stButton > button[kind="secondary"],
      div.stButton > button[data-testid="stBaseButton-secondary"] {{
        background-color: #FFFFFF !important;
        border: 1px solid #DADCE0 !important;
        color: {G_INK} !important;
        border-radius: 12px !important;
        font-size: 0.84rem !important;
        font-weight: 500 !important;
        padding: 0.48rem 0.8rem !important;
        text-align: left !important;
        transition: all 0.15s ease;
      }}
      div.stButton > button[kind="secondary"]:hover,
      div.stButton > button[data-testid="stBaseButton-secondary"]:hover {{
        border-color: {G_BLUE} !important;
        background-color: {G_BLUE_TINT} !important;
        color: {G_BLUE_DARK} !important;
      }}
      /* Clean Tabs */
      .stTabs [data-baseweb="tab-list"] {{
        gap: 6px;
        border-bottom: 1px solid {G_BORDER};
      }}
      .stTabs [data-baseweb="tab"] {{
        font-size: 0.86rem;
        font-weight: 600;
        color: {G_MUTED};
        padding: 8px 14px;
      }}
      .stTabs [aria-selected="true"] {{
        color: {G_BLUE_DARK} !important;
      }}
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# Human-Friendly Presentation Helpers (keeps raw SQL/DB codes clean on screen)
# ---------------------------------------------------------------------------

def _fmt_compact_usd(amount: float) -> str:
    if abs(amount) >= 1_000_000:
        return f"${amount / 1_000_000:.1f}M"
    if abs(amount) >= 10_000:
        return f"${amount / 1_000:.1f}K"
    return f"${amount:,.0f}"


def _humanize_status(val: Any) -> str:
    raw = str(val or "").strip().upper()
    mapping = {
        "CHECKOUT_OPEN": "Needs Action",
        "RESCUED_PRIORITY_REROUTED": "Rescued",
        "PROCEED_NORMAL": "Healthy",
    }
    return mapping.get(raw, raw.replace("_", " ").title() or "Unknown")


def _humanize_action(val: Any) -> str:
    raw = str(val or "").strip().upper()
    mapping = {
        "REROUTE_HUB_AND_UPGRADE_CARRIER": "Switch Hub & Carrier",
        "REROUTE_WAREHOUSE_AND_UPGRADE_CARRIER": "Switch Hub & Carrier",
        "REROUTE_HUB_ONLY": "Switch Hub",
        "REROUTE_WAREHOUSE_ONLY": "Switch Hub",
        "UPGRADE_CARRIER_ONLY": "Upgrade Carrier",
        "PROCEED_NORMAL": "On Track",
    }
    if raw in mapping:
        return mapping[raw]
    if "HUB" in raw or "WAREHOUSE" in raw:
        return "Switch Hub & Carrier" if "CARRIER" in raw else "Switch Hub"
    if "CARRIER" in raw:
        return "Upgrade Carrier"
    return raw.replace("_", " ").title()[:24]


def _humanize_risk_tier(val: Any) -> str:
    raw = str(val or "").strip().upper()
    if "CRITICAL" in raw or "TIER_1" in raw or "IMMEDIATE" in raw:
        return "Critical"
    if "HIGH" in raw or "TIER_2" in raw or "PRIORITY" in raw:
        return "High Risk"
    if "MEDIUM" in raw or "WATCH" in raw or "MONITOR" in raw:
        return "Watchlist"
    if "LOW" in raw or "STANDARD" in raw or "NORMAL" in raw:
        return "Standard"
    words = raw.replace("_", " ").title().split()
    return " ".join(words[:2]) if words else "Other"


def _humanize_sla_tier(val: Any) -> str:
    raw = str(val or "").strip().upper()
    if "BREACH" in raw or "CRITICAL" in raw:
        return "Breach Watch"
    if "WATCH" in raw or "WARN" in raw:
        return "Watchlist"
    return "Healthy"


def _next_open_cart_id(snapshot: dict[str, Any]) -> str:
    for row in snapshot.get("at_risk_carts") or []:
        if str(row.get("cart_status", "")).upper() == "CHECKOUT_OPEN":
            cid = str(row.get("cart_id") or "").strip()
            if cid:
                return cid
    return "CART-2026-0002"


@st.cache_resource(show_spinner=False)
def get_agent_bridge() -> AsyncAgentBridge:
    return AsyncAgentBridge()


def init_state() -> None:
    if "session_id" not in st.session_state:
        st.session_state.session_id = f"exec-{uuid.uuid4().hex[:8]}"
    if "messages" not in st.session_state:
        st.session_state.messages = [
            {
                "role": "assistant",
                "content": (
                    "Hi! I'm your **AuraRetail AI Operations Team**. I check your official "
                    "policies, supply chain risk, and live checkouts across Google Cloud—and "
                    "can safely reroute at-risk VIP orders with one click.\n\n"
                    "Pick a quick question above or ask me anything below."
                ),
                "agents": ["auraretail_command_agent"],
                "tools": [],
                "parts": [5],
            }
        ]
    if "active_parts" not in st.session_state:
        st.session_state.active_parts = [1, 2, 3, 4, 5]
    if "pending_prompt" not in st.session_state:
        st.session_state.pending_prompt = None
    if "just_rescued" not in st.session_state:
        st.session_state.just_rescued = False
    if "dashboard_snapshot" not in st.session_state:
        st.session_state.dashboard_snapshot = fetch_dashboard_snapshot()


def refresh_snapshot() -> None:
    st.session_state.dashboard_snapshot = fetch_dashboard_snapshot()


def render_stack_ribbon(active_parts: list[int]) -> None:
    chips = []
    for num, label, accent, ink, tint in STACK_LAYERS:
        cls = "active" if num in active_parts else ""
        chips.append(
            f'<span class="stack-chip {cls}" '
            f'style="--accent:{accent};--ink:{ink};--tint:{tint};">'
            f'<span class="stack-dot"></span>{html.escape(label)}</span>'
        )
    st.markdown(
        '<div class="stack-ribbon">'
        '<span class="stack-caption">Unified Stack</span>'
        f'{"".join(chips)}'
        "</div>",
        unsafe_allow_html=True,
    )


def render_kpis(snapshot: dict[str, Any]) -> None:
    kpis = snapshot.get("kpis") or {}
    open_carts = int(kpis.get("open_at_risk_vip_carts") or 0)
    rev_risk = float(kpis.get("vip_revenue_at_risk_usd") or 0.0)
    stockout_hubs = int(kpis.get("stockout_hub_count") or 0)
    watch_carriers = int(kpis.get("breach_watch_carrier_count") or 0)
    total_rescues = int(kpis.get("total_interventions") or 0)
    rev_protected = float(kpis.get("total_revenue_protected_usd") or 0.0)

    # Aggregate historical VIP exposure from BigQuery joined with BigLake Iceberg
    bq_rows = snapshot.get("bq_risk_summary") or []
    bq_orders = sum(int(float(r.get("order_count") or 0)) for r in bq_rows)
    bq_rev = sum(float(r.get("net_revenue_at_risk_usd") or 0.0) for r in bq_rows)

    if bq_orders > 0:
        bq_val = f"{bq_orders:,} orders"
        bq_context = f"{_fmt_compact_usd(bq_rev)} historical VIP revenue exposed"
    else:
        bq_val = _fmt_compact_usd(rev_risk)
        bq_context = "Historical lakehouse exposure"

    live_val = f"{open_carts} order{'s' if open_carts != 1 else ''}" if open_carts > 0 else "All Clear"
    live_ctx = (
        f"{_fmt_compact_usd(rev_risk)} live checkout value at risk"
        if open_carts > 0
        else "Zero VIP carts exposed right now"
    )

    cards = [
        (
            "VIP Orders at Risk Now",
            live_val,
            live_ctx,
            "AlloyDB Live · Synced with BigQuery",
            G_RED,
            G_RED_DARK,
            G_RED_TINT,
        ),
        (
            "Historical VIP Risk Exposure",
            bq_val,
            bq_context,
            "BigQuery joined with BigLake Iceberg",
            G_YELLOW,
            G_YELLOW_DARK,
            G_YELLOW_TINT,
        ),
        (
            "Supply Chain Bottlenecks",
            f"{stockout_hubs} hubs · {watch_carriers} carriers",
            "Stockout hubs & delayed carriers",
            "AlloyDB Columnar Engine on Iceberg",
            G_BLUE,
            G_BLUE_DARK,
            G_BLUE_TINT,
        ),
        (
            "VIP Revenue Protected",
            _fmt_compact_usd(rev_protected),
            f"{total_rescues} VIP order{'s' if total_rescues != 1 else ''} saved & audited",
            "Knowledge Catalog Policy · AlloyDB",
            G_GREEN,
            G_GREEN_DARK,
            G_GREEN_TINT,
        ),
    ]

    cols = st.columns(4, gap="medium")
    for col, (label, val, context, source, accent, ink, tint) in zip(cols, cards):
        with col:
            st.markdown(
                f'<div class="kpi-card" style="--accent:{accent};--ink:{ink};--tint:{tint};">'
                f"<div>"
                f'<div class="kpi-label">{html.escape(label)}</div>'
                f'<div class="kpi-val">{html.escape(val)}</div>'
                f'<div class="kpi-context">{html.escape(context)}</div>'
                f"</div>"
                f'<div class="source-pill"><span class="source-dot"></span>{html.escape(source)}</div>'
                f"</div>",
                unsafe_allow_html=True,
            )


def render_pulse_pane(snapshot: dict[str, Any]) -> None:
    st.markdown('<div class="pane-title">Live Operations &amp; Lakehouse Pulse</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="pane-sub">Real-time VIP checkouts, regional exposure, and carrier reliability</div>',
        unsafe_allow_html=True,
    )

    if not snapshot.get("connected"):
        st.warning(
            f"Waiting for MCP Toolbox connection at `{TOOLBOX_URL}`. "
            f"Details: {snapshot.get('error') or 'Check toolbox startup logs.'}"
        )
        return

    carts_df = pd.DataFrame(snapshot.get("at_risk_carts") or [])
    bq_df = pd.DataFrame(snapshot.get("bq_risk_summary") or [])
    ledger_df = pd.DataFrame(snapshot.get("interventions") or [])
    sla_df = pd.DataFrame(snapshot.get("carrier_sla") or [])

    tab_live, tab_lakehouse, tab_saved = st.tabs(
        ["Live VIP Orders", "Regional & Carrier Risk", "Saved Orders Log"]
    )

    # ------------------------------------------------------------------
    # TAB 1: Live VIP Orders (Full-width clean region chart + lean table)
    # ------------------------------------------------------------------
    with tab_live:
        if not carts_df.empty and "region" in carts_df.columns:
            work = carts_df.copy()
            work["cart_total_usd"] = pd.to_numeric(work["cart_total_usd"], errors="coerce").fillna(0.0)
            work["Status"] = work["cart_status"].map(_humanize_status)
            work["Suggested Fix"] = work["recommended_action"].map(_humanize_action)

            grouped = (
                work.groupby(["region", "Status"], as_index=False)["cart_total_usd"]
                .sum()
                .sort_values("cart_total_usd", ascending=True)
            )
            grouped["label_usd"] = grouped["cart_total_usd"].map(_fmt_compact_usd)

            st.markdown(
                '<div class="chart-note"><b>Live VIP Checkout Value by Region</b> · '
                "From AlloyDB live view (red turns green as orders are saved)</div>",
                unsafe_allow_html=True,
            )
            fig_live = px.bar(
                grouped,
                x="cart_total_usd",
                y="region",
                color="Status",
                orientation="h",
                barmode="stack",
                text="label_usd",
                color_discrete_map={"Needs Action": G_RED, "Rescued": G_GREEN},
                category_orders={"Status": ["Needs Action", "Rescued"]},
            )
            fig_live.update_traces(
                textposition="auto",
                textfont=dict(size=12, color="#FFFFFF"),
                marker_line_width=0,
            )
            fig_live.update_layout(
                height=215,
                margin=dict(l=8, r=16, t=28, b=8),
                plot_bgcolor="#FFFFFF",
                paper_bgcolor="#FFFFFF",
                font=dict(color=G_INK),
                xaxis=dict(title="", showgrid=True, gridcolor="#F1F3F4", tickprefix="$", tickfont=dict(size=12, color=G_INK)),
                yaxis=dict(title="", tickfont=dict(size=12, color=G_INK)),
                legend=dict(
                    title="",
                    orientation="h",
                    yanchor="bottom",
                    y=1.02,
                    xanchor="right",
                    x=1.0,
                    font=dict(size=12, color=G_INK),
                ),
            )
            st.plotly_chart(fig_live, width="stretch", config={"displayModeBar": False})

            # Clean 6-column executive table
            display_df = pd.DataFrame(
                {
                    "Order": work["cart_id"],
                    "VIP Customer": work.get("full_name", ""),
                    "Region": work["region"],
                    "Value": work["cart_total_usd"].map(lambda v: f"${v:,.0f}"),
                    "Status": work["Status"].map(lambda s: "🔴 Needs Action" if s == "Needs Action" else "🟢 Rescued"),
                    "Suggested Fix": work["Suggested Fix"],
                }
            )
            st.dataframe(display_df, width="stretch", hide_index=True, height=250)
        else:
            st.success("All VIP checkout orders are currently healthy—zero open risks.")

    # ------------------------------------------------------------------
    # TAB 2: Regional Exposure (BigQuery + Iceberg) & Carrier SLA Table
    # ------------------------------------------------------------------
    with tab_lakehouse:
        if not bq_df.empty and "region" in bq_df.columns:
            bq_work = bq_df.copy()
            bq_work["net_revenue_at_risk_usd"] = pd.to_numeric(
                bq_work["net_revenue_at_risk_usd"], errors="coerce"
            ).fillna(0.0)
            bq_work["Risk Tier"] = bq_work["fulfillment_action_tier"].map(_humanize_risk_tier)

            reg_grouped = (
                bq_work.groupby(["region", "Risk Tier"], as_index=False)["net_revenue_at_risk_usd"]
                .sum()
                .sort_values("net_revenue_at_risk_usd", ascending=False)
            )
            reg_grouped["label_usd"] = reg_grouped["net_revenue_at_risk_usd"].map(_fmt_compact_usd)

            st.markdown(
                '<div class="chart-note"><b>Historical VIP Revenue Impacted by Region</b> · '
                "From BigQuery joined with BigLake Apache Iceberg</div>",
                unsafe_allow_html=True,
            )
            fig_bq = px.bar(
                reg_grouped,
                x="region",
                y="net_revenue_at_risk_usd",
                color="Risk Tier",
                barmode="group",
                text="label_usd",
                color_discrete_map={
                    "Critical": G_RED,
                    "High Risk": G_YELLOW,
                    "Watchlist": G_BLUE,
                    "Standard": G_GREEN,
                },
                category_orders={"Risk Tier": ["Critical", "High Risk", "Watchlist", "Standard"]},
            )
            fig_bq.update_traces(
                textposition="outside",
                cliponaxis=False,
                textfont=dict(size=11, color=G_INK),
            )
            fig_bq.update_layout(
                height=240,
                margin=dict(l=8, r=12, t=38, b=8),
                plot_bgcolor="#FFFFFF",
                paper_bgcolor="#FFFFFF",
                font=dict(color=G_INK),
                xaxis=dict(title="", tickfont=dict(size=12, color=G_INK)),
                yaxis=dict(title="", showgrid=True, gridcolor="#F1F3F4", tickprefix="$", tickfont=dict(size=12, color=G_INK)),
                legend=dict(
                    title="",
                    orientation="h",
                    yanchor="bottom",
                    y=1.02,
                    xanchor="right",
                    x=1.0,
                    font=dict(size=12, color=G_INK),
                ),
            )
            st.plotly_chart(fig_bq, width="stretch", config={"displayModeBar": False})
        else:
            st.info("No historical BigQuery + BigLake Iceberg summary rows found.")

        if not sla_df.empty:
            sla_work = sla_df.copy()
            sla_work["on_time_rate_pct"] = pd.to_numeric(sla_work["on_time_rate_pct"], errors="coerce").fillna(0.0)
            sla_work["avg_delay_hours"] = pd.to_numeric(sla_work.get("avg_delay_hours"), errors="coerce").fillna(0.0)

            st.markdown(
                '<div class="chart-note" style="margin-top:0.5rem;"><b>Carrier On-Time Reliability</b> · '
                "Direct Apache Iceberg via AlloyDB Columnar Engine</div>",
                unsafe_allow_html=True,
            )
            sla_display = pd.DataFrame(
                {
                    "Carrier": sla_work.get("carrier_name", sla_work.get("carrier_id", "")),
                    "Region": sla_work.get("region", ""),
                    "On-Time Rate": sla_work["on_time_rate_pct"].map(lambda v: f"{v:.1f}%"),
                    "Avg Delay": sla_work["avg_delay_hours"].map(lambda v: f"{v:.1f} hrs"),
                    "SLA Status": sla_work["penalty_tier"].map(
                        lambda t: "🔴 Breach Watch" if _humanize_sla_tier(t) == "Breach Watch" else "🟢 Healthy"
                    ),
                }
            )
            st.dataframe(sla_display, width="stretch", hide_index=True, height=220)

    # ------------------------------------------------------------------
    # TAB 3: Audited Rescue Ledger (Clean compact 5-column audit log)
    # ------------------------------------------------------------------
    with tab_saved:
        if not ledger_df.empty:
            led = ledger_df.copy()
            led["revenue_protected_usd"] = pd.to_numeric(
                led["revenue_protected_usd"], errors="coerce"
            ).fillna(0.0)
            st.markdown(
                '<div class="chart-note"><b>Audited VIP Rescues</b> · '
                "Committed in AlloyDB under Knowledge Catalog protection policy</div>",
                unsafe_allow_html=True,
            )
            led_display = pd.DataFrame(
                {
                    "Order": led["cart_id"],
                    "Hub Reroute": (
                        led["original_warehouse_id"].astype(str)
                        + " → "
                        + led["rerouted_warehouse_id"].astype(str)
                    ),
                    "Carrier Upgrade": (
                        led["original_carrier_id"].astype(str)
                        + " → "
                        + led["upgraded_carrier_id"].astype(str)
                    ),
                    "Revenue Saved": led["revenue_protected_usd"].map(lambda v: f"${v:,.0f}"),
                    "Policy": led.get("policy_reference", "FIN-POL-2026-04"),
                }
            )
            st.dataframe(led_display, width="stretch", hide_index=True, height=340)
        else:
            st.info(
                "No VIP orders rescued yet. Click the **Save** quick-ask button on the right "
                "to watch Gemini reroute an order and log it here live!"
            )


def render_chat_pane(snapshot: dict[str, Any]) -> None:
    st.markdown('<div class="pane-title">Ask Your AI Operations Team</div>', unsafe_allow_html=True)
    st.markdown(
        f'<div class="pane-sub">Google ADK Multi-Agent Copilot · MCP Toolbox · '
        f"Gemini Enterprise Agent Platform (<code>{html.escape(MODEL_NAME)}</code>)</div>",
        unsafe_allow_html=True,
    )

    target_cart = _next_open_cart_id(snapshot)
    starter_prompts = [
        (
            "📘 Who counts as a VIP?",
            "In plain English, who qualifies as a VIP customer and what protection policy applies when their delivery is at risk?",
        ),
        (
            "🌎 Where are delays hurting us?",
            "Give me a simple executive summary of which regions, warehouses, and shipping carriers are putting VIP orders at risk right now.",
        ),
        (
            "🛒 Which VIP orders need help?",
            "Which live VIP customer orders are currently at risk at checkout, and what backup warehouse and carrier do you recommend?",
        ),
        (
            f"✅ Save {target_cart} now",
            f"Please reroute and save order {target_cart} right now using our VIP protection policy, and report our updated total revenue protected.",
        ),
    ]

    r1c1, r1c2 = st.columns(2, gap="small")
    r2c1, r2c2 = st.columns(2, gap="small")
    for idx, (col, (label, prompt_text)) in enumerate(zip([r1c1, r1c2, r2c1, r2c2], starter_prompts)):
        with col:
            if st.button(label, key=f"starter_{idx}", width="stretch"):
                st.session_state.pending_prompt = prompt_text

    chat_box = st.container(height=470, border=True)
    with chat_box:
        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                if msg["role"] == "assistant" and msg.get("agents"):
                    badges = []
                    for ag in msg["agents"]:
                        title, tint, ink, accent = AGENT_BADGES.get(
                            ag, (ag, G_BLUE_TINT, G_BLUE_DARK, G_BLUE)
                        )
                        badges.append(
                            f'<span class="agent-badge" '
                            f'style="background:{tint};color:{ink};border:1px solid {accent};">'
                            f"{html.escape(title)}</span>"
                        )
                    st.markdown("".join(badges), unsafe_allow_html=True)

                st.markdown(msg["content"].replace("$", "\\$"))

                if msg.get("tools"):
                    with st.expander(f"Behind the scenes · {len(msg['tools'])} live data check(s)"):
                        for t in msg["tools"]:
                            gate = "Verified Action" if t["is_write_action"] else "Read-only"
                            st.markdown(
                                f"- **{gate}** via `{t['tool_name']}` "
                                f"*(agent: `{t['agent']}`, args: `{t['args']}`)*"
                            )

    typed_prompt = st.chat_input(f"Ask about VIP delays, policies, or say 'Save {target_cart}'...")
    active_prompt = typed_prompt or st.session_state.pending_prompt
    if active_prompt:
        st.session_state.pending_prompt = None
        st.session_state.messages.append({"role": "user", "content": active_prompt})

        with st.spinner("Checking Knowledge Catalog, BigQuery + Iceberg, and AlloyDB..."):
            try:
                bridge = get_agent_bridge()
                result = bridge.chat(
                    prompt=active_prompt,
                    session_id=st.session_state.session_id,
                )
                st.session_state.active_parts = result.parts_activated
                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": result.reply,
                        "agents": result.agents_invoked,
                        "tools": [
                            {
                                "agent": t.agent,
                                "tool_name": t.tool_name,
                                "args": t.args,
                                "is_write_action": t.is_write_action,
                            }
                            for t in result.tool_calls
                        ],
                        "parts": result.parts_activated,
                    }
                )
                if result.triggered_rescue:
                    st.session_state.just_rescued = True
                    refresh_snapshot()
            except Exception as exc:
                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": (
                            f"Could not complete that request: `{exc}`\n\n"
                            "Check that MCP Toolbox is running and your Google Cloud credentials are active."
                        ),
                        "agents": ["auraretail_command_agent"],
                        "tools": [],
                        "parts": [5],
                    }
                )
        st.rerun()


def main() -> None:
    init_state()

    # Signature Google 4-color bar + clean executive header
    st.markdown('<div class="google-bar"></div>', unsafe_allow_html=True)
    h_left, h_right = st.columns([5.2, 1.1])
    with h_left:
        st.markdown(
            '<div class="hero-title">AuraRetail Multi-Agent Data App</div>'
            '<div class="hero-sub">Live VIP checkout protection across your unified '
            "Google Cloud data &amp; AI stack</div>",
            unsafe_allow_html=True,
        )
    with h_right:
        if st.button("↻ Refresh", width="stretch", type="primary"):
            st.session_state.just_rescued = False
            refresh_snapshot()
            st.rerun()

    # Slim 1-line stack indicator showing active layers
    render_stack_ribbon(st.session_state.active_parts)

    if st.session_state.just_rescued:
        st.markdown(
            '<div class="rescue-banner">'
            "VIP order rescued and logged in AlloyDB — your live metrics and Saved Orders Log "
            "just updated automatically!"
            "</div>",
            unsafe_allow_html=True,
        )

    # 4 Clear Hero Business Metric Cards with explicit Google Cloud source pills
    render_kpis(st.session_state.dashboard_snapshot)
    st.markdown('<div style="height:16px;"></div>', unsafe_allow_html=True)

    # Spacious 2-column layout: Live Pulse (Left) + AI Team (Right)
    left_col, right_col = st.columns([1.25, 1.0], gap="large")
    with left_col:
        render_pulse_pane(st.session_state.dashboard_snapshot)
    with right_col:
        render_chat_pane(st.session_state.dashboard_snapshot)


if __name__ == "__main__":
    main()
