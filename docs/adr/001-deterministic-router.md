# ADR-001: Start with a deterministic router

Status: Accepted for Milestone 01

## Context
We need to verify routing, state transitions, API contracts, and failures without LLM nondeterminism or API credentials.

## Decision
Use a keyword-based router with three paths: rag, tool, both. Route `both` sequentially through rag and tool.

## Consequences
+ Offline and deterministic CI tests.
+ Easily inspectable routing behavior.
- Does not generalize to paraphrases, new languages, or ambiguous instructions.
- This is NOT evidence of production-quality agent routing.

## Follow-up
Build a labeled routing dataset and compare this baseline with an LLM router on accuracy, p95 latency, and token cost.
