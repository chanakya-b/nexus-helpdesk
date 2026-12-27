"""Deterministic routing and MCP call planning (no LLM involved)."""
from __future__ import annotations

import re
from datetime import date

from app.guardrails.scope_validation import ticket_category, ticket_priority

_MONTHS = {m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
     "november", "december"], start=1)}


def route_after_classify(state: dict) -> str:
    return {"hr_policy": "rag_retrieve", "it_policy": "rag_retrieve", "mixed": "rag_retrieve",
            "employee_data": "mcp_tools", "create_ticket": "mcp_tools"}.get(state["intent"], "refuse")


def route_after_rag(state: dict) -> str:
    return "mcp_tools" if state["intent"] == "mixed" else "generate_response"


def target_employee(question: str, caller_id: str) -> str:
    """Target from the question text if an ID is named; the MCP server authorizes it against the signed identity."""
    m = re.search(r"\b[eE]\d{3,6}\b", question)
    return m.group(0).upper() if m else caller_id


def _month_arg(q: str, today: date) -> str | None:
    m = re.search(r"\b(20\d{2})-(0[1-9]|1[0-2])\b", q)
    if m:
        return m.group(0)
    if "last month" in q:
        y, mo = (today.year - 1, 12) if today.month == 1 else (today.year, today.month - 1)
        return f"{y}-{mo:02d}"
    if "this month" in q:
        return f"{today.year}-{today.month:02d}"
    for name, n in _MONTHS.items():
        if re.search(rf"\b{name}\b", q):
            return f"{today.year}-{n:02d}"
    return None


def plan_tool_calls(question: str, caller_id: str, intent: str, today: date | None = None) -> list[tuple[str, dict]]:
    today = today or date.today()
    q = question.lower()
    if intent == "create_ticket":
        return [("create_ticket", {"category": ticket_category(question), "description": question[:2000],
                                   "priority": ticket_priority(question)})]
    emp = target_employee(question, caller_id)
    calls: list[tuple[str, dict]] = []
    if re.search(r"leave|vacation|days off|balance|time off|sick", q):
        calls.append(("get_leave_balance", {"employee_id": emp}))
    if re.search(r"attendance|late|absent|present|check[- ]?in|check[- ]?out|remote days", q):
        args = {"employee_id": emp}
        month = _month_arg(q, today)
        if month:
            args["month"] = month
        calls.append(("get_attendance_summary", args))
    if re.search(r"laptop|device|asset|equipment|monitor|phone|repair", q):
        calls.append(("get_it_asset_details", {"employee_id": emp}))
    if re.search(r"profile|details|department|designation|email|who am i|my role|employment", q) or not calls:
        calls.append(("get_employee_details", {"employee_id": emp}))
    return calls
