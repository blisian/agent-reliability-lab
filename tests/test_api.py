from fastapi.testclient import TestClient

from rao.main import app, get_graph

client = TestClient(app)


def test_health() -> None:
    assert client.get("/health").json() == {"status": "ok"}


def test_route_rag() -> None:
    response = client.post("/api/v1/runs", json={"query": "운영 문서 설명해줘"})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "completed"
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
        async def ainvoke(self, state):
            raise RuntimeError("secret internal details")

    app.dependency_overrides[get_graph] = lambda: BrokenGraph()
    try:
        response = client.post("/api/v1/runs", json={"query": "로그 분석"})
        assert response.status_code == 500
        assert response.json() == {"detail": "Agent execution failed"}
        assert "secret" not in response.text
    finally:
        app.dependency_overrides.clear()
