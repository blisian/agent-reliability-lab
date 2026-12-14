# Reliable Agent Orchestrator (Milestone 01)

FastAPI + LangGraph 기반의 **테스트 가능한 Mock Agent 실행 골격**입니다.
현재 실제 LLM, RAG 검색, 로그 분석, 체크포인트, DB는 구현되어 있지 않습니다.\nM02에서 Mock Agent 노드에 Retry/Timeout/Degraded 정책을 추가했습니다.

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
- Agent 노드 장애 시 `status=degraded`, `failures=["rag" | "tool"]` 및 `[UNAVAILABLE]` 응답을 사용합니다. 이는 실제 검색/분석 결과가 아닙니다.\n- 일시적 ConnectionError/TimeoutError만 두 번까지 시도합니다(최초 호출 포함).\n- Each call is ephemeral; `run_id` is returned for identification only. No GET-by-ID endpoint exists yet.

## Explicit limitations
- Rule-based router (keyword baseline), not LLM tool calling.
- Mock evidence and analysis strings are **not actual retrieved evidence or parsed log results**.
- No auth, persistence, OpenTelemetry, replay, or cross-request execution state.\n- Retry attempts and checkpoint durability are not yet traced; current steps represent node transitions only.
- No public production deployment should be made in this state.

## Next milestone\nAdd checkpoint persistence, failure injection evaluation and structured trace metrics before real external tools.\n\nSee [ADR-002](docs/adr/002-node-fault-tolerance.md) for retry, timeout, and degradation trade-offs.

## Design notes
See [ADR-001](docs/adr/001-deterministic-router.md).
