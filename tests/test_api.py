from fastapi.testclient import TestClient
from langgraph.checkpoint.memory import InMemorySaver

from rao.main import app, get_graph
from rao.orchestration.graph import build_graph

client = TestClient(app)


def test_health() -> None:
    assert client.get("/health").json() == {"status": "ok"}


def test_route_rag() -> None:
    response = client.post("/api/v1/runs", json={"query": "운영 문서 설명해줘"})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "completed"
    assert data["failures"] == []
    assert data["route"] == "rag"
    assert data["steps"] == ["route", "rag", "compose"]
    assert data["run_id"]


def test_route_tool() -> None:
    response = client.post("/api/v1/runs", json={"query": "로그 분석해줘"})
    assert response.status_code == 200
    assert response.json()["steps"] == ["route", "tool", "compose"]


def test_route_both() -> None:
    response = client.post("/api/v1/runs", json={"query": "문서 참고해서 로그 분석해줘"})
    assert response.status_code == 200
    assert response.json()["route"] == "both"
    assert response.json()["steps"] == ["route", "rag", "tool", "compose"]


def test_query_validation() -> None:
    for query in ("", "   "):
        assert client.post("/api/v1/runs", json={"query": query}).status_code == 422
    assert client.post("/api/v1/runs", json={}).status_code == 422


def test_failure_is_sanitized() -> None:
    class BrokenGraph:
        async def ainvoke(self, state, config=None):
            raise RuntimeError("secret internal details")

    app.dependency_overrides[get_graph] = lambda: BrokenGraph()
    try:
        response = client.post("/api/v1/runs", json={"query": "로그 분석"})
        assert response.status_code == 500
        assert response.json() == {"detail": "Agent execution failed"}
        assert "secret" not in response.text
    finally:
        app.dependency_overrides.clear()


def test_degraded_api_response_does_not_leak_exception() -> None:
    async def broken_tool(state):
        raise ValueError("secret backend message")

    app.dependency_overrides[get_graph] = lambda: build_graph(tool_node=broken_tool)
    try:
        response = client.post("/api/v1/runs", json={"query": "로그 분석"})
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "degraded"
        assert data["failures"] == ["tool"]
        assert "[UNAVAILABLE]" in data["answer"]
        assert "secret backend message" not in response.text
    finally:
        app.dependency_overrides.clear()


def test_api_checkpoint_threads_are_independent() -> None:
    saver = InMemorySaver()
    runner = build_graph(checkpointer=saver)
    app.dependency_overrides[get_graph] = lambda: runner
    try:
        first = client.post("/api/v1/runs", json={"query": "문서"})
        second = client.post("/api/v1/runs", json={"query": "로그"})
        assert first.status_code == second.status_code == 200
        a, b = first.json(), second.json()
        assert a["run_id"] != b["run_id"]
        for data, query, route in ((a, "문서", "rag"), (b, "로그", "tool")):
            config = {"configurable": {"thread_id": data["run_id"]}}
            saved = runner.get_state(config)
            assert saved.values["run_id"] == data["run_id"]
            assert saved.values["query"] == query
            assert saved.values["route"] == route
            assert saved.next == ()
    finally:
        app.dependency_overrides.clear()
