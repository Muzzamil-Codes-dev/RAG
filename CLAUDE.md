# Contract Intelligence RAG

Answers questions about a selected contract and cites the exact supporting clause, abstaining when evidence is insufficient. Full design review lives in a Claude Doc ("Contract Intelligence RAG: Technical Design Review"). The learning walkthrough is docs/PROJECT_WALKTHROUGH.md. This file is the working summary and the standing rules. A fresh session must be able to continue from this file and the repo alone.

## Engineering principle

Baseline first, measure, analyse failures, add complexity only when evaluation shows it helps. Every component must justify itself on the dev set or it is removed. One variable per experiment.

## Priorities (never cut retrieval quality or evaluation to save time)

1. Retrieval quality  2. Exact clause grounding  3. Citation correctness  4. Safe abstention
V1 is finished and frozen. V2 (22 Dec 2026) adds an agent and a web app on top of it: see "V2".

## Hard rules (never break)

- Never tune on, inspect, or print results for the test split or the 5 hold-out contracts. Test runs once, at the end, with `--final`. DONE 18 Oct 2026 (see Final test results): the test split is spent. Never re-run it, and never change the system in response to test results; any later change is evaluated on dev only and reported as post-final.
- Never paste or log API keys. Keys live in `.env` (gitignored) or cloud secrets. Never commit `.env`.
- Gold-set changes need Ras's approval. Agent-drafted questions come from an isolated subagent that has not seen system outputs, are tagged `agent_drafted`, and are blind-audited.
- Contract IDs come from the request, never from an LLM.
- Every run records git SHA (clean tree), config hash, index version, parser version. Dirty or racing runs are discarded.
- Long runs launch as detached processes that survive session restarts, writing a status file.
- No em dashes in prose. Direct feedback, no softening. When Ras writes code himself (he attempts parts of the code when learning), explain the reasoning behind corrections rather than replacing his code.

## Data

- 25 contracts from CUAD v1 (github.com/TheAtticusProject/cuad, data.zip; CC BY 4.0). Native PDFs, no OCR. CUAD has no lease category (checked in scripts/build_manifest.py), so leases were dropped.
- Types: supply, maintenance, service, outsourcing. Selection: mix of clean and messy formatting; between them the contracts cover the 7 register fields; a few have a field genuinely absent; some are redacted.
- Hold-outs (never used for parser tuning, only test questions): C007, C011, C015, C022, C024. The other 20 are dev contracts.
- Manifest: data/manifest.csv. PDFs in data/contracts/ named by contract_id.
- Synthetic amendments (3 to 5 contracts, each changing a labelled term: notice period, term or liability cap): originally planned, not built, now descoped (see Descoped).

## Parser (current version 2.1.0, all 25 contracts)

PyMuPDF (not LangChain loaders) -> header/footer removal -> clause tree from numbering -> definitions table (rules). Clause IDs look like `C019:9.1` or `C019:p0003` (unnumbered paragraph). Golden tests in tests/unit (test_golden_*.py; C014 added for 2.1.0). Known accepted issues are listed in reports/parser_issues_from_gold.md and docs/LIMITATIONS.md. 2.1.0 (16 Oct 2026) reads "N.0" section numbers as top-level N (C014 Exhibit A); among dev contracts only C014 changed and only Q143's gold clause moved (ExhibitA/4.2 -> ExhibitA/6.0). Hold-outs were re-parsed blind with 2.1.0 (no output inspected; dated entry in TEST_FREEZE.md).

## Gold set

