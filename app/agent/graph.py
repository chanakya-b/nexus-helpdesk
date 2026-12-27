"""The single LangGraph agent:
validate_input -> security_check -> classify_intent -> route -> (rag_retrieve | mcp_tools | both | refuse)
-> generate_response -> validate_output."""
from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from app.agent import nodes
from app.agent.routing import route_after_classify, route_after_rag
from app.agent.state import AgentState
from app.config import get_settings
from app.memory.checkpoint import get_checkpointer, thread_id


def build_graph(checkpointer=None):
    g = StateGraph(AgentState)
    g.add_node("validate_input", nodes.validate_input)
    g.add_node("security_check", nodes.security_check)
    g.add_node("classify_intent", nodes.classify_intent)
    g.add_node("rag_retrieve", nodes.rag_retrieve)
    g.add_node("mcp_tools", nodes.mcp_tools)
    g.add_node("refuse", nodes.refuse)
    g.add_node("generate_response", nodes.generate_response)
    g.add_node("validate_output", nodes.validate_output_node)
    g.add_edge(START, "validate_input")
    g.add_edge("validate_input", "security_check")
    g.add_edge("security_check", "classify_intent")
    g.add_conditional_edges("classify_intent", route_after_classify,
                            {"rag_retrieve": "rag_retrieve", "mcp_tools": "mcp_tools", "refuse": "refuse"})
    g.add_conditional_edges("rag_retrieve", route_after_rag,
                            {"mcp_tools": "mcp_tools", "generate_response": "generate_response"})
    g.add_edge("mcp_tools", "generate_response")
    g.add_edge("refuse", "validate_output")
    g.add_edge("generate_response", "validate_output")
    g.add_edge("validate_output", END)
    return g.compile(checkpointer=checkpointer)


_graph = None


def get_graph():
    global _graph
    if _graph is None:
        _graph = build_graph(get_checkpointer())
    return _graph


def ask(employee: dict, session_id: str, question: str) -> dict:
    """Run one turn. `employee` is {"id","role","email"} from the backend's verified session."""
    cfg = {"configurable": {"thread_id": thread_id(employee["id"], session_id)}}
    init = {"session_id": session_id, "employee": {"id": employee["id"], "role": employee.get("role", "employee")},
            "question": question, "allow_pii": [employee["email"]] if employee.get("email") else [],
            "refusal": None, "retrieved_chunks": [], "mcp_results": [], "tool_results": [], "citations": [],
            "flags": []}
    out = get_graph().invoke(init, cfg)
    # Only the last N turns are ever passed to the LLM (see generate_response); trim persisted history too.
    return {"answer": out["answer"], "citations": out.get("citations", []), "intent": out.get("intent"),
            "flags": out.get("flags", []),
            "tools_used": [r["tool"] for r in out.get("mcp_results", [])],
            "retrieved": len(out.get("retrieved_chunks", []))}
