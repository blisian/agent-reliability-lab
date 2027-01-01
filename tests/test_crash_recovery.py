import signal
import subprocess
import sys

import pytest

WORKER = r"""
import asyncio
import os
import signal
import sys
from pathlib import Path

from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from rao.orchestration.graph import build_graph

db, trace, mode = sys.argv[1:]


def record(event):
    with Path(trace).open("a", encoding="utf-8") as stream:
        stream.write(event + "\n")
        stream.flush()
        os.fsync(stream.fileno())


async def rag(state):
    record("rag")
    return {"rag_result": "evidence", "steps": [*state["steps"], "rag"]}


async def tool(state):
    record("tool_enter")
    if mode == "crash":
        os.kill(os.getpid(), signal.SIGKILL)
    record("tool_complete")
    return {"tool_result": "analysis", "steps": [*state["steps"], "tool"]}


async def main():
    config = {"configurable": {"thread_id": "crash-test"}}
    initial = {
        "run_id": "crash-test", "query": "문서 로그 분석", "route": "rag",
        "rag_result": None, "tool_result": None, "answer": None,
        "steps": [], "degraded": False, "failures": [],
    }
    async with AsyncSqliteSaver.from_conn_string(db) as saver:
        graph = build_graph(rag_node=rag, tool_node=tool, checkpointer=saver)
        if mode == "resume":
            saved = await graph.aget_state(config)
            assert saved.next == ("tool",)
            assert saved.values["rag_result"] == "evidence"
            assert saved.values["steps"] == ["route", "rag"]
        result = await graph.ainvoke(
            initial if mode == "crash" else None, config, durability="sync"
        )
        assert result["answer"] == "evidence\nanalysis"
        assert result["steps"] == ["route", "rag", "tool", "compose"]
        assert result["degraded"] is False
        assert (await graph.aget_state(config)).next == ()


asyncio.run(main())
"""


@pytest.mark.skipif(sys.platform != "linux", reason="Linux SIGKILL recovery test")
def test_process_crash_recovery(tmp_path):
    trace = tmp_path / "trace.txt"
    args = [
        sys.executable, "-c", WORKER,
        str(tmp_path / "checkpoint.sqlite"), str(trace),
    ]
    crashed = subprocess.run([*args, "crash"], capture_output=True, timeout=30)
    assert crashed.returncode == -signal.SIGKILL, crashed.stderr
    assert trace.read_text(encoding="utf-8").splitlines() == ["rag", "tool_enter"]

    resumed = subprocess.run([*args, "resume"], capture_output=True, timeout=30)
    assert resumed.returncode == 0, resumed.stderr
    assert trace.read_text(encoding="utf-8").splitlines() == [
        "rag", "tool_enter", "tool_enter", "tool_complete",
    ]
