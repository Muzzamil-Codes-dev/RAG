# Contract Intelligence RAG (AJW-inspired)

Portfolio project for AJW Group's AI Engineering leads. Answers questions about a selected contract and cites the exact supporting clause, abstaining when evidence is insufficient. Full design review lives in a Claude Doc ("Contract Intelligence RAG: Technical Design Review"); this file is the working summary.

## Engineering principle

Baseline first, measure, analyse failures, add complexity only when evaluation shows it helps. Every component must justify itself on the dev set or it is removed.

## Priorities (never cut retrieval quality or evaluation to save time)

1. Retrieval quality  2. Exact clause grounding  3. Citation correctness  4. Safe abstention
Cut agents, UI and extra features first.

## Data

- ~25 contracts from CUAD (github.com/TheAtticusProject/cuad, data.zip). Native PDFs, no OCR.
- Contract types: supply, maintenance, service, outsourcing. CUAD probably has no lease category; verify, and drop leases if absent.
- Selection: mix clean and messy formatting; between them cover the 7 register fields; include a few where a field is genuinely absent; include some with redactions.
- 3 to 5 contracts get a short synthetic amendment changing a labelled term (notice period, term, liability cap).
- Hold out 5 contracts from parser tuning.

## Gold set (being labelled by hand, ~120 questions)

- Labelled against the PDF, not the parser: contract_id, page, verbatim quote, clause number as written. Clause IDs are mapped automatically after parsing.
- Split rule (two-way, enforced by scripts/validate_gold.py): test questions use only the five contracts marked `holdout=yes` in `data/manifest.csv`; dev questions use only non-holdout contracts. "Use" covers contract_ids, evidence and distractor_evidence. A question that mixes both kinds fits neither split and must be relabelled. Never move questions from dev contracts into test. A comparison test question must compare two holdout contracts. A portfolio test question must aggregate only holdout contracts in the register. Current split is 90 dev / 52 test (original target 80 / 40; 9 absent dev questions added 17 Oct 2026); if the test split is ever short, report how many more holdout questions are needed and never fill the gap with dev-contract questions. Never tune on test; test runs only for the final write-up.
- Test split frozen 15 Oct 2026 (evaluation/gold/TEST_FREEZE.md, SHA-256 of the test rows). Test rows change only with a dated entry there; every eval script takes `--final` and calls `guard_final`, which refuses to run on a hash mismatch.
- Categories: exact 20, paraphrase 20, numeric 15, no-answer 20 (half near-miss), multi-clause 12, clause-number 8, negation 8, comparison 8, portfolio 9.
- answer_type (required, enforced by the schema): `answered` (value stated and readable), `redacted` (value blacked out: gold evidence is the clause containing the redaction, the gold answer says it is redacted and cites it; requires `requires=redaction`), `absent` (genuinely missing: no_answer, null answer, no evidence). answered and redacted count for retrieval recall and citation scoring. Redacted questions are excluded from abstention metrics and threshold calibration; only `absent` questions are used for abstention accuracy and calibration. A no_answer question is redacted or absent, never answered. Portfolio questions carry one evidence row per aggregated contract; that evidence is their split scope.

## Architecture (V1)

Ingestion: PyMuPDF (not LangChain loaders) -> header/footer removal -> clause tree from numbering -> definitions table (rules) -> clause-type classification (LLM, fixed CUAD-aligned taxonomy, scored vs CUAD labels) -> contract register (7 fields: counterparty, effective date, expiry, renewal type, termination notice, liability cap, governing law; each with source clause, stated/derived flag, "unknown" allowed; manually reviewed).

Storage: SQLite. FAISS IndexFlatIP (exact). rank_bm25 with a contract-aware tokeniser (keeps 14.2, 30, £500,000, "thirty (30)").

Query: deterministic routing from the request (1 contract = single, 2 = comparison, 0 = portfolio). Contract IDs always come from the request, never an LLM. Single: filter -> dense + BM25 -> RRF -> cross-encoder rerank -> context (heading paths, definitions, amendment notes) -> generate -> validate -> decide. Portfolio answers come from SQL over the register, never top-k retrieval.

Retrieval unit != citation unit. Citations are always a real clause node.

## Answer schema

No model-reported confidence. Answer = status (answered | partially_answered | insufficient_evidence | conflicting_evidence), answer, claims[], each claim with citations {clause_id, quote}. clause_id is a runtime Literal of the evidence IDs. quote must be a verbatim substring of the clause.

## Validation order

