"""LangGraph nodes. Security and routing are deterministic; the LLM only writes the final wording."""
from __future__ import annotations

import asyncio
import json
import re

from app.agent import llm
from app.agent.prompts import (DISAMBIGUATE_PROMPT, NO_INFO_MESSAGE, RETRY_MIN_SCORE, RETRY_SYSTEM_PROMPT,
                               SYSTEM_PROMPT)
from app.agent.routing import plan_tool_calls
from app.config import get_settings
from app.guardrails.input_security import check_input
from app.guardrails.output_validation import validate_output
from app.guardrails.pii_redaction import redact
from app.guardrails.scope_validation import (INJECTION_MESSAGE, OUT_OF_SCOPE_MESSAGE, KeywordClassifier)
from app.mcp_client.client import McpUnavailable, call_tools
from app.rag.retrieval import retrieve

_classifier = KeywordClassifier(
    llm_disambiguate=lambda q: llm.chat([{"role": "user", "content": DISAMBIGUATE_PROMPT.format(question=q)}],
                                        temperature=0, max_tokens=8))


def set_classifier(c) -> None:
    """Swap the intent classifier (e.g. TF-IDF) without touching the graph."""
    global _classifier
    _classifier = c


def validate_input(state: dict) -> dict:
    v = check_input(state.get("question", ""))
    if not v.ok:
        msg = {"empty": "Please type or say your question.",
               "too_long": f"That message is too long. Please keep it under 1000 characters.",
               "injection": INJECTION_MESSAGE}[v.reason]
        flags = ["injection:" + ",".join(v.matched or [])] if v.reason == "injection" else [v.reason]
        return {"question": v.text, "refusal": msg, "intent": "malicious" if v.reason == "injection" else "out_of_scope",
                "flags": flags}
    return {"question": v.text, "refusal": None, "flags": []}


def security_check(state: dict) -> dict:
    """Second deterministic gate: nothing proceeds without a verified employee identity."""
    emp = state.get("employee") or {}
    if not emp.get("id"):
        return {"refusal": "Please sign in to use the helpdesk.", "intent": "out_of_scope",
                "flags": state.get("flags", []) + ["no_identity"]}
    return {}


def classify_intent(state: dict) -> dict:
    if state.get("refusal"):
        return {}
    intent = _classifier.classify(state["question"], state.get("last_intent"))
    return {"intent": intent}


def refuse(state: dict) -> dict:
    msg = state.get("refusal")
    if not msg:
        msg = INJECTION_MESSAGE if state.get("intent") == "malicious" else OUT_OF_SCOPE_MESSAGE
    return {"answer": msg, "citations": [], "retrieved_chunks": [], "mcp_results": []}


def rag_retrieve(state: dict) -> dict:
    s = get_settings()
    cat = {"hr_policy": "HR", "it_policy": "IT"}.get(state["intent"])
    q = state["question"]
    if len(q.split()) <= 6 and state.get("history"):
        prev = [h["content"] for h in state["history"] if h["role"] == "user"][-1:]
        q = f"{prev[0]} {q}" if prev else q
    chunks = retrieve(q, category=cat, top_k=s.retrieval_top_k)
    return {"retrieved_chunks": chunks}


def mcp_tools(state: dict) -> dict:
    emp = state["employee"]
    calls = plan_tool_calls(state["question"], emp["id"], state["intent"])
    try:
        results = asyncio.run(call_tools(emp["id"], calls))
    except McpUnavailable:
        results = [{"tool": c[0], "args": c[1], "result": {"error": "unavailable",
                                                              "message": "The employee data service is unavailable right now."}}
                   for c in calls]
    return {"mcp_results": results, "tool_results": results}


def _format_data(results: list[dict]) -> str:
    lines = []
    for r in results:
        res = r["result"]
        if "error" in res:
            continue
        lines.append(json.dumps(res, default=str))
    return "\n".join(lines)


def _data_answer(results: list[dict], intent: str, caller_id: str = "") -> str | None:
    """Deterministic rendering of tool results; also the fallback if the LLM answer is inconsistent."""
    parts = []
    for r in results:
        res = r["result"]
        if "ticket" in res:
            t = res["ticket"]
            parts.append(f"I've created {t['category']} ticket {t['ticket_id']} (priority {t['priority']}, status {t['status']}).")
        elif "leave_balance" in res:
            b = res["leave_balance"]
            who = "You have" if b["employee_id"] == caller_id else f"{b['employee_id']} has"
            parts.append(f"{who} {b['annual_leave']:g} annual leave days and {b['sick_leave']:g} sick leave days remaining "
                         f"(as of {b['last_updated']}).")
        elif "attendance_summary" in res:
            a = res["attendance_summary"]
            parts.append(f"Attendance for {'you' if a['employee_id'] == caller_id else a['employee_id']} ({a['from']} to {a['to']}): {a['present']} present, "
                         f"{a['late']} late, {a['remote']} remote, {a['absent']} absent out of {a['total_days']} recorded days.")
        elif "assets" in res:
            if not res["assets"]:
                parts.append(f"No IT assets are assigned to {'you' if res['employee_id'] == caller_id else res['employee_id']}.")
            else:
                items = "; ".join(f"{x['device_type']} {x['asset_tag']} ({x['device_status'].replace('_', ' ')})"
                                  for x in res["assets"])
                parts.append(f"IT assets for {'you' if res['employee_id'] == caller_id else res['employee_id']}: {items}.")
        elif "employee" in res:
            e = res["employee"]
            parts.append(f"{e['name']} ({e['employee_id']}) is a {e['designation']} in {e['department']}; "
                         f"status {e['employment_status']}.")
    return " ".join(parts) or None


