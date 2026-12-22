# Adaptive agentic RAG: design

Status: approved by the repo owner, 22 Dec 2026.

## Why

The G0.2 pipeline retrieves once and generates once. On the 90 dev questions it gets 77 correct.
Its failures have two shapes a second look could fix:

- **Retrieval misses:** the gold clause is at rank 6 to 16, outside the top 5 (Q053, Q098, Q127, Q143).
- **Citation selection:** the gold clause is in the evidence, but a neighbour is cited (Q010, Q107).

Portfolio questions with two parts ("which use Delaware law, and what do the others use?") are refused.
The project should also show agent engineering, not only a LangGraph wrapper.

## Goals

1. Escalate to a tool-using agent only when the cheap pipeline is not good enough.
2. A verifier that sees all the evidence, not only the cited clauses.
3. Portfolio questions with several conditions, and "a subset and the rest".
4. The same tools available to other AI clients through MCP.
5. A React app: live steps, page view with the cited quote highlighted, upload, old against new.
6. A paired comparison with G0.2 on dev for at most $2.50.

## Non-goals and anti-goals

- No test-split run. The test split is spent (CLAUDE.md). Hold-outs are never loaded or inspected.
- No change to retrieval v1 or G0.2. They are the baseline and must stay reproducible.
- No auth or multi-tenant hosting. The server binds to localhost.
- Failure would be: a better-looking demo whose accuracy claim does not survive a question about noise.

## Approaches considered

| Approach | Trade-off | Verdict |
|-|-|-|
| Agent answers every question | Simple, but several times the cost and slower on questions already answered | Rejected |
| Hand-written agent loop | Most control, but rebuilds what a library does | Rejected by the owner, who wants to learn the SDK |
| **G0.2, then verify, then escalate to an OpenAI Agents SDK agent** | Two paths to maintain; most questions stay cheap, and stored G0.2 answers can be reused | **Chosen** |

LangGraph is removed. It only chose between two functions, which plain code does.

## How it works

1. G0.2 answers (unchanged).
2. If it answered, the verifier reads the question, answer and all evidence, and accepts or objects.
3. If it abstained or the verifier objected, the agent runs. Tools: search, read clause, look up
   definition, follow cross-references, submit answer. (As built, the register stays with the
   portfolio planner and the MCP server; the agent has no register tool.)
4. `submit_answer` runs the same deterministic checks as G0.2 and returns the failures, so the
   agent can correct itself. Only clauses it has opened or seen in search can be cited.
5. The verifier checks the agent's answer. If it objects, the system abstains.

Rules fixed before any paid run:

- An answer the verifier rejected is never shown as the final answer.
- If the agent runs out of turns, budget or hits an error, the system abstains.
- If the verifier itself cannot run, the G0.2 answer is returned and marked unverified.
- Contract scope comes from the request. A tool call outside that scope is refused in code.

Portfolio questions map to a plan: up to three filters joined by AND, the fields to show, and
optionally the fields to show for the contracts that did not match. SQL runs it. If the register
cannot answer, the agent searches the corpus, and the status is capped at `partially_answered`,
because a search is not an exhaustive review.

## Budget and privacy

- Every model call is charged to a ledger on disk. A call whose worst case would pass the limit is
  refused before it is sent. Default limit $2.50, and $0.05 per question for the agent.
- SDK tracing is on for the public contracts and off when an uploaded contract is in scope.
- Logs keep the existing rule: IDs, scores and costs, never question or clause text.

## Evaluation

Run A1 on dev, reusing stored G0.2 answers and grades as arm A. Regrade only changed answers, with the
same pinned grader. Report wins, losses, exact McNemar and bootstrap CI. One run is affordable, not the
two the retention rule asks for, so the result is labelled preliminary. Q153 shaped the portfolio
plan, so passing it is a regression check, not evidence of generalisation.