- evaluation/gold/questions.csv: 145 questions, 93 dev / 52 test (original target 80 / 40; 9 absent dev questions added 17 Oct 2026; 3 dev portfolio questions Q153 to Q155 added 18 Oct 2026). Labelled against the PDF, not the parser: contract_id, page, verbatim quote, clause number as written. scripts/map_gold.py maps quotes to clause IDs after each parse (data/gold/clause_map.jsonl).
- Two-way split rule (enforced in scripts/validate_gold.py): test questions use only the five `holdout=yes` contracts; dev questions use only non-hold-out contracts. "Use" covers contract_ids, evidence and distractor_evidence. A question that mixes both kinds fits neither split and must be relabelled. Never move questions from dev contracts into test. A comparison test question must compare two hold-out contracts. A portfolio test question must aggregate only hold-out contracts in the register. Portfolio questions carry one evidence row per aggregated contract; that evidence is their split scope. If the test split is ever short, report how many more hold-out questions are needed and never fill the gap with dev-contract questions.
- answer_type (required, enforced by the schema):
  - `answered`: value stated and readable.
  - `redacted`: value blacked out. Gold evidence is the clause containing the redaction; the gold answer says it is redacted and cites it; requires `requires=redaction`. Correct behaviour: cite it and say redacted.
  - `absent`: genuinely missing (no_answer, null answer, no evidence). Correct behaviour is abstention.
  - answered and redacted count for retrieval recall and citation scoring. Redacted questions are excluded from abstention metrics and threshold calibration; only `absent` questions are used for abstention accuracy and calibration. A no_answer question is redacted or absent, never answered.
- Optional `distractor_evidence` marks near-miss trap clauses.
- Original category targets: exact 20, paraphrase 20, numeric 15, no-answer 20 (half near-miss), multi-clause 12, clause-number 8, negation 8, comparison 8, portfolio 9.
- Test split frozen 15 Oct 2026: evaluation/gold/TEST_FREEZE.md, SHA-256 `537b3547d398257008a46b430e46fc052bef7be3819b7c48aec153fbe977fd53`. Test rows change only with a dated entry there (one amendment so far, 16 Oct 2026, parser 2.0.0 -> 2.1.0, no row change). Check with `uv run python scripts/test_freeze.py --check`. Every eval script must call `add_final_flag` and `guard_final` (src/contract_intel/evaluation/freeze.py), which refuses to run on a hash mismatch; a unit test enforces this.
- Known gaps (docs/LIMITATIONS.md §9): only 3 dev portfolio questions (Q153 governing law, Q154 automatic renewal, Q155 no liability cap; agent_drafted, approved 18 Oct 2026), thin negation and comparison, test abstention rests on 3 absent questions (indicative only).

## Architecture (V1 design and status)

- Ingestion: PyMuPDF -> header/footer removal -> clause tree -> definitions table (built). Clause-type classification (LLM, fixed CUAD-aligned taxonomy, scored vs CUAD labels): designed, not built; descoped. Contract register: dev built (see Contract register).
- Storage: SQLite (data/contract_intel.sqlite, includes table contract_register). FAISS IndexFlatIP (exact). rank_bm25 with a contract-aware tokeniser.
- Query: deterministic routing from the request (1 contract = single, 2 = comparison, 0 = portfolio). Original single-contract design: filter -> dense + BM25 -> RRF -> cross-encoder rerank -> context (heading paths, definitions, amendment notes) -> generate -> validate -> decide. As built (V1): filter -> dense + BM25 -> weighted min-max fusion (no reranker) -> top-5 units with heading paths -> generate -> validate -> decide; definitions in context (G2) and amendment notes are descoped.
- Retrieval unit != citation unit. Citations are always a real clause node.

## Retrieval v1 (frozen 17 Oct 2026): R3b

- Units: clause-aware, one unit per clause node, heading-path prefix, merge units under 40 tokens, split over 500 tokens.
- Dense: BAAI/bge-base-en-v1.5 (pinned snapshot), BGE query prefix, FAISS IndexFlatIP (exact).
- Sparse: rank_bm25 with a contract-aware tokeniser (keeps 14.2, 30, £500,000, "thirty (30)").
- Fusion: weighted min-max, 0.5 dense / 0.5 BM25, top 100 candidates each. No reranker, no query normalisation. Config: experiments/configs/R3b.yaml. Results: evaluation/results/R3b_dev. Baseline: metrics/baseline.json (retrieval_v1).
- Dev results (parser 2.0.0, R3b_dev): within-contract R@5 0.938, MRR 0.828, R@1 0.722; corpus-wide R@5 0.863, R@10 0.890.
- On parser 2.1.0 (R3b_dev_p210, what generation from G0.2 uses): within R@5 0.926, MRR 0.823; corpus R@5 0.849, R@10 0.877. Only Q143 changed (gold rank 2 -> 16, now a genuine retrieval miss).
- No reranker (R4/R4b not retained). Fused scores do not separate absent from answered questions (best: R4 top-1 minus top-2 margin, AUC 0.75 on 13 dev absent questions), so abstention is decided at generation time, not by a retrieval threshold. The MiniLM reranker comparison is dropped.