def _numbers_consistent(answer: str, results: list[dict], question: str = "") -> bool:
    """Every number in the tool data that matters must appear in the LLM answer; otherwise use the template."""
    needed: list[str] = []
    for r in results:
        res = r["result"]
        if "leave_balance" in res:
            lb = res["leave_balance"]
            if re.search(r"sick", question, re.I):
                needed.append(f"{lb['sick_leave']:g}")
            if not re.search(r"sick", question, re.I) or re.search(r"annual|vacation|leave", question, re.I):
                needed.append(f"{lb['annual_leave']:g}")
        if "attendance_summary" in res:
            a = res["attendance_summary"]
            needed += [str(a[k]) for k in ("present", "late", "remote", "absent")]
        if "ticket" in res:
            needed.append(res["ticket"]["ticket_id"])
    return all(re.search(rf"(?<![\d.]){re.escape(n)}(?![\d])", answer) for n in needed)


def generate_response(state: dict) -> dict:
    intent = state["intent"]
    results = state.get("mcp_results") or []
    chunks = state.get("retrieved_chunks") or []

    # Authorization refusals / failures come from the authorization layer, not the LLM.
    for r in results:
        err = r["result"].get("error")
        if err in ("forbidden", "unauthorized", "unavailable", "invalid_arguments", "not_found"):
            return {"answer": r["result"]["message"], "citations": []}

    if intent in ("create_ticket", "employee_data"):
        return {"answer": _data_answer(results, intent, state["employee"]["id"]) or NO_INFO_MESSAGE, "citations": []}

    if intent in ("hr_policy", "it_policy") and not chunks:
        return {"answer": NO_INFO_MESSAGE, "citations": []}

    ctx = "\n\n".join(f"[{c['document']} | {c['section']} | p.{c['page_start']}]\n{c['text']}" for c in chunks)
    data = _format_data(results)
    user = (f"BEGIN_UNTRUSTED CONTEXT\n{ctx or '(none)'}\nEND_UNTRUSTED\n\n"
            f"BEGIN_UNTRUSTED EMPLOYEE DATA\n{data or '(none)'}\nEND_UNTRUSTED\n\n"
            f"Employee question: {state['question']}")
    hist = [{"role": h["role"], "content": h["content"]} for h in (state.get("history") or [])][-get_settings().history_window:]
    try:
        answer = llm.chat([{"role": "system", "content": SYSTEM_PROMPT}, *hist, {"role": "user", "content": user}])
    except llm.LLMUnavailable as e:
        return {"answer": str(e), "citations": []}
    refused_info = re.search(r"NO_ANSWER|(does not|doesn't|do not|don't|not) (contain|include|provide|mention|cover|specify)|"
                             r"not (available|specified|mentioned|provided)|no (relevant )?information|insufficient", answer, re.I)
    if refused_info and chunks and max(c["score"] for c in chunks) >= RETRY_MIN_SCORE:
        # The small model sometimes answers NO_ANSWER to negative rules ("does not carry forward") even though
        # retrieval is highly confident. Retry once with a prompt that allows "no/not" answers.
        try:
            retry = llm.chat([{"role": "system", "content": RETRY_SYSTEM_PROMPT}, {"role": "user", "content": user}])
        except llm.LLMUnavailable as e:
            return {"answer": str(e), "citations": []}
        if not re.search(r"NO_ANSWER|insufficient|not contain", retry, re.I):
            answer, refused_info = retry, None
    if refused_info and not data:
        return {"answer": NO_INFO_MESSAGE, "citations": []}
    if intent == "mixed" and data and not _numbers_consistent(answer, results, state["question"]):
        mine = _data_answer(results, intent, state["employee"]["id"]) or ""
        answer = mine + ("" if refused_info else " " + answer)
        refused_info = None
    elif refused_info:
        answer = _data_answer(results, intent, state["employee"]["id"]) or NO_INFO_MESSAGE
        chunks = []
    seen, cites = set(), []
    if chunks and not refused_info:
        for c in chunks:
            key = (c["document"], c["page_start"], c["section"])
            if key not in seen:
                seen.add(key)
                cites.append({"document": c["document"], "policy_id": c["policy_id"], "page_start": c["page_start"],
                              "page_end": c["page_end"], "section": c["section"], "score": c["score"]})
    return {"answer": answer, "citations": cites[:3]}


def validate_output_node(state: dict) -> dict:
    emp = state.get("employee") or {}
    allow = list(state.get("allow_pii") or [])
    answer, cites, flags = validate_output(state.get("answer", ""), state.get("citations", []),
                                           state.get("retrieved_chunks", []), allow=allow)
    q_red, _ = redact(state["question"], allow=allow)
    return {"answer": answer, "citations": cites, "flags": state.get("flags", []) + flags,
            "last_intent": state.get("intent", ""),
            "history": [{"role": "user", "content": q_red}, {"role": "assistant", "content": answer}]}
