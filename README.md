# Reliable Agent Orchestrator (Milestone 01)

FastAPI + LangGraph 기반의 **테스트 가능한 Mock Agent 실행 골격**입니다.
현재 실제 LLM, RAG 검색, 로그 분석, 체크포인트, DB, Timeout/Retry는 구현되어 있지 않습니다.

## Architecture

```text
POST /api/v1/runs -> route (deterministic keyword rules)
                     |-> rag mock ---------> compose -> response
                     |-> tool mock --------> compose -> response
                     `-> rag mock -> tool mock -> compose -> response
```

`both` 경로도 **순차 실행**입니다. 각 노드는 부분 State를 반환하며, `steps`로 실행 경로를 기록합니다.

## Quickstart

Python >= 3.12 and [uv](https://docs.astral.sh/uv/) are required.

```bash
uv sync --extra dev
uv run uvicorn rao.main:app --reload
```

Other terminal:

```bash
curl -s http://127.0.0.1:8000/health
curl -s -X POST http://127.0.0.1:8000/api/v1/runs \
  -H 'Content-Type: application/json' \
  -d '{"query":"문서 참고해서 로그 분석해줘"}'
uv run pytest -q
uv run ruff check .
```

Note: initial setup downloads dependencies. CI installs dependencies using `uv sync --extra dev`. Commit the generated `uv.lock` after resolving dependencies locally for reproducibility.

Interactive docs: http://127.0.0.1:8000/docs

## API contract
- `GET /health` -> `{"status":"ok"}`
- `POST /api/v1/runs` -> `run_id`, `status`, `route`, `answer`, `steps`
- Blank query -> HTTP 422. Unexpected execution failure -> sanitized HTTP 500; internal details are logged server-side.
- Each call is ephemeral; `run_id` is returned for identification only. No GET-by-ID endpoint exists yet.

## Explicit limitations
- Rule-based router (keyword baseline), not LLM tool calling.
- Mock evidence and analysis strings are **not actual retrieved evidence or parsed log results**.
- No auth, persistence, OpenTelemetry, replay, timeout, retry, or cross-request execution state.
- No public production deployment should be made in this state.

## Next milestone
Implement actual document ingestion + retrieval and structured sample-log analysis, then evaluation and reliability controls.

## Design notes
See [ADR-001](docs/adr/001-deterministic-router.md).
