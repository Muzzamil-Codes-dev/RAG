# Contract Intelligence RAG

Ask a question about a contract and get an answer that cites the exact supporting clause, or an explicit "insufficient evidence" when the contract does not say. Built for supplier, maintenance and service agreements: the kind an aviation parts and services business holds by the hundred.

## 1. What it is

A retrieval-augmented question-answering service over 25 real commercial contracts (CUAD v1: supply, maintenance, service and outsourcing agreements, native PDFs). You select one contract, two contracts to compare, or none for a portfolio question. Single and comparison questions are answered from retrieved clauses. The model can only cite clauses it was shown, and deterministic checks confirm that every quote and number is really in the cited clause. Portfolio questions ("which contracts renew automatically?") are answered by SQL over an extracted contract register. When the evidence does not answer the question, the system abstains and returns the closest clauses instead of guessing.

On top of that evaluated pipeline sits an agent that is used only when it is needed. A verifier checks each first answer against all the evidence. If it objects, or if there was no answer, a research agent (OpenAI Agents SDK) searches further, and its answer has to pass the same checks. The web app shows every step as it happens and highlights the cited words on the contract page. The same tools are available to other programs over MCP.

**Real dev example** (Q138, contract C009, graded correct):

> **Q:** How much notice does a party need to give to stop the XIMAGE maintenance agreement from auto-renewing?
>
> **A:** A party must give at least sixty (60) days prior written notice to stop the XIMAGE maintenance agreement from auto-renewing.
>
> **Citation:** `C009:2` (2. TERM OF AGREEMENT): "either party gives at least sixty (60) days prior written notice of the non-renewal of this Agreement"

Source: `evaluation/results/G0.2_dev/per_question.jsonl` (Q138).

## 2. Results

**The agent is promising, not proven.** On the same 90 dev questions it turned 4 wrong answers into correct ones and broke none: 81 correct against 77, the same in two runs (p = 0.125). That is below this repo's bar of p < 0.05, and the score is optimistic, because the agent was improved after reading its first failures on these questions (`reports/A1_summary.md`, `reports/A2_summary.md`).

The table below is the pipeline without the agent (G0.2). The test split was used once, before the agent existed, and is not run again.

**Dev held up on unseen contracts; test ran once on a frozen split.**

| Metric | Dev (20 contracts) | Test (5 hold-out contracts) |
|-|-|-|
| Within-contract Recall@5 / MRR / R@1 | 0.926 / 0.823 / 0.722 | 0.935 / 0.903 / 0.830 |
| Corpus-wide Recall@5 / R@10 | 0.849 / 0.877 | 0.963 / 0.978 (5 contracts, not comparable) |
| Correct / partial / incorrect (LLM grader) | 77 / 5 / 8 of 90 (85.6%, CI 0.77 to 0.91) | 45 / 2 / 4 of 51 (88.2%, CI 0.77 to 0.95) |
| Citation precision / recall (strict) | 0.900 / 0.827 | 1.000 / 0.931 |
| Quote validity, first attempt | 0.978 | 0.983 |
| Abstention precision / recall (absent questions) | 0.722 / 1.000 (13 absent) | 0.400 / 0.667 (3 absent, indicative only) |
| Redacted values handled (cite and say redacted) | 13 / 15 | 4 / 4 |
| Portfolio | Q154, Q155: 1.0; Q153 refused | Q134 refused (0/5) |
| Generation cost, mean latency | $0.556 / 90, 1,576 ms | $0.348 / 51, 1,376 ms |

Source: `reports/FINAL_test_results.md` (dev column: `R3b_dev_p210` and `G0.2_dev`; test column: `evaluation/results/final_v1/`); portfolio dev: `reports/serving_parity.md`.

- **Why dev Recall@5 is 0.926, not 0.938.** Retrieval was frozen at R3b with within-contract R@5 0.938 on parser 2.0.0. Parser 2.1.0 fixed "N.0" section numbering in one contract. That moved one gold clause (Q143) from rank 2 to rank 16, giving 0.926. Every generation and test number uses parser 2.1.0, so 0.926 is the consistent dev figure (`reports/G0_summary.md`, "Retrieval v1 on the new parse").
- **The intervals overlap almost completely,** so the claim is that dev held up, not that test is better.
- **Dev grades are grader-only** here, so they compare like for like with test. With 47 hand grades the dev figure is 77 / 6 / 7 (`reports/G0_summary.md`).

