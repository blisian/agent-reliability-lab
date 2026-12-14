"""Node-level failure policy: retry transient errors, then degrade safely.

A degraded response reports unavailable evidence instead of inventing an answer.
External side effects must be idempotent before retry is enabled on real tools.
"""

from langgraph.errors import NodeError
from langgraph.types import Command, RetryPolicy, TimeoutPolicy

from rao.orchestration.state import AgentState


def retry_policy(max_attempts: int = 2) -> RetryPolicy:
    if max_attempts < 1:
        raise ValueError("max_attempts must be at least 1")
    return RetryPolicy(
        max_attempts=max_attempts,
        initial_interval=0.01,
        jitter=False,
        retry_on=(ConnectionError, TimeoutError),
    )


def timeout_policy(seconds: float = 10.0) -> TimeoutPolicy:
    if seconds <= 0:
        raise ValueError("seconds must be positive")
    return TimeoutPolicy(run_timeout=seconds)


def _failed_result(state: AgentState, error: NodeError, node: str) -> dict:
    # Do not include exception strings: they may contain secrets or user data.
    return {
        "degraded": True,
        "failures": [*state.get("failures", []), node],
        "steps": [*state["steps"], f"{node}_failed"],
    }


def on_rag_failure(state: AgentState, error: NodeError) -> Command:
    # An error handler is a separate execution task: explicitly choose the next node.
    return Command(
        update={
            **_failed_result(state, error, "rag"),
            "rag_result": "[UNAVAILABLE] Document retrieval did not complete.",
        },
        goto="tool" if state["route"] == "both" else "compose",
    )


def on_tool_failure(state: AgentState, error: NodeError) -> Command:
    return Command(
        update={
            **_failed_result(state, error, "tool"),
            "tool_result": "[UNAVAILABLE] Log analysis did not complete.",
        },
        goto="compose",
    )