## Experiment ladder: results

Each rung is a YAML config in experiments/configs, run within-contract AND corpus-wide; every run records git SHA, config hash and index version.

| Rung | Change | Within R@5 | Verdict |
|-|-|-|-|
| R0 | fixed 500/100 + dense | 0.747 | baseline |
| R0q / R1q | query normalisation | 0.784 / 0.926 | not retained (noise) |
| R1 | clause-aware units | 0.926 | retained (net +15 vs R0, p<0.001; R@1500 0.654 -> 0.938) |
| R1b | recursive splitter | 0.802 | not retained (indistinguishable from fixed) |
| R1c | semantic chunker | 0.926 | rejected: 123 of 286 chunks over the 512-token limit inflated R@5; R@1500 0.506 |
| R2 | BM25 only | 0.889 | not retained |
| R3 | hybrid RRF k=60 | 0.926 | not retained under old rule |
| R3b | weighted min-max fusion | 0.938 | retained (corpus R@5 vs R1 net +8, p=0.021; within net +1; no redacted loss). R3b vs R3 not significant: RRF is a defensible equivalent |
| R3bq | R3b + normalisation that also strips request contract IDs | 0.975 | not retained (3 wins 0 losses, p=0.25, CI [0, +0.086]; R@1 net +3 p=0.45, MRR net +4 p=0.42) |
| R4 | + cross-encoder top 20 | 0.963 | not retained (net +2, not significant, one redacted loss, 11-16 s CPU per query p50) |
| R4b | rerank every unit | 0.951 | not retained (net +1, one redacted loss) |
| R5 | alternative embedding | | not run (descoped) |

Generation rungs (G0, G0.1, G0.2, G0.3) are under Generation. G1 parent context and G2 definition expansion are descoped.

Reports: reports/{R0,R1,R2_R3,R4,G0}_summary.md, reports/register_summary.md. Failure labels: reports/failures/.

## Retention rule (refined)

- Original rule: keep a component only if paired wins minus losses on dev exceed the noise band and abstention on answer_type=absent questions does not regress.
- Refined after the R2/R3 results (Ras, 17 Oct 2026): keep a change if within-contract OR corpus-wide Recall@5 improves beyond the noise band (paired bootstrap 95% CI excludes 0 AND exact McNemar p < 0.05), with no net loss in the other scope and no net loss on redacted units. Why: the corpus-wide path serves queries with no selected contract and portfolio-style search, so a significant corpus-wide gain counts even when within-contract Recall@5 is near ceiling. Recorded as a post-hoc refinement: it was decided after seeing R2/R3, which is why R3b was retained under it.
- When chunk sizes differ, judge on recall within a fixed token budget (R@1500), not Recall@5, and always report chunks over the embedding token limit.
- Generation run-to-run noise is about 2 questions per 90; compare generation changes per question over two runs.

## Generation (retained: G0.2)