## 3. Architecture

```mermaid
flowchart LR
    A[Question +<br/>contract IDs] --> B{How many IDs?}
    B -- "1 or 2" --> C[Hybrid retrieval<br/>top 5 clause units<br/>per contract]
    C --> G[First answer: G0.2<br/>generate, check quotes<br/>and numbers, retry once]
    G -- answered --> V{Verifier<br/>sees all evidence}
    V -- accepts --> R[Answer with<br/>clause citations]
    V -- objects --> AG
    G -- no answer --> AG[Research agent<br/>max 6 turns, $0.05]
    AG -- "answer that passes the<br/>quote and number checks" --> V2{Verifier again}
    V2 -- accepts --> R
    V2 -- objects --> X[Abstain]
    AG -- "no answer, or limit reached" --> X
    B -- "0" --> P[Model writes a<br/>query plan]
    P -- fits --> S[SQL over the<br/>contract register]
    S --> R
    P -- "does not fit" --> AG
```

- **Verifier.** One call that sees every retrieved clause, not only the cited ones. That is the difference from the entailment judge that failed its bar (G0.3), which could not notice that a neighbouring clause answers better.
- **Research agent.** It can search again (without repeats), read a clause in full, look up definitions and follow "subject to Section 12" references. Its only way out is `submit_answer`, which runs the same deterministic quote and number checks as the first answer and returns the failures for it to fix. A researched answer the verifier rejects is never shown.
- **Early answer.** A first answer that passed the quote and number checks is shown at once, marked "Still checking this", while the verifier reads it. If the verifier objects, it is taken off the page and the result says why. This makes an answer readable after a median of 1.6 s instead of 2.9 s on 8 timed dev questions, without changing the final answer (`reports/speed_summary.md`).
- **Limits.** The tools refuse any contract outside the request, so scope does not depend on the prompt. Each question has a turn limit and a cost limit, and the last affordable turn offers only `submit_answer`, so the agent has to conclude. A ledger on disk refuses any call whose worst case would pass the total limit (`experiments/configs/A2.yaml`).
- **Portfolio plans.** Up to three AND conditions, plus values to show for the matches and for the rest. This handles "which are governed by Delaware law, and what governs the others?", which the single template refused.

- **Routing.** It is decided from the request, never by an LLM. One contract ID means single, two means comparison, none means portfolio. Contract IDs only ever come from the request, and unknown or hold-out IDs get a 422.
- **Ingestion** (offline). PyMuPDF text, then header/footer removal, then a clause tree built from the numbering. Every clause has a stable ID such as `C019:9.1`. The unit that is retrieved is not necessarily the unit that is cited: citations always point at a real clause node.
- **Retrieval (R3b).**
  - One unit per clause, prefixed with its heading path. Units under 40 tokens are merged and units over 500 are split.
  - Dense search uses bge-base-en-v1.5 with exact inner product in numpy. Sparse search is BM25 with a contract-aware tokeniser that keeps `14.2`, `£500,000` and `thirty (30)` intact.
  - The two are combined by weighted min-max fusion (0.5 / 0.5), with no reranker.
- **Generation (G0.2).** gpt-4.1-2025-04-14 at temperature 0 with a fixed seed. It returns a strict JSON schema whose `clause_id` field is an enum of the evidence IDs, so the model cannot cite a clause it was not shown.
- **Validation,** in order:
  1. The output matches the schema.
  2. Every claim is cited.
  3. Every quote is a verbatim (normalised) substring of the cited clause.
  4. Every number in the answer appears in a cited quote.
  5. The status is consistent.
  6. The absence rule: "not stated" is only allowed through the insufficient_evidence status.
- **Retry and abstain.** One retry with the list of failures, then abstention with the 3 closest clauses. There is no retrieval-score threshold, because fused scores do not separate answerable from unanswerable questions (`reports/R4_summary.md`).
- **Register.** Portfolio plans use a fixed set of operators (equals, contains, is_none, is_unknown, list) and run as parameterised SQL over a 7-field register. Each register value carries its source clause and a verbatim quote.
- **Serving.** FastAPI. `/ask/stream` sends each step, and the first answer before it is checked, as server-sent events; `/ask` returns the answer at once. Every response carries the git SHA, config hash, index version and model IDs. Logs are JSON with IDs, scores and latency, never question or clause text.

