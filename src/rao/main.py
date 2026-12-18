import logging
from typing import Annotated
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException
from langgraph.graph.state import CompiledStateGraph

from rao.api.schemas import RunRequest, RunResponse
from rao.orchestration.graph import build_graph
from rao.orchestration.state import AgentState

logger = logging.getLogger(__name__)
app = FastAPI(title="Reliable Agent Orchestrator", version="0.1.0")
graph = build_graph()


def get_graph() -> CompiledStateGraph:
    return graph


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/v1/runs", response_model=RunResponse)
async def create_run(
    request: RunRequest,
    runner: Annotated[CompiledStateGraph, Depends(get_graph)],
) -> RunResponse:
    if not request.query.strip():
        raise HTTPException(status_code=422, detail="query must not be blank")
    run_id = str(uuid4())
    initial: AgentState = {
        "run_id": run_id,
        "query": request.query,
        "route": "rag",
        "rag_result": None,
        "tool_result": None,
        "answer": None,
        "steps": [],
        "degraded": False,
        "failures": [],
    }
    try:
        # Each POST starts an independent execution, not a resumed thread.
        config = {"configurable": {"thread_id": run_id}}
        result = await runner.ainvoke(initial, config=config)
    except Exception as exc:
        logger.exception("Agent execution failed", extra={"run_id": run_id})
        raise HTTPException(status_code=500, detail="Agent execution failed") from exc
    if not result.get("answer"):
        logger.error("Agent returned empty answer", extra={"run_id": run_id})
        raise HTTPException(status_code=500, detail="Agent execution failed")
    return RunResponse(
        run_id=run_id,
        status="degraded" if result.get("degraded") else "completed",
        route=result["route"],
        answer=result["answer"],
        steps=result["steps"],
        failures=result.get("failures", []),
    )