schema -> every claim cited -> quote is substring (normalised) -> numbers/dates/amounts in answer appear in quotes -> status consistency -> LLM entailment judge (validated against human grades; not in the retained config: G0.3 tested a cited-evidence judge and it was not retained, see Generation status). One retry with feedback, then abstain and return the 3 closest clauses. No pre-generation retrieval-score threshold (R4 showed retrieval scores do not separate absent from answered); abstention is the generator's insufficient_evidence status plus validation failure, measured on dev answer_type=absent questions.

## Experiment ladder (one variable per rung, run within-contract AND corpus-wide)

R0 fixed 500/100 + dense | R1 clause-aware + dense | R2 BM25 only | R3 hybrid RRF k=60 | R3b weighted score fusion | R4 + cross-encoder top 20 | R4b rerank every clause in the contract | R5 alternative embedding. Then G0 top-5 clauses, G1 parent context, G2 definition expansion.
Chunking comparison (fixed, recursive, clause-aware, semantic): same parser text, clause-level hit mapping (>=50% gold span or full quote), equal token budget, citation resolvability, log chunks over the embedding token limit.
Current baseline: R3b (R1 clause-aware units, dense + BM25 with weighted min-max fusion 0.5/0.5, untuned; metrics/baseline.json, 17 Oct 2026), retained under the refined rule: corpus-wide Recall@5 vs R1 net +8, p = 0.021, within net +1, no redacted loss. R3b vs R3 (RRF k=60) is not significant; RRF is a defensible equivalent. See reports/R2_R3_summary.md. Previous baseline: R1 (clause-aware units + dense, 16 Oct 2026). R0 recall@5 within 0.747 -> R1 0.926 (net +15, p<0.001), recall within 1,500 tokens 0.654 -> 0.938. Rejected: R1b recursive (indistinguishable from fixed); R1c semantic, because 123 of 286 chunks exceeded the 512-token embedding limit, which inflated R@5 (0.926) while budget-matched recall was 0.506. When chunk sizes differ, judge on recall within the token budget, not R@5. R0q (query normalisation on R0) stayed inside the noise band. See reports/R0_summary.md, reports/R1_summary.md.
Retrieval v1 FROZEN (17 Oct 2026): R3b (R1 clause-aware units; dense bge-base-en-v1.5 + BM25 contract-aware tokeniser, min-max fusion 0.5/0.5, top 100 candidates each; no reranker; no query normalisation), config experiments/configs/R3b.yaml, results evaluation/results/R3b_dev, metrics/baseline.json (retrieval_v1). Generation (G0 onwards) uses it unchanged. R3bq (R3b + normalisation that also strips request contract IDs) was not retained: within R@5 0.938 -> 0.975, 3 wins 0 losses but p = 0.25, CI [0, +0.086]; the alternative criterion (significant within R@1 or MRR gain with no R@5 or redacted loss) also failed (R@1 net +3, p = 0.45; MRR net +4, p = 0.42).
Reranking not retained (Ras, 17 Oct 2026): R4 (bge-reranker-base over the top 20) and R4b (every unit in the contract) failed the retention rule (within R@5 net +2 and +1, not significant; one redacted loss each), and their 11-16 s per-query CPU latency (p50) is not justified. Retrieval scores cannot separate absent from answered questions (best: R4 top-1 minus top-2 margin, AUC 0.75 on 13 dev absent questions), so abstention is decided at generation time, not by a retrieval threshold. The MiniLM reranker comparison is dropped. See reports/R4_summary.md.
Each rung is a YAML config in experiments/configs; every run records git SHA, config hash and index version.

## Generation status

Retained generation config: G0.2 (experiments/configs/G0.2.yaml; reports/G0_summary.md).
- Generator: gpt-4.1-2025-04-14, temperature 0, seed 20261017, strict schema with a runtime clause_id enum; prompt g0_v2.
- Retrieval: retrieval v1 (R3b) on parser 2.1.0, top 5 units per contract.
- Validation:
  - numbers check that ignores clause references and contract IDs;
  - absence only via status (insufficient_evidence, or partially_answered with the contract in missing_information for comparisons), with cited redaction statements exempt;
  - one retry, then abstain.
- Grader: pinned gpt-5.5-2026-04-23.
- Dev results (16-17 Oct 2026):
  - absent abstention 13/13;
  - correctness 77/6/7 of 90, using Ras's grades for the 47 hand-graded questions and the grader for the rest;
  - blind agreement with the grader: round 1 30/30.

