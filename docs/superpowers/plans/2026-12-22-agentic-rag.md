# Adaptive Agentic RAG Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Escalate weak G0.2 answers to a verified tool-using agent, and serve it through an API, MCP and a React app.

**Architecture:** Framework-free tools and checks at the core; the OpenAI Agents SDK, MCP and FastAPI are thin adapters over them. G0.2 stays unchanged as the first stage and the baseline.

**Tech Stack:** Python 3.12+, OpenAI Agents SDK, FastAPI, MCP, React, TypeScript, Vite.

**Spec:** docs/superpowers/specs/2026-12-22-agentic-rag-design.md

## Global Constraints

- Dev split only. Never load C007, C011, C015, C022 or C024.
- Hard limit $2.50 across all paid calls; $0.05 per agent run; 6 agent turns.
- Tests make no network calls. ruff and strict mypy stay clean.
- Never log question, clause or answer text. No em dashes in prose.

## Review Focus

- Agent asks for a contract outside the request: refused, and no text returned (Task 2).
- Agent cites a clause it never saw: `submit_answer` rejects it (Task 2).
- Budget runs out in the middle of a run: abstain, no crash (Tasks 1 and 4).
- Upload is not a PDF, is too big, or has no text: a clear 4xx (Task 6).
- Client disconnects or the pipeline fails during streaming: a final error event, never a silent stop (Task 5).

## Tasks

- [x] **1. Dependencies and budget.** Upgrade `openai`, add `openai-agents`, drop `langgraph`. `agent/budget.py`: `SpendLedger(path, limit_usd)` with `reserve(worst_case_usd)` and `record(usd, label)`; `BudgetExceeded`. Tests: refuses past the limit, survives a restart, concurrent records are not lost.
- [x] **2. Tools.** `agent/toolbox.py`: `ContractToolbox(corpus, retrieve, register, scope)` with `search_clauses`, `read_clause`, `lookup_definition`, `follow_references`, `query_register`, `check_answer`. Tests: scope refusal, unseen citation refusal, references resolve or are reported unresolved.
- [x] **3. Verifier.** `agent/verifier.py`: `Verifier.check(question, answer, evidence) -> Verdict(accepted, issue, reason, better_clause_ids)`. Unknown clause IDs are dropped.
- [x] **4. Agent and orchestration.** `agent/researcher.py` (Agents SDK) and `agent/adaptive.py` (`AdaptiveAnswerer.answer`), emitting `StepEvent`s. Tests use the SDK's `ScriptedModel`: accept, escalate, abstain, budget, verifier failure.
- [x] **5. Portfolio plan and API.** `generation/portfolio_plan.py`; replace `graph/` with `serving/`; `POST /ask/stream` (server-sent events). Existing API tests stay green.
- [x] **6. Documents and MCP.** Upload, page images, quote highlights; `mcp_server.py` over the same toolbox.
- [x] **7. React app** in `web/`, replacing the Streamlit demo.
- [x] **8. Evaluation.** `scripts/agent_eval.py`: resumable, budget-capped, paired against stored G0.2.
- [ ] **9. Verify and document.** README, CLAUDE.md, CI, end-to-end check, pull request.
