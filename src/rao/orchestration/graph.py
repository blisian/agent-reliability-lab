from collections.abc import Callable
from typing import Any, Literal

from langgraph.graph import END, START, StateGraph

from rao.agents.mock import rag_agent, tool_agent
from rao.orchestration.state import AgentState, Route

AgentNode = Callable[[AgentState], Any]


def select_route(query: str) -> Route:
    """Deterministic baseline; intentionally not an LLM router."""
    normalized = query.lower()
    wants_docs = any(k in normalized for k in ("문서", "가이드", "설명", "guide", "docs"))
    wants_logs = any(k in normalized for k in ("로그", "분석", "오류", "log", "error"))
    if wants_docs and wants_logs:
        return "both"
    if wants_logs:
        return "tool"
    return "rag"


async def route_node(state: AgentState) -> dict:
    return {"route": select_route(state["query"]), "steps": ["route"]}


def after_route(state: AgentState) -> Literal["rag", "tool"]:
    return "tool" if state["route"] == "tool" else "rag"


def after_rag(state: AgentState) -> Literal["tool", "compose"]:
    return "tool" if state["route"] == "both" else "compose"


async def compose_node(state: AgentState) -> dict:
    chunks = [v for v in (state["rag_result"], state["tool_result"]) if v]
    return {"answer": "\n".join(chunks), "steps": [*state["steps"], "compose"]}


def build_graph(
    rag_node: AgentNode = rag_agent,
    tool_node: AgentNode = tool_agent,
):
    builder = StateGraph(AgentState)
    builder.add_node("route", route_node)
    builder.add_node("rag", rag_node)
    builder.add_node("tool", tool_node)
    builder.add_node("compose", compose_node)
    builder.add_edge(START, "route")
    builder.add_conditional_edges("route", after_route, {"rag": "rag", "tool": "tool"})
    builder.add_conditional_edges("rag", after_rag, {"tool": "tool", "compose": "compose"})
    builder.add_edge("tool", "compose")
    builder.add_edge("compose", END)
    return builder.compile()
