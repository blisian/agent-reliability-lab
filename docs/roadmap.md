# Roadmap: Reliable Agent Orchestrator

Reviewed: 2026-12-14. Verified source and proposals are explicitly separated.

## Verified M01 (main)
- Python 3.12+, FastAPI, LangGraph StateGraph, deterministic mock RAG/Tool nodes.
- Keyword router (rag/tool/both); both runs sequentially.
- Ruff and pytest CI passed on main: Actions run 49230217055.
- No actual LLM, retrieval corpus, checkpoints, auth or real operational SLAs.

## M02-A: Node fault tolerance (PR #2; not merged)
- Native LangGraph RetryPolicy, TimeoutPolicy, error_handler and Command recovery routes.
- Retry transient ConnectionError and TimeoutError only; two attempts including initial.
- Explicit degraded status, safe unavailable placeholders and failure-node list.
- Done when all PR lint/tests pass: transient recovery, permanent error, timeout, partial success.

## M02-B: Durable execution (proposal)
- Thread/run identity and a local checkpointer; production requires durable persistence.
- Test interrupted/resumed runs, concurrent thread isolation and crash replay.
- ADR: checkpoint durability vs latency, replay and idempotency keys.

## M03: Real tools and LLM (proposal)
- Small licensed local corpus + vector retrieval; structured synthetic log-analysis tool.
- Structured tool schemas, guarded inputs, secrets-safe logging and deadline budgets.
- Provider interface with offline mock mode; no API key required for deterministic tests.
- Do not retry tools with side effects without an idempotency or compensation policy.

## M04: Evaluation and observability (proposal)
- Versioned JSONL cases: success, intermittent fault, permanent fault, timeout, partial success.
- Structured trace: run_id, node, attempt, elapsed_ms, status, error category.
- Report test-derived completion/degraded/recovery rates and latency p50/p95.
- When LLM connected: measure quality, token consumption and cost (never invent numbers).
- CI deterministic regression must not depend entirely on LLM-as-judge.

## M05: Security, packaging and demonstration (proposal)
- Reproducible uv.lock, nonroot container, example env, security checks and CI.
- README with architecture, ADRs, commands, API examples, results and limitations.
- Done when clean clone can run all checks and demo without private data.

## Scope and engineering rules
1. A testable complete milestone outranks numerous cosmetic commits.
2. Never represent mock text as retrieved evidence.
3. Use native LangGraph reliability primitives before building abstraction layers.
4. Separate code-verified behavior, test-executed behavior and future plans.
5. Do not merge failing CI into main.

## Sources (as reviewed 2026-12-14)
- https://docs.langchain.com/oss/python/langgraph/fault-tolerance
- https://docs.langchain.com/oss/python/langgraph/interrupts
- https://developers.openai.com/api/docs/guides/agent-evals
