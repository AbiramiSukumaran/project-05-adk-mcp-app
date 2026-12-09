"""AuraRetail Executive Command Center — Multi-Agent App with Google ADK & MCP Toolbox.

A colorful (official Google palette), lightweight Command Center deployed on
Cloud Run that brings ALL FIVE PARTS of the Enterprise Agentic Data Science
Series together in one single browser tab:
  * Top Bar    : Interactive Part 1 -> Part 5 Storyboard + 4 Google-colored KPIs
  * Left Pane  : Live Operations & Lakehouse Pulse (real-time charts, open VIP
                 cart risk queue, and immutable rescue ledger via MCP Toolbox)
  * Right Pane : Gemini Multi-Agent Copilot powered by Google ADK, MCP Toolbox
                 for Databases, and Gemini Enterprise Agent Platform
"""

from __future__ import annotations

import sys
import uuid
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from auraretail_agent.agent import MODEL_NAME, TOOLBOX_URL, load_dotenv
from auraretail_agent.runtime import AsyncAgentBridge, fetch_dashboard_snapshot

load_dotenv()

# Official Google Brand Palette
G_BLUE = "#4285F4"
G_RED = "#EA4335"
G_YELLOW = "#FBBC04"
G_GREEN = "#34A853"
G_SLATE = "#202124"
G_MUTED = "#5F6368"

PART_META = [
    (1, "Part 1", "BigQuery ML", "Churn & Revenue", G_BLUE),
    (2, "Part 2", "Knowledge Catalog", "Semantics & Policy", G_RED),
    (3, "Part 3", "BigLake Iceberg", "Zero-Copy Lakehouse", G_YELLOW),
    (4, "Part 4", "AlloyDB Ops", "Sync + Columnar Engine", G_GREEN),
    (5, "Part 5", "ADK + MCP", "Command Center", G_BLUE),
]

AGENT_BADGES = {
    "auraretail_command_agent": ("Orchestrator", G_BLUE),
    "semantic_guardian_agent": ("Semantic Guardian (Part 2)", G_RED),
    "lakehouse_analyst_agent": ("Lakehouse Analyst (Parts 1 & 3)", G_YELLOW),
    "checkout_rescue_agent": ("Checkout Rescue Agent (Part 4)", G_GREEN),
}

STARTER_PROMPTS = [
    (
        "Verify Policy (Part 2)",
        G_RED,
        "Verify what cust_tier_cd = 1 means and summarize policy FIN-POL-2026-04 from Knowledge Catalog.",
    ),
    (
        "Lakehouse KPIs (Parts 1 & 3)",
        G_YELLOW,
        "Give me an executive summary of our live VIP revenue at risk alongside BigLake Iceberg fulfillment risk and carrier SLA watchlists.",
    ),
    (
        "Inspect Live Carts (Part 4)",
        G_BLUE,
        "Which open Enterprise VIP carts in AlloyDB are at risk right now, and what fallback warehouse and carrier are recommended?",
    ),
    (
        "Rescue CART-2026-0002",
        G_GREEN,
        "Please rescue CART-2026-0002 now under policy FIN-POL-2026-04 and report the updated Revenue Protected KPI.",
    ),
]