- Provider interface (src/contract_intel/providers). OpenAI `gpt-4.1-2025-04-14`, temperature 0, seed 20261017, strict JSON schema. Anthropic provider kept for the Bedrock path (experiments/configs/G0_anthropic.yaml).
- Prompt: src/contract_intel/generation/prompts/g0_v2.md (v1 plus the absence rule and comparison rule).
- Evidence: top-5 R3b units per contract (parser 2.1.0), labelled E1..E5 with clause IDs; comparisons get 5 per contract, grouped by contract.
- Answer schema: status (answered | partially_answered | insufficient_evidence | conflicting_evidence), answer, claims[], each with citations {clause_id, quote}. clause_id is a runtime enum of the evidence IDs. No model-reported confidence.
- Validation order: schema -> every claim cited -> quote is a normalised verbatim substring of the cited clause -> numbers/dates/amounts in the answer appear in a cited quote (clause references and contract IDs exempt) -> status consistency -> absence rule (a claim that something is not stated must use insufficient_evidence; for comparisons, partially_answered with that contract named in missing_information; cited statements that a value is redacted are exempt).
- One retry with the failure list, then abstain and return the 3 closest clauses. No pre-generation retrieval-score threshold; abstention is the generator's insufficient_evidence status plus validation failure, measured on dev answer_type=absent questions.
- Not retained or not run:
  - G0.3 entailment judge (gpt-5.4-2026-03-05): NOT retained. Failed the pre-set offline bar (blocked Q015 and Q009, missed Q010, Q143, Q107; 0 false blocks). Code kept, disabled (enabled: false in G0.3.yaml). See reports/G0_summary.md and LIMITATIONS §11.
  - G0.2a (redaction exemption in the absence check): not run, because the exemption changed 0 of 190 stored G0.2 validations. The exemption itself is in the code.
  - Retry feedback naming the clause that contains a failed quote: not built; the pattern occurs on 1 question in G0.2 (Q063), below the threshold of 3 (LIMITATIONS §10).

## Grading

- LLM grader pinned: `gpt-5.5-2026-04-23` (different model from the generator).
- Validated against 47 human grades (see Human grading). Earlier samples are `.SUPERSEDED`.
- Grading rule: a real quote from the wrong clause is incorrect; an omitted qualifier or carve-out in the gold answer is partial; a false claim of absence is incorrect; abstaining on an answerable question is incorrect, on a redacted question partial.

## Generation results (dev)

- G0: numbers-check bug threw away correct answers (abstention precision 0.458, 13 false abstentions; 9 of 10 validation abstentions were the bug).
- G0.1 (bug fixed): abstention precision 0.733, false abstentions 4, citation recall 0.846, 12 questions improved, 0 worse.
- G0.2 (absence rule): 13/13 absent questions abstained in both runs (was 11/13); redacted handled 13/15 (run 1) and 14/15 (run 2): Q063 abstained in both runs, and Q060 in run 1 answered "[***] days" without saying redacted. Retained.
- Open dangerous failures ("supported but wrong-source", LIMITATIONS §11): Q143 is a retrieval failure (gold clause never retrieved); Q010 and Q107 are citation-selection failures (gold clause retrieved at ranks 2 and 3, generator cited a neighbouring clause). An entailment judge that sees only cited evidence cannot catch either. Q063 (quote attached to wrong clause, LIMITATIONS §10).
- Cost: $8.06 across recorded runs (G0 to G0.2 runs and grading, G0.1 re-grades, G0.3 offline judge, dev and hold-out registers, graph live parity $0.56 plus portfolio $0.004, final test run $0.565), plus $1.06 for the discarded dirty register run. Generation is about $0.006 per question.

## Final test results (18 Oct 2026; report reports/FINAL_test_results.md)

- One `--final` run, clean tree at e7cd0eb, freeze hash matched, exit 0. Outputs: evaluation/results/final_v1/. Index parser-2.1.0-f1467bf4..., R3b config hash 9fc4369c..., G0.2 config hash b78195ea....
- Retrieval (test vs dev p210): within R@5 0.935 vs 0.926, MRR 0.903 vs 0.823, R@1 0.830 vs 0.722; corpus R@5 0.963 vs 0.849, R@10 0.978 vs 0.877 (test corpus is 5 contracts, not comparable). Within misses: Q017, Q092 (rank 8), Q096 (rank 9).
- Generation (51 questions, grader only): 45 / 2 / 4 = 88.2% (CI 0.77 to 0.95) vs dev grader-only 77 / 5 / 8 = 85.6%. answered 39/2/3, redacted 4/0/0 (handled 4/4), absent 2/0/1. Citation precision 1.000, recall 0.931, quote validity 0.983, retry 3.9%.
- Abstention on 3 absent questions (indicative only): precision 0.40, recall 0.67; 3 false abstentions (Q017, Q092, Q096, all retrieval misses), 1 missed abstention (Q125: the retry answered with a formula from C011:2.3, the only dangerous test failure). Partials: Q121 (preamble clause at rank 6), Q123 (omitted carve-outs).
- Portfolio Q134: 0/5. Template refusal (governing_law/list with fits=false), the same as dev Q153 (LIMITATIONS §12).
- Cost $0.565, mean latency 1,376 ms (p50 1,110, p95 2,578).
- Caveats: small n with overlapping CIs; 3 absent questions; grader validated on dev only; no test answer hand-graded.