## 4. How it was built

Each rung changed one variable from the previous one and was compared per question with paired tests (exact McNemar plus bootstrap CI), within a contract and across the corpus.

| Rung | Change | Within R@5 | Verdict and why |
|-|-|-|-|
| R0 | Fixed 500-token windows, dense only | 0.747 | Baseline |
| R0q | Query normalisation on R0 | 0.784 | Dropped: +3 net, p = 0.375 (noise) |
| R1 | Clause-aware units | 0.926 | **Kept:** net +15, p < 0.001; R@1500 0.654 to 0.938 |
| R1b | LangChain recursive splitter | 0.802 | Dropped: indistinguishable from fixed windows at equal budget |
| R1c | LangChain semantic chunker | 0.926 | Dropped: 123 of 286 chunks exceed the 512-token limit, which inflates R@5; R@1500 0.506 |
| R1q | Query normalisation on R1 | 0.926 | Dropped: 0 net on R@5 |
| R2 | BM25 only | 0.889 | Dropped: -3 net within |
| R3 | Hybrid, RRF k=60 | 0.926 | Dropped under the original rule (corpus +6, p = 0.07) |
| R3b | Hybrid, weighted min-max fusion | 0.938 | **Kept:** corpus R@5 net +8, p = 0.021, CI [+0.027, +0.185]; no redacted loss |
| R4 | Cross-encoder rerank, top 20 | 0.963 | Dropped: +2 net, p = 0.625, one redacted loss, 11 to 16 s per query on CPU |
| R4b | Rerank every unit | 0.951 | Dropped: +1 net, one redacted loss |
| G0 | Generation baseline | | Abstention precision 0.458: our own numbers check rejected correct answers |
| G0.1 | Fix the numbers check | | **Kept:** abstention precision 0.733, false abstentions 13 to 4, citation recall 0.846 |
| G0.2 | Absence only via insufficient_evidence | | **Kept:** 13/13 absent questions abstained in both runs (was 11/13) |
| G0.3 | Entailment judge on cited evidence | | Dropped: failed the pre-set bar (missed Q010, Q143; blocked only Q015, Q009) |

Sources: `reports/R1_summary.md`, `reports/R2_R3_summary.md`, `reports/R4_summary.md`, `reports/G0_summary.md`.

R3b was kept under a retention rule refined after seeing R2/R3: a significant gain in either scope counts. This is recorded as post-hoc in `reports/R4_summary.md`.

## 5. Deliberately left out, and why

- **Cross-encoder reranker.** No significant gain in either scope, one redacted loss, and 11 to 16 s per query on CPU (`reports/R4_summary.md`).
- **Entailment judge (G0.3).** It sees only the cited clauses, so it cannot catch an answer that cites the wrong clause, which is the dangerous failure class here. It failed its own pre-set bar (`reports/G0_summary.md`). The code is kept, disabled.
- **G1 parent context and G2 definition expansion.** Retrieval is near ceiling within a contract (R@10 0.963 on dev), and remaining errors are mostly citation selection and retrieval misses, not missing context. They were descoped before being built.
- **Clause-type classification.** It was designed but is not needed by any evaluated path.
- **LangGraph.** It was used for three fixed routes and a call. Plain functions do the same with less code, and the replay check still gives 90 of 90 identical answers.
- **An agent for every question.** 77 of 90 first answers are already correct on dev. Sending all of them through an agent would add cost, latency and new ways to be wrong.

## 6. Evaluation method