st.set_page_config(
    page_title="AuraRetail Executive Command Center | Google Cloud",
    page_icon="✨",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Material-3 inspired Google-colored CSS styling
st.markdown(
    f"""
    <style>
      .stApp {{
        background-color: #F8F9FA;
        color: {G_SLATE};
      }}
      .google-bar {{
        height: 6px;
        width: 100%;
        border-radius: 999px;
        background: linear-gradient(90deg, {G_BLUE} 0% 25%, {G_RED} 25% 50%, {G_YELLOW} 50% 75%, {G_GREEN} 75% 100%);
        margin-bottom: 0.75rem;
      }}
      .hero-title {{
        font-size: 1.75rem;
        font-weight: 700;
        color: {G_SLATE};
        margin: 0;
        line-height: 1.2;
      }}
      .hero-sub {{
        color: {G_MUTED};
        font-size: 0.94rem;
        margin-top: 0.25rem;
        margin-bottom: 0.9rem;
      }}
      .part-strip {{
        display: grid;
        grid-template-columns: repeat(5, 1fr);
        gap: 10px;
        margin-bottom: 1rem;
      }}
      .part-pill {{
        background: #FFFFFF;
        border: 1px solid #DADCE0;
        border-top: 4px solid var(--accent);
        border-radius: 12px;
        padding: 10px 12px;
        transition: all 0.2s ease;
        box-shadow: 0 1px 2px rgba(60, 64, 67, 0.08);
      }}
      .part-pill.active {{
        background: #FFFFFF;
        border-color: var(--accent);
        box-shadow: 0 4px 12px rgba(66, 133, 244, 0.22);
        transform: translateY(-2px);
      }}
      .part-pill .p-num {{
        font-size: 0.72rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        color: var(--accent);
      }}
      .part-pill .p-name {{
        font-size: 0.92rem;
        font-weight: 700;
        color: {G_SLATE};
      }}
      .part-pill .p-sub {{
        font-size: 0.76rem;
        color: {G_MUTED};
      }}
      .kpi-card {{
        background: #FFFFFF;
        border: 1px solid #E8EAED;
        border-left: 5px solid var(--accent);
        border-radius: 12px;
        padding: 14px 16px;
        box-shadow: 0 1px 3px rgba(60, 64, 67, 0.08);
      }}
      .kpi-label {{
        font-size: 0.76rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        color: {G_MUTED};
      }}
      .kpi-val {{
        font-size: 1.65rem;
        font-weight: 800;
        color: {G_SLATE};
        margin-top: 2px;
      }}
      .kpi-note {{
        font-size: 0.76rem;
        color: var(--accent);
        font-weight: 600;
        margin-top: 2px;
      }}
      .agent-badge {{
        display: inline-block;
        padding: 2px 10px;
        border-radius: 999px;
        font-size: 0.74rem;
        font-weight: 700;
        margin-right: 6px;
        margin-bottom: 4px;
        color: #FFFFFF;
      }}
      .rescue-banner {{
        background: #E6F4EA;
        border: 1px solid {G_GREEN};
        border-left: 5px solid {G_GREEN};
        color: #137333;
        padding: 10px 14px;
        border-radius: 10px;
        font-weight: 600;
        margin-bottom: 0.75rem;
      }}
    </style>
    """,
    unsafe_allow_html=True,
)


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
                    "Welcome to the **AuraRetail Executive Command Center**! "
                    "I coordinate three specialist agents over **MCP Toolbox for Databases** "
                    "to connect **Knowledge Catalog**, **BigQuery & BigLake Iceberg**, and "
                    "**live AlloyDB operations** in one unified view.\n\n"
                    "Click any quick-start prompt above or ask me about VIP checkout risk, "
                    "policy `FIN-POL-2026-04`, or rescuing a specific cart!"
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


def render_storyboard(active_parts: list[int]) -> None:
    pills_html = []
    for num, label, title, sub, color in PART_META:
        active_cls = "active" if num in active_parts else ""
        pulse = " ●" if num in active_parts else ""
        pills_html.append(
            f'<div class="part-pill {active_cls}" style="--accent:{color};">'
            f'<div class="p-num">{label}{pulse}</div>'
            f'<div class="p-name">{title}</div>'
            f'<div class="p-sub">{sub}</div>'
            f"</div>"
        )
    st.markdown(f'<div class="part-strip">{"".join(pills_html)}</div>', unsafe_allow_html=True)


def render_kpis(snapshot: dict) -> None:
    kpis = snapshot.get("kpis") or {}
    rev_risk = float(kpis.get("vip_revenue_at_risk_usd") or 0.0)
    open_carts = int(kpis.get("open_at_risk_vip_carts") or 0)
    total_rescues = int(kpis.get("total_interventions") or 0)
    rev_protected = float(kpis.get("total_revenue_protected_usd") or 0.0)
    stockout_hubs = int(kpis.get("stockout_hub_count") or 0)
    watch_carriers = int(kpis.get("breach_watch_carrier_count") or 0)

    c1, c2, c3, c4 = st.columns(4)
    cards = [
        (c1, "VIP Revenue at Risk", f"${rev_risk:,.2f}", "Open at-risk checkouts", G_RED),
        (c2, "Open At-Risk VIP Carts", f"{open_carts}", f"{stockout_hubs} stockout hub(s) · {watch_carriers} breach-watch carrier(s)", G_YELLOW),
        (c3, "Total VIP Rescues", f"{total_rescues}", "Audited in AlloyDB", G_BLUE),
        (c4, "Revenue Protected", f"${rev_protected:,.2f}", "Policy FIN-POL-2026-04", G_GREEN),
    ]
    for col, label, val, note, accent in cards:
        with col:
            st.markdown(
                f'<div class="kpi-card" style="--accent:{accent};">'
                f'<div class="kpi-label">{label}</div>'
                f'<div class="kpi-val">{val}</div>'
                f'<div class="kpi-note">{note}</div>'
                f"</div>",
                unsafe_allow_html=True,
            )


def render_pulse_pane(snapshot: dict) -> None:
    st.markdown("### Live Operations & Lakehouse Pulse")
    if not snapshot.get("connected"):
        st.warning(
            f"Waiting for live MCP Toolbox connection at `{TOOLBOX_URL}`. "
            f"Details: {snapshot.get('error') or 'Check toolbox startup logs.'}"
        )
        return

    carts_df = pd.DataFrame(snapshot.get("at_risk_carts") or [])
    bq_df = pd.DataFrame(snapshot.get("bq_risk_summary") or [])
    ledger_df = pd.DataFrame(snapshot.get("interventions") or [])
    sla_df = pd.DataFrame(snapshot.get("carrier_sla") or [])

    ch1, ch2 = st.columns(2)
    with ch1:
        if not carts_df.empty and "recommended_action" in carts_df.columns:
            carts_df["cart_total_usd"] = pd.to_numeric(carts_df["cart_total_usd"], errors="coerce").fillna(0.0)
            grouped = (
                carts_df.groupby(["recommended_action", "cart_status"], as_index=False)["cart_total_usd"]
                .sum()
            )
            fig1 = px.bar(
                grouped,
                x="cart_total_usd",
                y="recommended_action",
                color="cart_status",
                orientation="h",
                title="Live VIP Cart Value by Action & Status",
                color_discrete_map={
                    "CHECKOUT_OPEN": G_RED,
                    "RESCUED_PRIORITY_REROUTED": G_GREEN,
                },
                labels={"cart_total_usd": "Cart Value (USD)", "recommended_action": ""},
            )
            fig1.update_layout(
                height=260,
                margin=dict(l=10, r=10, t=40, b=10),
                plot_bgcolor="#FFFFFF",
                paper_bgcolor="#FFFFFF",
                legend=dict(orientation="h", y=-0.25),
            )
            st.plotly_chart(fig1, use_container_width=True)
        else:
            st.info("All Enterprise VIP carts are currently clear!")

    with ch2:
        if not bq_df.empty and "region" in bq_df.columns:
            bq_df["net_revenue_at_risk_usd"] = pd.to_numeric(
                bq_df["net_revenue_at_risk_usd"], errors="coerce"
            ).fillna(0.0)
            fig2 = px.bar(
                bq_df,
                x="region",
                y="net_revenue_at_risk_usd",
                color="fulfillment_action_tier",
                barmode="group",
                title="Historical VIP Risk (BigQuery + BigLake Iceberg)",
                color_discrete_sequence=[G_RED, G_YELLOW, G_BLUE, G_GREEN],
                labels={"net_revenue_at_risk_usd": "Net Revenue (USD)", "region": ""},
            )
            fig2.update_layout(
                height=260,
                margin=dict(l=10, r=10, t=40, b=10),
                plot_bgcolor="#FFFFFF",
                paper_bgcolor="#FFFFFF",
                legend=dict(orientation="h", y=-0.3),
            )
            st.plotly_chart(fig2, use_container_width=True)
        elif not sla_df.empty:
            sla_df["on_time_rate_pct"] = pd.to_numeric(sla_df["on_time_rate_pct"], errors="coerce")
            fig2 = px.bar(
                sla_df.head(8),
                x="carrier_name",
                y="on_time_rate_pct",
                color="penalty_tier",
                title="Carrier On-Time SLA % (AlloyDB Columnar Iceberg)",
                color_discrete_map={"TIER_1_BREACH_WATCH": G_RED, "STANDARD_SLA": G_BLUE},
            )
            fig2.update_layout(height=260, margin=dict(l=10, r=10, t=40, b=10))
            st.plotly_chart(fig2, use_container_width=True)

    tab_carts, tab_ledger, tab_sla = st.tabs(
        ["At-Risk VIP Carts (AlloyDB)", "Audited Rescue Ledger", "Carrier SLA Watch (Iceberg)"]
    )

    with tab_carts:
        if not carts_df.empty:
            display_cols = [
                c
                for c in [
                    "cart_id",
                    "full_name",
                    "region",
                    "cart_total_usd",
                    "assigned_warehouse_id",
                    "assigned_carrier_id",
                    "cart_status",
                    "recommended_action",
                ]
                if c in carts_df.columns
            ]
            st.dataframe(carts_df[display_cols], use_container_width=True, hide_index=True, height=280)
        else:
            st.success("Zero open at-risk VIP carts remaining.")

    with tab_ledger:
        if not ledger_df.empty:
            ledger_cols = [
                c
                for c in [
                    "intervention_id",
                    "cart_id",
                    "original_warehouse_id",
                    "rerouted_warehouse_id",
                    "original_carrier_id",
                    "upgraded_carrier_id",
                    "revenue_protected_usd",
                    "policy_reference",
                    "actor_id",
                ]
                if c in ledger_df.columns
            ]
            st.dataframe(ledger_df[ledger_cols], use_container_width=True, hide_index=True, height=280)
        else:
            st.info("No interventions logged yet. Ask Gemini on the right to rescue an open VIP cart!")

    with tab_sla:
        if not sla_df.empty:
            st.dataframe(sla_df, use_container_width=True, hide_index=True, height=280)
        else:
            st.info("No carrier SLA records found.")


def render_chat_pane() -> None:
    st.markdown("### Gemini Multi-Agent Copilot")
    st.caption(
        f"Powered by **Google ADK** · **MCP Toolbox for Databases** · "
        f"**Gemini Enterprise Agent Platform** (`{MODEL_NAME}`)"
    )

    # 4 colorful quick-start "Aha Moment" buttons
    b1, b2 = st.columns(2)
    b3, b4 = st.columns(2)
    btn_cols = [b1, b2, b3, b4]
    for idx, (label, _color, prompt_text) in enumerate(STARTER_PROMPTS):
        with btn_cols[idx]:
            if st.button(label, key=f"starter_{idx}", use_container_width=True):
                st.session_state.pending_prompt = prompt_text

    chat_box = st.container(height=510)
    with chat_box:
        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                if msg["role"] == "assistant" and msg.get("agents"):
                    badges = []
                    for ag in msg["agents"]:
                        title, color = AGENT_BADGES.get(ag, (ag, G_BLUE))
                        badges.append(
                            f'<span class="agent-badge" style="background:{color};">{title}</span>'
                        )
                    st.markdown("".join(badges), unsafe_allow_html=True)

                st.markdown(msg["content"])

                if msg.get("tools"):
                    with st.expander(f"Multi-Agent & MCP Toolbox Trace ({len(msg['tools'])} tool call(s))"):
                        for t in msg["tools"]:
                            gate = "GATED ACTION" if t["is_write_action"] else "READ-ONLY"
                            st.markdown(
                                f"- **`{t['agent']}`** -> `{t['tool_name']}` "
                                f"*({gate})* `args={t['args']}`"
                            )

    typed_prompt = st.chat_input("Ask Gemini about VIP risk, FIN-POL-2026-04, or rescue a cart...")
    active_prompt = typed_prompt or st.session_state.pending_prompt
    if active_prompt:
        st.session_state.pending_prompt = None
        st.session_state.messages.append({"role": "user", "content": active_prompt})

        with st.spinner("Coordinating ADK specialist agents over MCP Toolbox..."):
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
                            f"Could not complete the agent turn: `{exc}`\n\n"
                            "Verify MCP Toolbox is running on `TOOLBOX_URL` and your "
                            "Gemini Enterprise Agent Platform ADC credentials are active."
                        ),
                        "agents": ["auraretail_command_agent"],
                        "tools": [],
                        "parts": [5],
                    }
                )
        st.rerun()


