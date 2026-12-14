# Roadmap: Reliable Agent Orchestrator

Reviewed: 2026-12-14. Verified source and proposals are explicitly separated.

## Verified M01 (main)
- Python 3.12+, FastAPI, LangGraph StateGraph, deterministic mock RAG/Tool nodes.
- Keyword router (rag/tool/both); both runs sequentially.
- Ruff and pytest CI passed on main: Actions run 49230217055.
- No actual LLM, retrieval corpus, checkpoints, auth or real operational SLAs.

## M02-A: Node fault tolerance (merged in PR #2; verified on PR CI)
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

## M03-G: Ontology and Graph RAG (proposal)
Goal: answer multi-entity, multi-hop questions with traceable evidence while comparing
against a simpler vector-only baseline. This milestone is planned, not implemented.

### Realistic domain
- Start with a small corpus of openly licensed, synthetic system-operation runbooks,
  incident descriptions and service dependencies (no company systems or secrets).
- Example: Which downstream services may be impacted when a dependency fails, and
  which runbook and source support each relationship?

### Implementation slices
1. **Ontology v0.1:** define Entity types (Service, Incident, Error, Runbook),
   Relationship types (DEPENDS_ON, AFFECTS, HAS_ERROR, MITIGATED_BY), identifiers,
   evidence references, cardinality and schema validation.
2. **Ingestion:** deterministic seed triples first; later optional extraction pipeline.
   Every relation includes source document ID, offset/quote, version and confidence.
   Reject unsupported edges and deduplicate normalized entity IDs.
3. **Retrieval:** reuse the same source corpus for Vector RAG, bounded Graph traversal
   (1-2 hops), and Hybrid Graph+Vector retrieval; explicit hop and result budgets.
4. **Answer composition:** cite original documents, not graph edges alone; state when
   evidence is insufficient, contradictory or graph traversal returns no path.
5. **Evaluation:** a fixed QA set of single-hop and multi-hop questions, including
   negative/no-answer cases. Measure Recall@k, Precision@k, evidence groundedness,
   answer correctness, p50/p95 latency and indexing/query resource costs.
6. **Reliability/security:** detect stale/incorrect entity links, cycles, ambiguous IDs,
   invalid edge provenance, malicious instructions embedded in retrieved documents,
   and graceful degradation when the graph store is unavailable.

### Data and technology trade-offs
- Begin with a small Python adjacency model or SQLite relational edges, and an
  embedding index only where measurements warrant it. Do not require Neo4j merely
  for technology showcase; adopt a graph database if scale, graph querying, access
  patterns or multi-writer needs justify operating one.
- Ontology models the domain; Graph RAG is a retrieval strategy. Neither guarantees
  better answers than Vector RAG. Confirm any improvement through paired tests.
- Extracted relationships are hypotheses until backed by verifiable source passages.
- Record choice and limitations in ADR-003 before introducing a graph database.

### Acceptance criteria
- Fully synthetic or license-cleared corpus with versioned ontology and 20+ reviewed QA
  cases (including multi-hop and no-answer examples).
- Automated tests for schema, provenance, bounded traversal, source citations,
  empty graph and incorrect link handling.
- Reproducible comparison of Vector, Graph and Hybrid on the same questions, with
  recorded environment and actual measurements; do not claim gains in advance.
- Clear demo: question -> entity resolution -> graph paths -> cited source -> answer.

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
- https://neo4j.com/developer/genai-ecosystem/graphrag-python/