## Metrics

Retrieval: Recall@5 (primary), MRR, Recall@1, full recall@5 for multi-clause, corpus-wide Recall@10, R@1500 token budget, citation resolvability.
Generation: answer correctness, citation precision/recall, quote validity, unsupported claim rate, abstention precision/recall on absent questions, schema success, retry rate, cost, latency, risk-coverage curve. gold_in_evidence counts a gold clause only when its own text (or, for a split clause, every gold quote span) is inside a unit of its own contract.

## Models

- Embeddings: local bge-base-en-v1.5 (pinned). An API embedding comparator was planned (R5) and is descoped.
- Reranker: bge-reranker-base tested (R4/R4b), not retained; ms-marco-MiniLM comparison dropped.
- LLMs behind the provider interface (swappable to Bedrock): generator gpt-4.1-2025-04-14; grader gpt-5.5-2026-04-23; entailment judge gpt-5.4-2026-03-05 (G0.3, disabled). Temperature 0 where supported, pinned dated snapshots in evals.

## V2: adaptive agent (22 Dec 2026)

Design: docs/superpowers/specs/2026-12-22-agentic-rag-design.md. Where this section and an older one disagree (LangGraph, Streamlit, FAISS), this one is right.

- G0.2 is unchanged and answers first (`serving/answering.py`, `baseline`). Replay parity is still 90/90: run `uv run python evaluation/baseline_parity.py replay` after touching retrieval, generation or serving (CI runs it too, and it exits 1 on a mismatch).
- `agent/verifier.py` sees all evidence units. `agent/researcher.py` is the OpenAI Agents SDK agent. `agent/adaptive.py` holds the rules for which answer is shown. `agent/toolbox.py` holds the tools with no framework in them; the agent and `mcp_server.py` both wrap it.
- Contract scope is enforced in the toolbox, not in a prompt. Keep it that way.
- Every paid call goes through `agent/budget.py`. The limit is in experiments/configs/A2.yaml and the ledger is data/spend.jsonl. Do not add a paid call that skips it. Reservations are per process, so run one paid process at a time.
- Production code never imports `evaluation` (tests/unit/test_architecture.py). Shared text matching lives in `domain/text.py`. Provider failures are `ProviderError`; only `researcher.py`, the OpenAI adapter, catches OpenAI types.
- Held for a measured A3, because they change the scored system: evidence units found by one search share a label in the verifier prompt (`toolbox.py`), and agent cost estimates leave out the tool schemas (about $0.002 a turn).
- Scored on dev. A1: 79 vs 77 (reports/A1_summary.md). A2, the current config, 81 vs 77 in two identical runs, 4 gained, 0 lost, p = 0.125 (reports/A2_summary.md). Still below the retention rule, and optimistic because A2 was designed from A1 failures. The verifier is the weak part (1 of 8 flawed answers caught).
- Early answer (reports/speed_summary.md): `/ask/stream` sends `first_answer` before the verifier runs, and the page takes it back if the verifier objects. The user approved showing it. A researched answer is still never shown before it passes. Final answers are unchanged, so A2 stands.
- Answer cache (`serving/answer_cache.py`, data/answer_cache.sqlite): API only, exact repeats only, settled results only. The key covers versions, prompt texts, contract text and the register; anything new that can change an answer must be in it. Off when the tree is dirty at server start. Evaluation and `QuestionAnswerer` never see it.
- PDF to Word summary (`summary/`, `api/summaries.py`, experiments/configs/S1.yaml): one call over the whole text, never an agent, any text PDF. A point needs a quote found in the PDF; the page comes from the match, not the model. Estimate first (free), spend after a yes, refuse above $0.25. The PDF is not kept. Summary quality is not measured.
- `scripts/time_answers.py` times real answers from a running server (dev only, paid).
- `scripts/agent_eval.py` runs the comparison (dev only, resumable). Commit first: it refuses a dirty tree.
- Removed: LangGraph, Streamlit, FAISS (it crashed with torch on macOS; numpy gives identical rankings).
- web/ is the React app, served by the API from web/dist. Uploads get IDs U001 onwards, their own index, and never enter the evaluated corpus, the register or tracing.

