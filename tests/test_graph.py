import pytest
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from rao.orchestration.graph import build_graph, select_route
from rao.orchestration.state import AgentState


def initial_state(query: str) -> AgentState:
    return {
        "run_id": "test-run", "query": query, "route": "rag", "rag_result": None,
        "tool_result": None, "answer": None, "steps": [], "degraded": False, "failures": [],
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
async def test_permanent_error_is_not_retried() -> None:
    calls = 0

    async def broken_tool(state: AgentState) -> dict:
        nonlocal calls
        calls += 1
        raise ValueError("private backend data")

    result = await build_graph(tool_node=broken_tool).ainvoke(initial_state("로그"))
    assert calls == 1
    assert result["degraded"] is True
    assert result["failures"] == ["tool"]
    assert "[UNAVAILABLE]" in result["answer"]
    assert "private backend data" not in result["answer"]
    assert result["steps"] == ["route", "tool_failed", "compose"]


@pytest.mark.asyncio
async def test_transient_failure_recovers_on_second_attempt() -> None:
    calls = 0

    async def flaky_tool(state: AgentState) -> dict:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise ConnectionError("temporary network outage")
        return {"tool_result": "verified result", "steps": [*state["steps"], "tool"]}

    result = await build_graph(tool_node=flaky_tool).ainvoke(initial_state("로그"))
    assert calls == 2
    assert result["degraded"] is False
    assert result["failures"] == []
    assert result["answer"] == "verified result"


@pytest.mark.asyncio
async def test_transient_retry_exhaustion_is_degraded() -> None:
    calls = 0

    async def down_rag(state: AgentState) -> dict:
        nonlocal calls
        calls += 1
        raise ConnectionError("do not expose this exception")

    result = await build_graph(rag_node=down_rag).ainvoke(initial_state("문서"))
    assert calls == 2
    assert result["degraded"] is True
    assert result["failures"] == ["rag"]
    assert "do not expose" not in result["answer"]


@pytest.mark.asyncio
async def test_both_route_keeps_successful_node_after_rag_failure() -> None:
    async def broken_rag(state: AgentState) -> dict:
        raise ValueError("bad retrieval input")

    result = await build_graph(rag_node=broken_rag).ainvoke(initial_state("문서 로그 분석"))
    assert result["degraded"] is True
    assert result["failures"] == ["rag"]
    assert result["steps"] == ["route", "rag_failed", "tool", "compose"]
    assert "[UNAVAILABLE]" in result["answer"]
    assert "[MOCK 로그]" in result["answer"]


@pytest.mark.asyncio
async def test_node_timeout_degrades() -> None:
    import asyncio

    async def hung_tool(state: AgentState) -> dict:
        await asyncio.sleep(1)
        return {"tool_result": "should never return"}

    result = await build_graph(
        tool_node=hung_tool, max_attempts=1, attempt_timeout_seconds=0.01
    ).ainvoke(initial_state("로그"))
    assert result["degraded"] is True
    assert result["failures"] == ["tool"]


@pytest.mark.asyncio
async def test_checkpoint_state_isolated_across_threads() -> None:
    saver = InMemorySaver()
    graph = build_graph(checkpointer=saver)
    first = {"configurable": {"thread_id": "first"}}
    second = {"configurable": {"thread_id": "second"}}
    await graph.ainvoke(initial_state("문서"), first)
    await graph.ainvoke(initial_state("로그"), second)

    rebuilt = build_graph(checkpointer=saver)
    first_state = await rebuilt.aget_state(first)
    second_state = await rebuilt.aget_state(second)
    assert first_state.values["query"] == "문서"
    assert first_state.values["route"] == "rag"
    assert second_state.values["query"] == "로그"
    assert second_state.values["route"] == "tool"
    assert first_state.next == second_state.next == ()


@pytest.mark.asyncio
async def test_sqlite_checkpoint_survives_reopen(tmp_path) -> None:
    db_path = str(tmp_path / "checkpoints.sqlite")
    config = {"configurable": {"thread_id": "durable-test"}}
    async with AsyncSqliteSaver.from_conn_string(db_path) as saver:
        graph = build_graph(checkpointer=saver)
        result = await graph.ainvoke(initial_state("문서"), config, durability="sync")

    async with AsyncSqliteSaver.from_conn_string(db_path) as saver:
        rebuilt = build_graph(checkpointer=saver)
        saved = await rebuilt.aget_state(config)
        assert saved.values["query"] == "문서"
        assert saved.values["route"] == "rag"
        assert saved.values["answer"] == result["answer"]
        assert saved.values["steps"] == ["route", "rag", "compose"]
        assert saved.next == ()


@pytest.mark.asyncio
async def test_sqlite_resume_skips_completed_rag(tmp_path) -> None:
    calls = {"rag": 0, "tool": 0}

    async def rag(state: AgentState) -> dict:
        calls["rag"] += 1
        return {"rag_result": "evidence", "steps": [*state["steps"], "rag"]}

    async def tool(state: AgentState) -> dict:
        calls["tool"] += 1
        return {"tool_result": "analysis", "steps": [*state["steps"], "tool"]}

    config = {"configurable": {"thread_id": "resume-test"}}
    path = str(tmp_path / "resume.sqlite")
    async with AsyncSqliteSaver.from_conn_string(path) as saver:
        graph = build_graph(rag_node=rag, tool_node=tool, checkpointer=saver)
        await graph.ainvoke(
            initial_state("문서 로그 분석"),
            config,
            interrupt_before=["tool"],
            durability="sync",
        )
        assert (await graph.aget_state(config)).next == ("tool",)
        assert calls == {"rag": 1, "tool": 0}

    async with AsyncSqliteSaver.from_conn_string(path) as saver:
        graph = build_graph(rag_node=rag, tool_node=tool, checkpointer=saver)
        result = await graph.ainvoke(None, config, durability="sync")
        assert calls == {"rag": 1, "tool": 1}
        assert result["steps"] == ["route", "rag", "tool", "compose"]
        assert result["answer"] == "evidence\nanalysis"
        assert result["degraded"] is False
        assert (await graph.aget_state(config)).next == ()
