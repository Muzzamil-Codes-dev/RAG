# Serving layer: parity with G0.2 and portfolio route

18 Oct 2026. Code commit 4eebe63, clean tree. Dev only; the test split and hold-out
contracts were not touched (the server loads only the 20 dev contracts).

## What was built

- **`src/contract_intel/graph/`** (LangGraph 1.2.16): `route` -> `contract_answer` | `portfolio`.
  - **Routing:** deterministic from the number of contract IDs (0 portfolio, 1 single,
    2 comparison; more than 2, or a repeated ID, is rejected). Never an LLM.
  - **Single and comparison:** both call `generation.evidence.build_evidence`, which is now
    shared with `scripts/generation_eval.py` and was moved out of its `run_questions`
    unchanged. That is R3b retrieval filtered to each named contract, top 5 units per
    contract. They then call `generation.pipeline.answer_question` (generate -> validate ->
    one retry with the failures -> abstain with the 3 closest clauses), exactly as G0.2.
  - **Comparison is not a fan-out.** G0.2 makes one generator call over the per-contract
    evidence grouped by contract, and the graph does the same.
  - **The retry loop stays inside `answer_question`**, not as graph edges, so the served path
    is the evaluated one. This is a deliberate deviation from CLAUDE.md's "LangGraph for the
    retry loop".
  - **Portfolio:** the generator maps the question to one template `{fits, field, operator,
    value}` under a strict schema (field and operator are enums: equals, contains, is_none,
    is_unknown, list). The model never outputs contract IDs, and a value that looks like one
    is rejected. The template runs as SQL over `contract_register` (split = dev). The answer
    lists matching contracts, citing the register's clause_id and quote where one exists. If
    no template fits, the status is insufficient_evidence. The prompt is
    `generation/prompts/portfolio_v1.md`.
  - The G0.3 judge stays off; `load_services` refuses a config that enables it.
- **`src/contract_intel/api/`:**
  - `POST /ask` and `GET /health`, with services loaded once at start-up.
  - Unknown contract IDs, more than 2 IDs, or a repeated ID return 422.
  - If start-up loading fails (no `data/` or no API key, as in the CI Docker check), `/health`
    still answers with `status: degraded` and `/ask` returns 503.
  - `/health` returns status, versions, index loaded, chunk and contract counts, and register
    row counts by split.
- **Logging:** one JSON record per request. It holds the request ID, route, contract IDs,
  evidence chunk IDs with rank and score, validation failure categories (never the quoted
  text), retry, outcome, tokens, cost, latency per node and versions. It never holds the
  question, clause text, prompts or outputs.
- **Versions in every response:** git SHA and dirty flag, G0.2 config hash, index version,
  parser version, model IDs and prompt paths. The index version the server computes
  (`parser-2.1.0-97c83a58...`) equals the one recorded by R3b_dev_p210, which independently
  confirms the same index.

## Parity check 1: replay (deterministic)

`evaluation/graph_parity.py replay` feeds every stored G0.2_dev model output back as the
model's reply, then checks evidence chunk IDs, final answer, retry and abstention, and that
every stored reply was consumed.

**Result: 90/90 exact** (`evaluation/results/graph_parity_replay/report.json`, git 4eebe63,
clean). The graph's retrieval, evidence, prompts' clause ID enum, validation, retry and
abstain logic reproduce G0.2 exactly.

## Parity check 2: live (real generator, temperature 0, seed 20261017)

`evaluation/graph_parity.py live` ran the graph over the same 90 questions
(`evaluation/results/graph_parity_live/`, generation $0.56).

| | Graph vs G0.2_dev | G0.2_dev vs G0.2_dev_rerun (same pipeline, two runs) |
|---|---|---|
| Evidence identical | 90/90 | 90/90 |
| Status differs | 2 | 2 |
| Answer text differs | 15 | 19 |
| Citations differ | 8 | 8 |
| All three fields identical | 71/90 | |

Every difference has identical evidence. All but 7 are on questions that already differ
between the two stored G0.2 runs. The 7 that do not:

| Question | Field | Difference |
|---|---|---|
| Q002 | answer | "each shipment" vs "any shipment" |
| Q022 | answer | "Delaware law governs the agreement." vs "The agreement is governed by the laws of the state of Delaware." |
| Q041 | answer | same facts, clauses reordered |
| Q104 | answer | same facts, word order |
| Q047 | citations | same clause, a shorter quote span |
| Q101 | citations | same quote plus a trailing period |
| Q067 | status | partially_answered vs answered. All three runs say the cap is redacted and quote the clause, so both labels are acceptable under the grading rule |

**Conclusion.** The replay shows the pipeline is identical. The live differences are sampling
variation at temperature 0, of the same size as G0.2's own run-to-run spread. The fingerprints
support this: G0.2_dev used `fp_2a0801036e` and `fp_3c3d8fed9a`, and the graph run used those
two plus `fp_864ab32ff5`.

## Portfolio route: Q153 to Q155 (live)

| Question | Template chosen | Status | Precision | Recall |
|---|---|---|---|---|
| Q153 Delaware law, and the law of the others | none (see below) | insufficient_evidence | n/a | 0.0 |
| Q154 automatic renewal | renewal_type equals "automatic" | answered | 1.0 | 1.0 |
| Q155 no liability cap | liability_cap is_none | answered | 1.0 | 1.0 |

**Q153 fails because of the mapping prompt, not the register.**

- **What happened:** the model chose `governing_law` with `list` (every contract's law),
  which would answer both parts. But it set `fits: false`, because `portfolio_v1.md` tells it
  to refuse questions "needing more than one condition", and Q153 asks two things.
- **Why it matters:** the register itself answers Q153 correctly (governing law 20/20 by SQL,
  `evaluation/score_register.py`).
- **Why no fix yet:** tuning the mapper on a 3-question benchmark would be fitting to it.
- **Proposed fix (needs your decision):** allow `list` for "which X, and what about the
  others" questions, and score list answers by per-contract agreement rather than by the
  matched set.

Portfolio mapping cost: $0.004 for three questions.
