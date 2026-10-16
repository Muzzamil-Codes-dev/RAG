# R0 baseline: fixed 500/100 chunks + dense retrieval

Dev split only; nothing ran on the test split. 15 Oct 2026; updated 16 Oct 2026 (corpus-wide headline without comparison units, per Ras).

## Setup

| item | value |
|-|-|
| config | `experiments/configs/R0.yaml` (fixed 500-token chunks, 100 overlap, dense top 20) |
| embedding | BAAI/bge-base-en-v1.5, snapshot `a5beb1e3e68b9ab74eb54cfd186867f64f240e1a`, BGE query prefix, L2-normalised, FAISS IndexFlatIP |
| corpus | the 20 dev (non-hold-out) contracts; corpus-wide search never sees hold-outs |
| chunks | 464, from 8 to 59 per contract (median 17.5) |
| chunks over the token limit | **0 of 464** (500 text tokens + [CLS]/[SEP] = 502 against the 512 limit) |
| git | `4216f1e` (clean); re-run unchanged at `970dec8` under the extended harness (identical within-contract and per-unit results) |
| index version | `parser-2.0.0-53e0822eb79d30d663b...` (full value in `evaluation/results/R0_dev/run.json`) |
| runs | `R0_dev`, `R0_dev_rerun`, `R0_silver` in `evaluation/results/`; baseline numbers in `metrics/baseline.json` |
| determinism | `R0_dev_rerun` used a fresh, empty embedding cache. Its metrics.json, per_question.jsonl and chunks.jsonl are byte-identical to `R0_dev`, and `compare_runs.py` reports 0 wins, 0 losses, CI [0, 0]. |

**What is scored.**
- **81 scored units:** 77 dev questions, with the 4 comparisons split into 8 per-contract units.
  - 15 of these units are answer_type=redacted; they appear under the no_answer category.
  - Every evidence quote mapped to a clause; no answered question went unscored.
- **4 absent questions** (Q074, Q130, Q131, Q132) are excluded from recall; their top scores are recorded.
- **Portfolio questions are excluded;** dev has none.

**Hit rule.** A chunk is a hit when it covers at least 50% of the gold clause (clause plus its children) or contains a full gold quote.

