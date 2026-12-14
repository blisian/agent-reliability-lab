# ADR-002: Node-level retry and explicit degraded responses

- Date: 2026-12-14
- Status: Proposed / implementation in PR
- Scope: Mock RAG and Tool nodes; not yet production-ready

## Context
The M01 graph previously propagated any agent exception to FastAPI as HTTP 500.
That prevents measuring the distinction between completed and partially recovered runs.
RAG/tool responses are currently mock strings, not real evidence.

## Decision
Use LangGraph >=1.2 node-level `RetryPolicy`, `TimeoutPolicy`, and
`error_handler` rather than writing a custom retry loop.

1. Retry only transient `ConnectionError` and `TimeoutError`, at most 2
   attempts including the initial attempt.
2. Apply a 10-second wall-clock limit to each asynchronous agent attempt.
3. On unrecovered errors, mark `degraded`, retain a machine-readable failed
   node identifier and produce an explicit `[UNAVAILABLE]` placeholder. Use
   `Command(goto=...)` to explicitly resume the intended branch after the error
   handler (normal node edges do not automatically continue from the handler).
4. Do not expose raw exceptions to API clients.
5. Preserve the original route (rag/tool/both). A `both` request may still
   show results from its successful node.

## Trade-offs
- This is **graceful degradation**, not a real fallback LLM or verified recovery.
- Per-node retries are safer than retrying the entire graph, but real tools that
  cause external side effects need idempotency keys and effect-aware policies.
- Local `steps` records node transitions, **not retry attempt counts**.
  Exact attempt tracing and durable checkpoint persistence are deferred.
- `run_timeout` is not a complete end-to-end SLA or a guarantee that
  non-cooperative blocking code is stopped.
- A degraded HTTP 200 is an explicit product contract here, distinct from a
  Graph execution crash (HTTP 500). The response body must be inspected.

## Verification plan
- No failure: existing routing tests remain unchanged.
- One transient failure then success: two agent attempts, completed.
- Persistent transient failure: two attempts, degraded.
- Permanent ValueError: one attempt, degraded.
- A node exceeding its timeout: degraded; companion node still runs on both route.
- Raw exception details must never appear in API response.

## Next step
Add durable checkpointer + run/thread identity and a data-backed evaluation
suite before introducing real LLM or state-mutating tools.
