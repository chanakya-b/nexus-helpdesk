"""MCP server (official SDK, Streamable HTTP). Independent process.

Identity arrives as a signed HMAC token in the X-Nexus-Identity header; arguments written by the LLM are
checked against that identity, never trusted.
"""
from __future__ import annotations

import logging
from datetime import date

from mcp.server.fastmcp import Context, FastMCP

from app.config import get_settings
from app.guardrails.authz import AuthError, verify_identity
from app.mcp_server import tools

log = logging.getLogger("nexus.mcp")
IDENTITY_HEADER = "x-nexus-identity"

_s = get_settings()
mcp = FastMCP("nexus-helpdesk", host=_s.mcp_host, port=_s.mcp_port, stateless_http=True, json_response=True)


def _caller(ctx: Context) -> str:
    req = ctx.request_context.request
    token = req.headers.get(IDENTITY_HEADER) if req is not None else None
    return verify_identity(token)


def _guard(fn, ctx: Context, *args, **kwargs) -> dict:
    try:
        caller = _caller(ctx)
    except AuthError:
        return {"error": "unauthorized", "message": "Your identity could not be verified for this request."}
    try:
        return fn(caller, *args, **kwargs)
    except ValueError as e:  # pydantic validation errors subclass ValueError
        return {"error": "invalid_arguments", "message": str(e).splitlines()[0][:200]}
    except Exception:  # noqa: BLE001 - never leak stack traces to the caller
        log.exception("tool failure")
        return {"error": "internal", "message": "The employee database is temporarily unavailable."}


@mcp.tool(description="Get an employee's profile (name, department, designation, email, status). "
                      "Employees may read only their own record; admins may read any.")
def get_employee_details(employee_id: str, ctx: Context) -> dict:
    return _guard(tools.employee_details, ctx, employee_id)


@mcp.tool(description="Get remaining annual and sick leave days for an employee. Own record only unless admin.")
def get_leave_balance(employee_id: str, ctx: Context) -> dict:
    return _guard(tools.leave_balance, ctx, employee_id)


@mcp.tool(description="Summarize attendance (present/late/remote/absent counts) for an employee over an optional "
                      "start_date/end_date range (YYYY-MM-DD) or month (YYYY-MM). Own record only unless admin.")
def get_attendance_summary(employee_id: str, ctx: Context, start_date: date | None = None,
                           end_date: date | None = None, month: str | None = None) -> dict:
    return _guard(tools.attendance_summary, ctx, employee_id, start_date, end_date, month)


@mcp.tool(description="List IT assets (device type, asset tag, status) assigned to an employee. Own record only unless admin.")
def get_it_asset_details(employee_id: str, ctx: Context) -> dict:
    return _guard(tools.it_asset_details, ctx, employee_id)


@mcp.tool(description="Create a helpdesk ticket for the authenticated caller. category: HR or IT; "
                      "priority: low, medium, high or urgent.")
def create_ticket(category: str, description: str, ctx: Context, priority: str = "medium") -> dict:
    return _guard(tools.create_ticket, ctx, category, description, priority)


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    mcp.run(transport="streamable-http")


if __name__ == "__main__":
    main()