Not retained:
- G0.3, an entailment judge on cited evidence (17 Oct 2026). It failed the pre-set offline bar: it blocked Q015 but not Q010 or Q143. Because it sees only cited clauses, it cannot catch answers drawn from a related non-gold clause. Its code is kept, disabled by default (`enabled: false`).
- G0.2a: not run, because the redaction exemption changed 0 stored validations.
- Retry feedback naming the clause that contains a failed quote: below threshold (1 question).

Known bad answers (dev, G0.2):
- Q010, Q107 (G0.1), Q143: supported but wrong source, docs/LIMITATIONS.md section 11. Q010 and Q107 are citation selection with the gold clause retrieved; Q143 is a retrieval miss.
- Q009, Q015: one comparison side not retrieved; now partially_answered.
- Q053, Q098, Q127: retrieval misses, abstained.
- Q063: redacted value, quote attached to the neighbouring clause, then abstained on retry (docs/LIMITATIONS.md section 10).
- Q128: correct first attempt rejected because of a number from the question; the retry abstained (run-to-run).

Next steps:
1. Generation baseline frozen at G0.2 (done).
2. Contract register: 7 fields for the 20 dev contracts, LLM extraction with verbatim quotes, stored in SQLite, manually spot-checked; no hold-out register yet. Dev portfolio questions drafted for approval.
3. Portfolio route: SQL over the register.
4. Possible later: an absence-only judge (caught Q009 and Q015 with 0 false blocks), or a judge given all evidence units, each benchmarked offline first.

## Metrics

Retrieval: Recall@5 (primary), MRR, Recall@1, full recall@5 for multi-clause, corpus-wide Recall@10.
Generation: answer correctness, citation precision/recall, quote validity, unsupported claim rate, abstention precision/recall, schema success, risk-coverage curve.
Retention rule: keep a component only if paired wins minus losses on dev exceed the noise band and abstention on answer_type=absent questions does not regress.
Refined after the R2/R3 results (Ras, 17 Oct 2026): keep a change if within-contract OR corpus-wide Recall@5 improves beyond the noise band (paired bootstrap 95% CI of the difference excludes 0 and exact McNemar p < 0.05), with no net loss in the other scope and no net loss on redacted units. Why: the corpus-wide path serves queries with no selected contract and portfolio-style search, so a significant corpus-wide gain counts even when within-contract Recall@5 is near ceiling. Recorded as a post-hoc refinement: it was decided after seeing R2/R3, which is why R3b was retained under it.

## Models

Embeddings: local BGE (bge-base-en-v1.5 or current equivalent) primary; one API model as a comparator. Reranker: bge-reranker-base or v2-m3; ms-marco-MiniLM as a second comparison. LLM: API model behind a provider interface (swappable to Bedrock). Temperature 0, pinned versions in evals.

## LangChain / LangGraph

LangChain only for model wrappers + structured output, embedding interface, RecursiveCharacterTextSplitter and SemanticChunker baselines. Own RRF, BM25, FAISS handling and the parser. No LangSmith by default.
LangGraph only for routing + comparison fan-out + the single retry loop. Nodes are thin; logic lives in plain tested modules.

## Repo layout

src/contract_intel/{domain,ingestion,storage,retrieval,generation,validation,providers,graph,api}, experiments/configs, evaluation/{gold,results}, metrics/baseline.json, tests/{unit,integration,fixtures}, scripts/, data/ (gitignored except fixtures).

## Logging

Log IDs, ranks, scores, versions, tokens, latency per node, validation results, outcome. Never log clause text, prompts, full outputs or raw questions in the main stream.

## CI

Every PR: ruff, mypy (core), unit tests (parser golden tests), integration test (mocked LLM), full retrieval eval vs committed baseline (delta threshold), generation smoke on ~15 questions when generation code changes, Docker build + /health. Nightly: full generation eval. Test split never runs in CI.

## Not in V1

Summaries, risk analysis, obligations register, agents, query rewriting, fine-tuning, OCR, multi-turn, auth (designed for only), custom UI, Kubernetes, Terraform.
Query rewriting means generating a new query (LLM or paraphrase). Deterministic query normalisation is allowed: for within-contract search, removing the selected contract's own ID, title and party names, taken only from manifest/register data (approved by Ras for R0q, 16 Oct 2026).

## Working style

Ras attempts parts of the code himself when learning; when he asks to write something, explain the reasoning behind corrections rather than replacing his code. Direct feedback, no softening. No em dashes in prose.
