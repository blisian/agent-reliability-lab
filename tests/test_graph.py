import pytest

from rao.orchestration.graph import build_graph, select_route
from rao.orchestration.state import AgentState


def initial_state(query: str) -> AgentState:
    return {
        "run_id": "test-run", "query": query, "route": "rag", "rag_result": None,
        "tool_result": None, "answer": None, "steps": [],
    }


@pytest.mark.parametrize(
    ("query", "expected"),
    [("문서 알려줘", "rag"), ("로그 분석", "tool"), ("문서와 오류 분석", "both")],
)
def test_router(query: str, expected: str) -> None:
    assert select_route(query) == expected


@pytest.mark.asyncio
async def test_graph_with_custom_agent() -> None:
    async def fake_rag(state: AgentState) -> dict:
        return {"rag_result": "test evidence", "steps": [*state["steps"], "rag"]}

    result = await build_graph(rag_node=fake_rag).ainvoke(initial_state("문서"))
    assert result["answer"] == "test evidence"
    assert result["steps"] == ["route", "rag", "compose"]


@pytest.mark.asyncio
async def test_graph_propagates_failure() -> None:
    async def broken_tool(state: AgentState) -> dict:
        raise RuntimeError("injected tool failure")

    with pytest.raises(RuntimeError, match="injected tool failure"):
        await build_graph(tool_node=broken_tool).ainvoke(initial_state("로그"))
