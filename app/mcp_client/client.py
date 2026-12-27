"""MCP client used by the agent. Discovers tools at runtime and applies an allowlist; no DB code here."""
from __future__ import annotations

import json
from typing import Any

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

from app.config import get_settings
from app.guardrails.authz import sign_identity

ALLOWED_TOOLS = {"get_employee_details", "get_leave_balance", "get_attendance_summary",
                 "get_it_asset_details", "create_ticket"}


class McpUnavailable(Exception):
    pass


def _unwrap(result) -> dict:
    if getattr(result, "structuredContent", None):
        sc = result.structuredContent
        return sc.get("result", sc) if isinstance(sc, dict) and set(sc) == {"result"} else sc
    for part in result.content:
        if getattr(part, "text", None):
            try:
                return json.loads(part.text)
            except json.JSONDecodeError:
                return {"error": "bad_response", "message": "Unexpected tool response."}
    return {"error": "empty", "message": "No data returned."}


async def call_tools(employee_id: str, calls: list[tuple[str, dict[str, Any]]]) -> list[dict]:
    """Run several tool calls in one MCP session as the verified employee. Returns [{tool, args, result}]."""
    s = get_settings()
    headers = {"X-Nexus-Identity": sign_identity(employee_id)}
    out: list[dict] = []
    try:
        async with streamablehttp_client(s.mcp_server_url, headers=headers) as (r, w, _):
            async with ClientSession(r, w) as session:
                await session.initialize()
                available = {t.name for t in (await session.list_tools()).tools} & ALLOWED_TOOLS
                for name, args in calls:
                    if name not in available:
                        out.append({"tool": name, "args": args,
                                    "result": {"error": "tool_unavailable", "message": "Tool not available."}})
                        continue
                    res = await session.call_tool(name, args)
                    out.append({"tool": name, "args": args, "result": _unwrap(res)})
    except Exception as e:  # noqa: BLE001
        raise McpUnavailable(str(e)) from e
    return out
