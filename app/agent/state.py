from __future__ import annotations

import operator
from typing import Annotated, Any, TypedDict


class AgentState(TypedDict, total=False):
    session_id: str
    employee: dict               # {"id": "E102", "role": "employee"}   (server-verified, from the backend)
    question: str
    history: Annotated[list[dict], operator.add]   # [{"role","content"}], redacted text only
    intent: str
    last_intent: str
    retrieved_chunks: list[dict]
    mcp_results: list[dict]
    tool_results: list[dict]
    answer: str
    citations: list[dict]
    flags: list[str]
    refusal: str | None
    allow_pii: list[str]
    meta: dict[str, Any]