- **Gold set.** 145 questions (93 dev, 52 test), labelled against the PDF rather than the parser, each with page, verbatim quote and clause number as written. Answer types are answered, redacted (value blacked out; the correct behaviour is to cite it and say so) and absent (the correct behaviour is to abstain). Source: `evaluation/gold/questions.csv`.
- **Audit.** Before the freeze, the gold set was audited by isolated reviewers who saw only the PDFs, with opaque IDs, shuffled order and a severity scheme (`reports/label_audit.md`, `reports/label_audit_full.md`, `reports/label_changes.md`). Questions added later were drafted by an isolated agent that had not seen system outputs, tagged `agent_drafted`, and blind-audited or approved by a human.
- **Hold-outs.** Five contracts (C007, C011, C015, C022, C024) were never used for development or parser tuning. Test questions use only hold-outs and dev questions use only dev contracts, enforced in code (`scripts/validate_gold.py`).
- **Freeze.** The test split was hash-frozen on 15 Oct 2026, SHA-256 `537b3547...` (`evaluation/gold/TEST_FREEZE.md`). Every eval script refuses `--final` on a hash mismatch. Test ran exactly once, on a clean tree.
- **Statistics.** Changes were compared per question with exact McNemar and paired bootstrap 95% CIs, in both scopes. When chunk sizes differ, comparisons use equal token budget (R@1500). Generation noise is about 2 questions in 90, so generation changes were compared over two runs.
- **Grader.** gpt-5.5-2026-04-23, pinned, a different model from the generator. It was validated against blind human grades in two rounds (`reports/G0_summary.md`):
  - Round 1, 30 random questions: **30/30** agreement.
  - Round 2, 17 questions deliberately chosen as hard cases: blind agreement **0.53, kappa 0.23**. After the human fixed factual slips it was 0.65, kappa 0.44. A later 0.98 figure is adjudicated and partly circular, so it is not claimed.
  - The grader was never more lenient than the human, but it once marked a wrong-clause answer correct (Q107).
- **Reproducibility.** Every run records git SHA (clean tree required), config hash, index version, parser version and pinned model snapshots.

## 7. Failure analysis and limitations

- **Supported but wrong answers.** These are the dangerous class: every check passes, but the answer is wrong.
  - Q010 and Q107 (dev): the gold clause was retrieved at rank 2 or 3, but the generator cited a neighbouring clause.
  - Q143 (dev): the gold clause was never retrieved (rank 16).
  - Q125 (test, absent): the contract does not state the second-year fee. The absence rule caught the first attempt. On retry the model cited the fee clause itself and answered with the mechanism (first-year fee plus an unstated cost increase) as partially_answered. It is the only test question where the system answered instead of abstaining.
  - Source: `docs/LIMITATIONS.md` §11.
- **Retrieval-miss abstentions.** On test, all 3 false abstentions (Q017, Q092, Q096) had the gold clause at rank 8 or 9. The generator correctly refused to answer from evidence that did not contain the answer. That is a safe failure, and the same pattern as dev Q053, Q098 and Q127. Source: `reports/FINAL_test_results.md`.
- **Portfolio template mapper (baseline).** "Which are governed by Delaware law, and what law governs the others?" (Q153 dev, Q134 test) is refused. The mapper picks the right template, then sets `fits: false` because of its "one condition only" rule. The register itself answers Q153 correctly (20/20 by SQL). Query plans now express it, but Q153 shaped that design, so answering it is a regression check and not evidence of generalisation. Source: `docs/LIMITATIONS.md` §8, §12.
- **Small absent set.** Test abstention rests on 3 absent questions and is indicative only. There are 13 on dev.
- **Small data overall.** 25 contracts, and 51 generated test questions; one question moves test correctness by 2 points. Negation and comparison are thin, and there are 3 dev portfolio questions. Source: `docs/LIMITATIONS.md` §9.

## 8. Run it