def main() -> None:
    init_state()

    # Google 4-color accent bar + Header
    st.markdown('<div class="google-bar"></div>', unsafe_allow_html=True)
    h_left, h_right = st.columns([4.5, 1.2])
    with h_left:
        st.markdown(
            '<div class="hero-title">AuraRetail Executive Command Center</div>'
            '<div class="hero-sub">Part 5 Finale — Multi-Agent Operations & Lakehouse Copilot '
            "(Google ADK + MCP Toolbox on Cloud Run)</div>",
            unsafe_allow_html=True,
        )
    with h_right:
        st.write("")
        if st.button("Refresh Live KPIs", use_container_width=True, type="primary"):
            st.session_state.just_rescued = False
            refresh_snapshot()
            st.rerun()

    # Interactive 5-part Storyboard highlighting active layers
    render_storyboard(st.session_state.active_parts)

    if st.session_state.just_rescued:
        st.markdown(
            '<div class="rescue-banner">'
            "Live VIP Rescue committed in AlloyDB under FIN-POL-2026-04 — "
            "KPI cards and audit ledger refreshed automatically!"
            "</div>",
            unsafe_allow_html=True,
        )

    # 4 Google-colored Executive KPI Scorecards
    render_kpis(st.session_state.dashboard_snapshot)
    st.write("")

    # Unified Single-Tab Layout: Live Pulse (Left) + Gemini Multi-Agent Copilot (Right)
    left_col, right_col = st.columns([1.22, 1.0], gap="large")
    with left_col:
        render_pulse_pane(st.session_state.dashboard_snapshot)
    with right_col:
        render_chat_pane()


if __name__ == "__main__":
    main()
