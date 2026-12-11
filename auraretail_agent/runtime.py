"""Thread-safe ADK Runner bridge & live MCP Toolbox dashboard data loader.

Why a dedicated background asyncio event loop?
  `toolbox-adk` / `toolbox-core` async HTTP sessions bind to the active event
  loop. Keeping one long-lived daemon event loop inside Streamlit's cached
  resource prevents `RuntimeError: Event loop is closed` across UI reruns and
  preserves multi-turn ADK conversation state cleanly.
"""

from __future__ import annotations

import asyncio
import json
import os
import threading
from dataclasses import dataclass, field
from typing import Any

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types
from toolbox_core import ToolboxSyncClient

from .agent import TOOLBOX_URL, root_agent

APP_NAME = "auraretail_command_center"

# Maps MCP tool names to the series Part(s) they activate for the live Storyboard UI
TOOL_TO_PARTS: dict[str, list[int]] = {
    "kc_search_entries": [2],
    "kc_lookup_entry": [2],
    "kc_lookup_context": [2],
    "bq_get_vip_fulfillment_risk_summary": [1, 3],
    "bq_get_iceberg_partner_shipments": [3],
    "bq_get_warehouse_stockout_radar": [3],
    "alloydb_get_executive_kpis": [4, 5],
    "alloydb_list_at_risk_vip_carts": [4],
    "alloydb_get_cart_details": [4],
    "alloydb_get_carrier_sla_iceberg": [3, 4],
    "alloydb_get_intervention_ledger": [4, 5],
    "alloydb_trigger_vip_reroute": [4, 5],
}


@dataclass
class ToolTraceItem:
    agent: str
    tool_name: str
    args: dict[str, Any]
    is_write_action: bool = False


@dataclass
class AgentTurnResult:
    reply: str
    agents_invoked: list[str] = field(default_factory=list)
    tool_calls: list[ToolTraceItem] = field(default_factory=list)
    parts_activated: list[int] = field(default_factory=list)
    triggered_rescue: bool = False


class AsyncAgentBridge:
    """Runs Google ADK's async Runner on a persistent background event loop."""

    def __init__(self) -> None:
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(
            target=self._run_loop,
            name="adk-event-loop",
            daemon=True,
        )
        self._thread.start()
        self._session_service = InMemorySessionService()
        self._runner = Runner(
            agent=root_agent,
            app_name=APP_NAME,
            session_service=self._session_service,
        )
        self._initialized_sessions: set[str] = set()

    def _run_loop(self) -> None:
        asyncio.set_event_loop(self._loop)
        self._loop.run_forever()

    async def _ensure_session(self, user_id: str, session_id: str) -> None:
        key = f"{user_id}:{session_id}"
        if key in self._initialized_sessions:
            return
        existing = await self._session_service.get_session(
            app_name=APP_NAME,
            user_id=user_id,
            session_id=session_id,
        )
        if existing is None:
            await self._session_service.create_session(
                app_name=APP_NAME,
                user_id=user_id,
                session_id=session_id,
            )
        self._initialized_sessions.add(key)

    async def _chat_async(
        self,
        user_id: str,
        session_id: str,
        prompt: str,
    ) -> AgentTurnResult:
        await self._ensure_session(user_id, session_id)
        content = types.Content(role="user", parts=[types.Part.from_text(text=prompt)])

        agents_seen: list[str] = []
        tool_traces: list[ToolTraceItem] = []
        parts_set: set[int] = {5}
        final_chunks: list[str] = []
        triggered_rescue = False

        async for event in self._runner.run_async(
            user_id=user_id,
            session_id=session_id,
            new_message=content,
        ):
            author = getattr(event, "author", None) or "auraretail_command_agent"
            if author != "user" and author not in agents_seen:
                agents_seen.append(author)

            fn_calls = event.get_function_calls() if hasattr(event, "get_function_calls") else []
            for fc in fn_calls or []:
                tname = getattr(fc, "name", "") or ""
                targs = dict(getattr(fc, "args", None) or {})
                if tname == "transfer_to_agent":
                    target = str(targs.get("agent_name", ""))
                    if target and target not in agents_seen:
                        agents_seen.append(target)
                    continue
                is_write = tname == "alloydb_trigger_vip_reroute"
                if is_write:
                    triggered_rescue = True
                tool_traces.append(
                    ToolTraceItem(
                        agent=author,
                        tool_name=tname,
                        args=targs,
                        is_write_action=is_write,
                    )
                )
                for part_num in TOOL_TO_PARTS.get(tname, []):
                    parts_set.add(part_num)

            ev_content = getattr(event, "content", None)
            if ev_content and getattr(ev_content, "parts", None):
                text_parts = [
                    p.text
                    for p in ev_content.parts
                    if getattr(p, "text", None) and not getattr(p, "thought", False)
                ]
                if text_parts and (
                    not hasattr(event, "is_final_response") or event.is_final_response()
                ):
                    final_chunks.append("\n".join(text_parts))

        reply_text = "\n\n".join(c.strip() for c in final_chunks if c.strip())
        if not reply_text:
            reply_text = (
                "I processed your request across the AuraRetail agents, "
                "but no text summary was returned. Please inspect the trace below or try again."
            )

        return AgentTurnResult(
            reply=reply_text,
            agents_invoked=agents_seen,
            tool_calls=tool_traces,
            parts_activated=sorted(parts_set),
            triggered_rescue=triggered_rescue,
        )

    def chat(
        self,
        prompt: str,
        session_id: str = "default-session",
        user_id: str = "executive-user",
        timeout_sec: float = 120.0,
    ) -> AgentTurnResult:
        """Synchronously invokes the ADK multi-agent runner on the persistent loop."""
        future = asyncio.run_coroutine_threadsafe(
            self._chat_async(user_id=user_id, session_id=session_id, prompt=prompt),
            self._loop,
        )
        return future.result(timeout=timeout_sec)