You need Python 3.12 or 3.13, [uv](https://docs.astral.sh/uv/) and Node 22 or later. An OpenAI key is needed to ask questions, not to browse contracts.

Prepare the data once. It is built from public CUAD and is not in git:

```bash
uv sync
bash scripts/fetch_cuad.sh
uv run python scripts/copy_contracts.py
uv run python scripts/ingest.py --set main
uv run python scripts/restore_register.py
```

Put `OPENAI_API_KEY=...` in `.env` (gitignored), then start the app on http://localhost:8000:

```bash
bash scripts/run_demo.sh
```

You can upload your own PDF contract (native text, up to 20 MB and 200 pages). It stays in `data/uploads`, and its clauses are sent to OpenAI when you ask about it. It is not added to the register or to portfolio questions. The app has no sign-in and answers only to localhost.

**API.** Swagger is at http://localhost:8000/docs. `"mode": "baseline"` gives the first answer only.

```bash
curl -s localhost:8000/ask -H "Content-Type: application/json" -d '{"question": "How is the liability limit measured in C014 versus C017?", "contract_ids": ["C014", "C017"]}'
```

**MCP.** The contract tools for Claude Desktop, an IDE or another agent, over stdio. No API key needed:

```bash
uv run python -m contract_intel.mcp_server
# from a client that starts it in another folder:
uv --directory /path/to/this/repo run python -m contract_intel.mcp_server
```

**Score the agent.** Dev only. It resumes where it stopped and stops before the spending limit. Run one paid process at a time, because reservations are not shared between processes:

```bash
uv run python scripts/agent_eval.py
```

**Time the answers.** Dev only, against the running app. Costs about $0.01 a question:

```bash
uv run python scripts/time_answers.py --only Q031,Q136
```

**Tests.** No network and no key: the agent runs against scripted models.

```bash
uv run pytest
cd web && npm test
```

**Docker.** `docker compose up -d` serves the same app, with `data/` and the Hugging Face cache mounted. CI builds the image and smoke-tests it.

## 9. Mapping to AWS (design only, not deployed)

| Component | Here | On AWS |
|-|-|-|
| LLM | OpenAI behind a provider interface (an Anthropic provider also exists) | A Bedrock provider behind the same interface, re-evaluated on dev before use; schema and validation unchanged |
| Vector + keyword search | Exact numpy search + rank_bm25 in process | OpenSearch (k-NN + BM25 in one engine) or Postgres with pgvector plus full-text search |
| Register and clause store | SQLite | RDS Postgres |
| API | FastAPI (uvicorn) | ECS on Fargate behind an ALB, same container image |
| Embeddings | Local bge-base, pinned | Same model in the container, or a SageMaker endpoint |
| Logs and metrics | JSON request logs | CloudWatch Logs and metrics (latency per node, abstention rate, cost) |
| Secrets | `.env` | AWS Secrets Manager, injected into the task |
| Documents | `data/contracts/` | S3, with ingestion triggered on upload |

## 10. What I'd do next

1. **A stricter verifier.** It catches only 1 of 8 flawed first answers. Benchmark it offline on the stored answers first, against a bar set in advance.
2. **New dev questions.** The current ones shaped the agent, so they can no longer confirm it.
3. **More portfolio questions.** Query plans were designed around one question shape, and there are only 3 dev questions.

## 11. Repo map

| Path | What is in it |
|-|-|
| `src/contract_intel/` | The system: `ingestion` (parser), `retrieval`, `generation`, `validation`, `agent` (verifier, researcher, tools, budget), `serving` (routing and answering), `documents` (uploads, pages, highlights), `api` (FastAPI), `mcp_server.py`, `providers`, `storage`, `evaluation` |
| `web/` | React and TypeScript app |
| `experiments/configs/` | One YAML per experiment rung (R0 to R4b, G0 to G0.3, A1 and A2, registers) |
| `evaluation/gold/` | Gold questions, the test freeze record and hash |
| `evaluation/results/` | Run outputs, including `final_v1/` (the one test run) |
| `reports/` | Written results: `FINAL_test_results.md`, ladder summaries, audits, grading |
| `docs/` | `PROJECT_WALKTHROUGH.md` (how and why, step by step), `LIMITATIONS.md` |
| `scripts/` | Ingest, eval, final-run, baseline-check and demo scripts |
| `tests/` | Unit (parser golden tests), integration (scripted models, no network) |
| `metrics/baseline.json` | Retrieval baseline that CI compares against |
| `CLAUDE.md` | Working summary and standing rules for this repo |

Raw contract PDFs, parses, indexes and the SQLite register are not in git (`data/` is ignored apart from `data/manifest.csv`). CI rebuilds the dev corpus from public CUAD with `scripts/fetch_cuad.sh`.

Further reading: [`docs/PROJECT_WALKTHROUGH.md`](docs/PROJECT_WALKTHROUGH.md), [`docs/LIMITATIONS.md`](docs/LIMITATIONS.md), [`reports/FINAL_test_results.md`](reports/FINAL_test_results.md).

Data: the contracts come from CUAD v1 (The Atticus Project), licensed CC BY 4.0. See [`NOTICE`](NOTICE).