## LangChain / LangGraph (V1)

LangChain only for model wrappers, structured output, embedding interface, and the RecursiveCharacterTextSplitter and SemanticChunker baselines. Own RRF, BM25, FAISS handling and the parser. No LangSmith by default.
LangGraph only for routing, comparison fan-out and the single retry loop. Nodes are thin; logic lives in plain tested modules.

## Serving layer (V1, built 18 Oct 2026; report reports/serving_parity.md)

- Routing is deterministic from the request: 1 contract = single, 2 = comparison, 0 = portfolio. More than 2, or a repeated ID, gets a 422. Never an LLM. Retrieval unit != citation unit; citations are always a real clause node.
- LangGraph (src/contract_intel/graph, langgraph==1.2.16): route -> contract_answer | portfolio. Nodes are thin.
  - single and comparison: generation.evidence.build_evidence (shared with scripts/generation_eval.py) then generation.pipeline.answer_question, exactly G0.2. Comparison is one call over evidence grouped by contract, not a fan-out.
  - The retry loop stays inside answer_question rather than graph edges, so the served path is the evaluated one. This is a deliberate deviation from "LangGraph for the retry loop".
  - portfolio: generator maps the question to a {fits, field, operator, value} template (strict enums: equals, contains, is_none, is_unknown, list; prompt portfolio_v1.md). SQL runs over contract_register (split dev). Contract IDs never come from the LLM. No fitting template -> insufficient_evidence. The G0.3 judge stays off.
- FastAPI (src/contract_intel/api): POST /ask, GET /health; services loaded once at start-up.
  - The server loads only the 20 dev contracts: BM25 statistics depend on the loaded corpus, and hold-outs stay untouched. Unknown IDs, including hold-outs, get a 422.
  - Degraded start (no data or no key): /health still 200 with status degraded; /ask returns 503.
  - Every response carries versions (git SHA, config hash, index version, parser version, model IDs).
  - Display-only fields (no effect on answers; replay parity still 90/90): clause_headings (heading path for every evidence, cited, closest and register clause). closest_clauses is also filled when the generator itself returns insufficient_evidence (top 3 evidence clauses, the same rule as validation abstention).
  - A portfolio request with no fitting template logs the rejected template (fits, field, operator, value) in the JSON record and returns it as portfolio.rejected_template.
- Demo UI (frontend/, Streamlit 1.66.0 in the optional uv group "demo"): talks to the API over HTTP only and imports nothing from contract_intel. It lists only the 20 dev contracts, and its example questions come from dev gold (frontend/examples.json, generated once). Run it with `uv sync --group demo` and then scripts/run_demo.ps1 or run_demo.sh (uvicorn :8000, streamlit :8501 bound to localhost). Pure helpers are in frontend/helpers.py (tests/unit/test_frontend_helpers.py); the UI itself has no tests. Smoke-tested 18 Oct 2026 with one request per mode plus an abstention (Q138, Q014, Q154, Q144).
- Logging: one JSON record per request (src/contract_intel/api/request_log.py). It holds IDs, ranks, scores, failure categories, retry, outcome, tokens, cost, per-node latency and versions. No question, clause text, prompts or outputs.
- Parity with G0.2:
  - Replay of all stored G0.2_dev model outputs: 90/90 exact.
  - Live run (temperature 0, seed): evidence identical 90/90. Graph vs G0.2_dev differs on status 2, answer 15 and citations 8, against G0.2's own run-to-run spread of 2, 19 and 8. 71/90 identical on all three fields.