**Floor.** Picking 5 chunks at random would give within-contract Recall@5 of about **0.35** (mean of 5 divided by the contract's chunk count). Contracts are small, so within-contract Recall@5 sits well above zero even for a weak retriever.

## Dev metrics (gold)

Per-category n is small (4 to 16 units), so per-category differences of one or two units are noise.

### Within the selected contract

| category | n | R@1 | R@5 | R@10 | MRR | full R@5 | R@1500 tok |
|-|-|-|-|-|-|-|-|
| **overall** | **81** | **0.560** | **0.747** | **0.901** | **0.672** | **0.857** | **0.654** |
| clause_number | 5 | 0.400 | 0.600 | 0.800 | 0.492 | - | 0.400 |
| comparison (per contract) | 8 | 0.375 | 0.500 | 0.625 | 0.445 | - | 0.375 |
| exact | 16 | 0.500 | 0.688 | 1.000 | 0.599 | - | 0.562 |
| multi_clause | 7 | 0.714 | 0.929 | 1.000 | 0.929 | 0.857 | 0.857 |
| negation | 4 | 0.500 | 0.750 | 1.000 | 0.604 | - | 0.500 |
| no_answer (redacted) | 15 | 0.622 | 0.800 | 0.800 | 0.730 | - | 0.733 |
| numeric | 12 | 0.667 | 0.667 | 0.917 | 0.708 | - | 0.667 |
| paraphrase | 14 | 0.571 | 0.929 | 1.000 | 0.747 | - | 0.857 |

R@1500 tok is recall within a 1,500-token context budget, which is the top 3 chunks at 500 tokens each. Full R@5 is defined only for multi_clause: 6 of 7 units had every gold clause in the top 5.

### Corpus-wide (20 dev contracts), comparison units excluded

Comparison questions identify contracts only by ID ("C006 and C014"), which the text does not contain; in the system they are served by filtering to the two named contracts. Per Ras, they are excluded from the corpus-wide headline and kept in within-contract metrics. The 15 Oct table, which included them, gave R@5 0.541 and R@10 0.591.

| category | n | R@1 | R@5 | R@10 | MRR | full R@5 | R@1500 tok |
|-|-|-|-|-|-|-|-|
| **overall** | **73** | **0.374** | **0.600** | **0.628** | **0.486** | **0.571** | **0.532** |
| clause_number | 5 | 0.200 | 0.400 | 0.400 | 0.240 | - | 0.200 |
| exact | 16 | 0.125 | 0.375 | 0.438 | 0.209 | - | 0.250 |
| multi_clause | 7 | 0.429 | 0.643 | 0.643 | 0.579 | 0.571 | 0.643 |
| negation | 4 | 0.500 | 0.750 | 1.000 | 0.598 | - | 0.500 |
| no_answer (redacted) | 15 | 0.422 | 0.689 | 0.689 | 0.597 | - | 0.622 |
| numeric | 12 | 0.583 | 0.667 | 0.667 | 0.618 | - | 0.667 |
| paraphrase | 14 | 0.429 | 0.714 | 0.714 | 0.577 | - | 0.714 |

**Corpus-wide Recall@10: 0.628** (73 units). Exact questions drop most (0.688 within, 0.375 corpus-wide): generic clause wording, such as governing law or amendments, matches many contracts.

**Citation resolvability@5** (share of top-5 hit chunks that map to exactly one clause): 0.027 within (74 hits), 0.037 corpus-wide (54 hits). Fixed 500-token windows almost always span several clauses.

### Near-misses and absent questions

- **Distractors are always retrieved.** A distractor clause was in the top 5 for **9 of 9** near-miss units, in both scopes. With 8 to 59 chunks per contract, the top 5 usually covers the trap, so the near-miss test rests on generation and abstention, not on retrieval keeping the trap out.
- **Absent questions score high.** Their top-1 within-contract scores are 0.691, 0.703, 0.707 and 0.741. For scored units, top-1 scores range from 0.479 (minimum) through 0.532 (10th percentile) to 0.643 (median).
  - Every absent question scores above the median answered question, so raw dense similarity cannot separate absent from answered at R0.
  - This supports calibrating the pre-generation threshold on rerank scores (as CLAUDE.md plans), not dense scores, but 4 dev absent questions are too few to calibrate anything (docs/LIMITATIONS.md §9).

## Silver set (harness sanity check only, never a headline)

100 CUAD-derived template questions over the same 20 contracts.
- **Within-contract** R@1 0.455, R@5 0.739, R@10 0.918, MRR 0.645. Within-contract R@5 agrees with the gold set (0.747), so the harness behaves consistently on independently labelled spans.
- **Corpus-wide** R@5 0.101 and R@10 0.216. This is expected and uninformative: every silver question is the same template sentence for every contract, so the query cannot identify the contract.

| CUAD category | n | R@1 | R@5 | R@10 | MRR |
|-|-|-|-|-|-|
| Cap On Liability | 16 | 0.471 | 0.807 | 0.923 | 0.812 |
| Effective Date | 17 | 0.294 | 0.882 | 0.941 | 0.614 |
| Expiration Date | 19 | 0.316 | 0.605 | 0.895 | 0.502 |
| Governing Law | 18 | 0.611 | 0.778 | 0.944 | 0.707 |
| Notice Period To Terminate Renewal | 9 | 0.444 | 0.556 | 0.889 | 0.519 |
| Renewal Term | 14 | 0.571 | 0.714 | 0.893 | 0.660 |
| Termination For Convenience | 7 | 0.571 | 0.786 | 0.929 | 0.695 |

## Failures

A failure is a scored unit with within-contract Recall@5 < 1: **21 of 81**. Each one is labelled with a one-line reason in `reports/failures/R0_dev.md` (labels in `R0_dev.labels.yaml`).

Labels are assigned cause-first in this order: parsing, label, chunking, metadata, lexical, context. A failure with none of those causes is ranking if the gold clause ranks 6 to 10, and embedding if it ranks beyond 10. Ranks are full within-contract ranks.

| failure_category | count | units |
|-|-|-|
| metadata | **6** | Q025, Q053, Q127, Q129, Q139, Q140 |
| lexical | **5** | Q002, Q015:C006, Q024, Q063, Q067 |
| chunking | **4** | Q003, Q026, Q034, Q073 |
| ranking | **4** | Q010:C004, Q029, Q042, Q098 |
| embedding | **2** | Q009:C025, Q015:C014 |
| parsing, context, label, generation | 0 | |

What each failure category means here:
- **metadata (6):** the question names the contract or its parties ("the master supply agreement", "the BNY Mellon agreement"). Within the contract, that pulls the title/preamble chunk to rank 1 every time.
  - **4 of the 6 metadata failures come from one agent-drafting style:** the agent-drafted numeric questions Q127, Q129, Q139 and Q140 all name the contract or its parties. Only Q025 and Q053 are human-written. The size of this category reflects how those questions were drafted as much as how real users ask.
- **lexical (5):** a short clause with a distinctive exact term ("Certificate of Analysis", "Governing Law", "CPDC MAXIMUM LIABILITY", "Datec Contact Details") is a small part of a 500-token chunk, and dense similarity ranks it 7 to 14.
- **chunking (4):** the gold quote straddles a chunk boundary (Q003, Q026: 71% of the quote in the rank-1 chunk; Q034), or the clause sits at the tail of an unrelated chunk (Q073).
- **ranking (4):** gold at ranks 7 to 9.
- **embedding (2):** gold at ranks 15 and 19.

Every gold clause could be hit by some chunk in its contract, and every gold clause ranks within the top 20. All 21 failures are therefore inside a top-20 candidate set.

By question category, the failures are:
- exact 5
- comparison 4 units
- numeric 4
- no_answer (redacted) 3
- clause_number 2
- multi_clause 1
- negation 1
- paraphrase 1

## Recommendation for the next experiment (from the failure counts only)

The counts are metadata 6, lexical 5, chunking 4, ranking 4 and embedding 2, out of 21. **The largest category is metadata (6),** and no rung of the experiment ladder targets it.
- **Proposed experiment, R0q.** Identical to R0, except that the within-contract query has the selected contract's own title and party names removed before embedding.
  - This is deterministic: the names come from the manifest or register for the contract the request already selected, and no LLM is involved.
  - One variable changes, and its maximum effect is the 6 metadata failures.
  - **Needs your decision:** CLAUDE.md lists query rewriting as not in V1. This is a rule-based strip of the already-resolved contract identity, not rewriting, but that line is yours to draw.
- **Fallback, R2 then R3.** If you rule R0q out, the next largest category is lexical (5): BM25, then hybrid RRF. Chunking (4, R1) and ranking (4, R4) follow.

These counts come from 21 failures: a difference of one unit between categories is not evidence, and 4 of the 6 metadata failures trace to one drafting style. The recommendation follows the counts as instructed; it is not a claim that metadata is the dominant failure mode in real use.
