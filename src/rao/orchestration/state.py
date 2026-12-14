from typing import Literal, TypedDict

Route = Literal["rag", "tool", "both"]


class AgentState(TypedDict):
    run_id: str
    query: str
    route: Route
    rag_result: str | None
    tool_result: str | None
    answer: str | None
    steps: list[str]
    degraded: bool
    failures: list[str]