- Portfolio route live: Q154 and Q155 precision and recall 1.0. Q153 returned insufficient_evidence. Diagnosed as cause (a), a template mapping error induced by portfolio_v1's "more than one condition" rule: the model chose governing_law/list but set fits=false. Not fixed, because the only fix is a prompt rule written for Q153's shape and checkable only on Q153. Known limitation, LIMITATIONS §12.

## Repo layout

src/contract_intel/{domain,ingestion,storage,retrieval,generation,validation,providers,evaluation,agent,serving,documents,summary,accounts,api}, web/, experiments/configs, evaluation/{gold,results}, metrics/baseline.json, reports/, docs/LIMITATIONS.md, tests/{unit,integration,fixtures}, scripts/, data/ (gitignored except manifest and fixtures).

## Accounts and access

accounts/ holds the rules and knows nothing about HTTP. api/gate.py closes every path that is not on its public list, and api/auth.py has the sign-in routes. A new route is private by itself: do not add it to the public list without a reason, and use `may_see` for anything that can be an upload. Never log an address, password, code, ticket or session. Tests sign in with tests/accounts_fakes.py. Decisions and known gaps: docs/SECURITY.md.

## Logging

Log IDs, ranks, scores, versions, tokens, latency per node, validation results, outcome. Never log clause text, prompts, full outputs or raw questions in the main stream.

## CI and Docker (built 18 Oct 2026)

.github/workflows/ci.yml, on every PR and push: lint-types (ruff, mypy core), tests (unit plus mocked integration), retrieval-eval (dev R3b vs metrics/baseline.json via scripts/check_baseline.py, at most 1 scored unit lost per scope; the baseline was refreshed to R3b_dev_p210), and docker (image build plus a /health smoke test). Test split never runs in CI. Remote: https://github.com/Muzzamil-Codes-dev/RAG (branch main). First run, 18 Oct 2026, green on all four jobs (https://github.com/Muzzamil-Codes-dev/RAG/actions/runs/39156626168): 495 unit and 19 integration tests; retrieval-eval rebuilt the dev corpus from public CUAD and matched metrics/baseline.json exactly (all deltas 0, 13.5 min); the Docker image built and the container answered /health as degraded (no data volume, no key), which is all that smoke test covers.
Dockerfile (slim, uv, non-root, offline; data/ and the HF cache are mounted) plus docker-compose.yml. The image build is verified in CI only; it has not been built or run with real data locally (disk C: was full, Docker is not used locally). A container run against mounted data/ is untested. Originally also planned, now descoped: generation smoke on about 15 questions when generation code changes, and a nightly full generation eval.

## Human grading (done)

- 47 dev questions hand-graded in two rounds (reports/G0.2_human_grading.csv, reports/G0.2_human_grading_round2.csv).
- Agreement with the pinned grader:
  - Round 1 (30 random questions, graded blind): 30/30.
  - Round 2 (17 questions, 12 chosen as grader non-correct or wrong-clause cases, so not random): blind 0.53 / kappa 0.23; after Ras corrected factual slips (Q010, Q143, Q015) 0.65 / 0.44, made after the grader's reasons had been shown; final 0.98 / 0.95 after adopting the grader's partial standard, which is adjudicated and partly circular. Cite the independent figures: round 1 30/30, round 2 blind 0.53 (0.65 after factual corrections).
- Grader is never more lenient than the human on the 47 rows and is one step stricter on omitted qualifiers. It agreed with Ras on all 6 wrong-clause rows in the sample, but on re-grading G0.1 it marked Q107 (real quote, wrong clause) correct, so it can miss wrong-clause answers. Treated as validated and conservative, with that caveat.
- G0.2_dev correctness: 77 correct / 6 partial / 7 incorrect of 90 (85.6%), Ras's grades for the 47 hand-graded rows and the grader for the rest. answered 50/5/7, redacted 14/1/0, absent 13/0/0.
- Known bad answers (dev, G0.2 unless noted):
  - Q010, Q143 (wrong value, non-gold clause), Q107 (G0.1, wrong clause): supported but wrong source.
  - Q015 (false claim of absence), Q009 (C025 side missing): one comparison side not retrieved; now partially_answered.
  - Q014, Q043, Q135, Q142: omitted qualifiers, partial.
  - Q053, Q098, Q127: retrieval misses, abstained (false abstentions).
  - Q063: redacted value, quote attached to the neighbouring clause, then abstained on retry.
  - Q128: correct first attempt rejected because of a number taken from the question; the retry abstained (run 1 only).

