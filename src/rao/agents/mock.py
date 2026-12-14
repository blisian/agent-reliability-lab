from rao.orchestration.state import AgentState


async def rag_agent(state: AgentState) -> dict:
    """Mock evidence retrieval; this is NOT real RAG."""
    return {
        "rag_result": f"[MOCK 문서] '{state['query']}' 관련 운영 가이드를 찾았습니다.",
        "steps": [*state["steps"], "rag"],
    }


async def tool_agent(state: AgentState) -> dict:
    """Mock log analysis; no real log parsing occurs."""
    return {
        "tool_result": "[MOCK 로그] 504 오류 3건이 발견되었습니다.",
        "steps": [*state["steps"], "tool"],
    }