def _parse_rows(raw: Any) -> list[dict[str, Any]]:
    """Normalizes MCP Toolbox tool outputs (JSON string, dict, or list) into row dicts."""
    if raw is None:
        return []
    if isinstance(raw, str):
        stripped = raw.strip()
        if not stripped or stripped == "null":
            return []
        try:
            parsed = json.loads(stripped)
        except json.JSONDecodeError:
            return []
        return _parse_rows(parsed)
    if isinstance(raw, list):
        return [r for r in raw if isinstance(r, dict)]
    if isinstance(raw, dict):
        if "result" in raw:
            return _parse_rows(raw["result"])
        return [raw]
    return []


def fetch_dashboard_snapshot(toolbox_url: str | None = None) -> dict[str, Any]:
    """Fetches live KPIs & operational datasets directly via MCP Toolbox (read-only tools)."""
    url = toolbox_url or os.environ.get("TOOLBOX_URL", TOOLBOX_URL)
    snapshot: dict[str, Any] = {
        "connected": False,
        "error": None,
        "kpis": {},
        "at_risk_carts": [],
        "interventions": [],
        "bq_risk_summary": [],
        "carrier_sla": [],
    }
    try:
        with ToolboxSyncClient(url) as client:
            kpi_rows = _parse_rows(client.load_tool("alloydb_get_executive_kpis")())
            snapshot["kpis"] = kpi_rows[0] if kpi_rows else {}
            snapshot["at_risk_carts"] = _parse_rows(
                client.load_tool("alloydb_list_at_risk_vip_carts")(region="ALL")
            )
            snapshot["interventions"] = _parse_rows(
                client.load_tool("alloydb_get_intervention_ledger")()
            )
            snapshot["carrier_sla"] = _parse_rows(
                client.load_tool("alloydb_get_carrier_sla_iceberg")()
            )
            try:
                snapshot["bq_risk_summary"] = _parse_rows(
                    client.load_tool("bq_get_vip_fulfillment_risk_summary")()
                )
            except Exception:
                snapshot["bq_risk_summary"] = []
            snapshot["connected"] = True
    except Exception as exc:
        snapshot["error"] = str(exc)
    return snapshot