## Contract register (dev built and scored; hold-out built blind)

- 20 dev contracts, 140 rows in SQLite table contract_register, gpt-4.1 temperature 0, $0.97, clean-tree run (a dirty first run was discarded). Report: reports/register_summary.md.
- Each field: value | "unknown" | "none" (contract has no such term; allowed for renewal type, termination notice, liability cap), source clause_id, stated/derived, verbatim quote (substring-checked). 110 stated, 25 derived, 5 unknown, 15 none. Counterparty records both contracting parties.
- Known gap: the quote need only appear in its clause, not support the whole value (C002 counterparty names both parties, quote covers one).
- Spot-check: reports/register_spotcheck.csv, 10/10 correct (Ras, 18 Oct 2026). Portfolio questions: drafts evaluation/gold/drafts/portfolio_dev_drafts.json approved and added as Q153 (PD1 governing law), Q154 (PD2 auto-renewal), Q155 (PD3 no liability cap), 18 Oct 2026. Ras's decisions: C008 renews automatically; C002 no monetary cap; C018 counted as capped; C009 no governing law; C023 Arizona. SQL scoring (evaluation/score_register.py, dev only): Q153, Q154 and Q155 all precision 1.0 / recall 1.0; governing law agrees on 20/20 contracts.
- Hold-out register (18 Oct 2026): built blind with the same extractor and settings (experiments/configs/register_holdout_v1.yaml), 35 rows stored with split='holdout', quote-check pass rate 0.971, $0.18. Only counts were reported; no hold-out value was inspected. Q134 is answerable by SQL over split='holdout' (query in LIMITATIONS §8), to be scored only in the --final run. contract_register has a split column (dev | holdout).

## Next steps (in order, slimmed scope)

1. Done (18 Oct 2026): register spot-check 10/10; portfolio drafts approved and added as Q153 to Q155.
2. Done (18 Oct 2026): dev register scored by SQL (1.0 / 1.0 on Q153 to Q155); hold-out register built blind. The test-split portfolio scorer (evaluation/portfolio_scoring.py, used by scripts/final_eval.py behind guard_final, for Q134) is built and its test is un-skipped.
3. Done (18 Oct 2026): LangGraph routes and FastAPI `/ask` and `/health` (see Serving layer). Q153 portfolio miss diagnosed and recorded as a known limitation (LIMITATIONS §12).
4. Done (18 Oct 2026): JSON logging, Dockerfile plus compose, CI (green on GitHub), demo UI (see CI and Docker, Serving layer). Not done: a local container run against mounted data/.
5. Done (18 Oct 2026): the one `--final` test run (see Final test results). Never re-run.
6. Done (18 Oct 2026): README, NOTICE (CUAD CC BY 4.0), LIMITATIONS §8 and §11 updated, walkthrough updated, pushed. No licence has been chosen for the code yet.

## Descoped (do not build; list as future work)

G1 parent context, G2 definition expansion, R5 alternative embedding, synthetic amendments, clause-type classification (designed, not built; not needed for any evaluated path), further grading rounds, nightly generation eval, CI generation smoke test, second live G0.3 run, full manual register review, UI, auth. Possible later, each benchmarked offline first: an absence-only judge (caught Q009 and Q015 with 0 false blocks), or a judge given all evidence units (might catch Q010 and Q107, not Q143).

## Not in V1

Risk analysis, obligations register, agents (added in V2), summaries (added in V2), query rewriting, fine-tuning, OCR, multi-turn, auth (designed for only), custom UI, Kubernetes, Terraform.
Query rewriting means generating a new query (LLM or paraphrase). Deterministic query normalisation is allowed: for within-contract search, removing the selected contract's own ID, title and party names, taken only from manifest/register data (approved by Ras for R0q, 16 Oct 2026).
