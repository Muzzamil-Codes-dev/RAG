# R1q, R2, R3 and R3b

Dev split only (81 scored units within-contract, 73 corpus-wide with comparison units excluded); nothing ran on the test split. 16 to 17 Oct 2026.

## Verdict

**Retention rule (unchanged from R1_summary.md):** keep a change only if, on within-contract Recall@5, both hold:
- **Wins beat the noise band:** the paired bootstrap 95% CI of the difference excludes 0 and exact McNemar p < 0.05.
- **No regression on redacted units:** no net loss on redacted (no_answer) units in either scope.

| run | one variable | compared with | within R@5 | net wins within (W/L) | p, CI | net wins corpus-wide (W/L) | p, CI | redacted units | retained |
|-|-|-|-|-|-|-|-|-|-|
| R1q | + query normalisation | R1 (0.926) | 0.926 | 0 (2/2) | 1.000, [-0.049, +0.049] | 0 (0/0) | identical by design | no loss | No |
| R2 | BM25 only | R1 | 0.889 | **-3** (4/7) | 0.549, [-0.123, +0.037] | +7 (9/2) | 0.065, [+0.007, +0.178] | +1 within, +2 corpus | No |
| R3 | + BM25 via RRF k=60 | R1 | 0.926 | 0 (3/3) | 1.000, [-0.062, +0.062] | +6 (7/1) | 0.070, [+0.014, +0.151] | +1 corpus | No |
| R3b | RRF -> weighted min-max (0.5/0.5) | R3 (0.926) | 0.938 | +1 (1/0) | 1.000, [+0.000, +0.037] | +2 (2/0) | 0.500, [+0.000, +0.068] | +1 within, +1 corpus | No |

**R1 stays the baseline.** No run clears the rule within a contract. The reason matters for what comes next:
- **Little headroom is left within a contract.** R1 already has within-contract Recall@5 0.926 with 6 failures, so a +3-unit gain is the most any of these runs could show.
- **The real differences are in rank quality and corpus-wide search:**

| signal (paired against R1) | net wins | p | 95% CI |
|-|-|-|-|
| R1q, within R@1 | +8 | 0.008 | [+0.037, +0.160] |
| R1q, within MRR | +9 | 0.022 | [+0.024, +0.121] |
| R3, within MRR | +11 | 0.043 | [-0.010, +0.083] |
| R3, corpus MRR | +17 | 0.002 | [+0.037, +0.155] |
| R3, corpus R@1 | +8 | 0.039 | [+0.027, +0.205] |
| **R3b, corpus R@5** | **+8 (9/1)** | **0.021** | **[+0.027, +0.185]** |
| R3b, within R@5 | +1 (4/3) | 1.000 | [-0.049, +0.074] |

- Two of these are borderline: R3's within MRR has p < 0.05, but its CI includes 0, and R3's corpus R@5 has a CI that excludes 0, but p = 0.07.
- **The rule only looks at within-contract Recall@5.** Under it, hybrid retrieval (R3b) is not retained, although it is the only change since R1 that is significantly better corpus-wide on the primary metric.
  - CLAUDE.md asks for every rung to be run "within-contract AND corpus-wide" but does not say which scope the retention rule uses. I applied it within a contract, which is the path the single-contract architecture serves.
  - **This is your decision** (see the last section).

## Determinism and setup

All four runs were executed twice, the second time with an empty embedding cache. metrics.json, per_question.jsonl and chunks.jsonl are byte-identical for every pair.

| run | config | git | notes |
|-|-|-|-|
| R1q | `R1q.yaml` | `fc0430c` | R1 + `strip_own_identity` (within-contract queries only) |
| R2 | `R2.yaml` | `26c36bc` | BM25 only |
| R3 | `R3.yaml` | `26c36bc` | dense + BM25, RRF k=60 over the top 100 of each |
| R3b | `R3b.yaml` | `26c36bc` | dense + BM25, min-max normalised, 0.5/0.5, over the top 100 of each |

**Shared setup:**
- All four use R1's 1,086 clause-aware units (none over the token limit) and the same hit rule; nothing else changes.
- **BM25:** rank_bm25 Okapi with library defaults (k1 = 1.5, b = 0.75) and IDF computed over the 20-contract dev corpus.
  - **Contract-aware tokeniser (`contract_intel.retrieval.bm25`):**
    - keeps `14.2`, `17(b)` (plus the bare `17`), `thirty (30)` as `thirty` + `30`, and `£500,000` as `£500000` + `500000`;
    - lowercases, strips possessives and removes a short stopword list;
    - does no stemming.
- **Fusion** is implemented in `contract_intel.retrieval.fusion`, with deterministic tie order.
- **Nothing was tuned:** k = 60, the 0.5/0.5 weights and the 100-candidate pools are fixed defaults.

## Per-category results

Per-category n is 4 to 16, so one unit moves a category by 0.06 to 0.25, and no per-category McNemar test is significant on its own. Read these as directions.

### Exact, numeric and clause_number, where BM25 should help

| category | n | metric | R1 | R2 | R3 | R3b |
|-|-|-|-|-|-|-|
| **exact** | 16 | within R@5 | 0.875 | **1.000** | **1.000** | **1.000** |
| | | within MRR | 0.721 | **0.903** | 0.849 | **0.911** |
| | | corpus R@5 | 0.500 | **0.688** | 0.625 | **0.688** |
| | | corpus MRR | 0.451 | 0.620 | 0.543 | 0.623 |
| **numeric** | 12 | within R@5 | **1.000** | 0.917 | 0.917 | 0.917 |
| | | within MRR | 0.722 | 0.597 | 0.672 | **0.734** |
| | | corpus R@5 | 0.833 | 0.917 | 0.917 | 0.917 |
| | | corpus MRR | 0.660 | 0.576 | 0.649 | **0.711** |
| **clause_number** | 5 | within R@5 | 1.000 | 1.000 | 1.000 | 1.000 |
| | | within MRR | 0.867 | **1.000** | **1.000** | **1.000** |
| | | corpus R@5 | 1.000 | 1.000 | 1.000 | 1.000 |
| | | corpus MRR | 0.733 | **1.000** | **1.000** | **1.000** |

**BM25 helps where it was expected to, but not by much:**
- **Exact:** BM25 lifts both remaining exact failures within the contract (Q025, Q030; R1 0.875 to 1.000) and 3 corpus-wide (0.500 to 0.688). Exact-phrase questions are BM25's strength.
- **Clause_number:** recall was already 1.000; BM25 moves every gold clause to rank 1 (MRR 0.867 to 1.000 within, 0.733 to 1.000 corpus-wide). Clause headings and numbers are exact tokens.
- **Numeric:** no gain. Within-contract recall drops from 1.000 to 0.917, because all three BM25 runs lose Q127.
  - **Why:** BM25 matches the party names and "master supply agreement" in the question to the title and preamble unit, and pushes clause 6.1 to rank 7.
  - Numeric questions name the contract more than other categories (the agent-drafted style, see R0_summary.md), and BM25 rewards exact name matches as strongly as dense retrieval does.
  - Corpus-wide, numeric R@5 rises 0.833 to 0.917: the same names that hurt within a contract help pick the right contract across the corpus.

### Where BM25 hurts: paraphrase and comparison

| category | n | metric | R1 | R2 | R3 | R3b |
|-|-|-|-|-|-|-|
| paraphrase | 14 | within R@5 | 0.929 | **0.714** | 0.929 | 0.929 |
| | | corpus R@5 | 0.714 | 0.714 | 0.786 | 0.786 |
| comparison (per contract) | 8 | within R@5 | 0.875 | 0.625 | 0.750 | 0.750 |

- **R2 alone loses 3 paraphrase units within a contract:** Q102, Q106 and Q110 were reworded during the label audit specifically to avoid the clause's vocabulary, so BM25 has nothing to match.
- **Fusion removes the paraphrase loss:** R3 and R3b keep R1's within-contract paraphrase recall and gain one unit corpus-wide.
- **Comparison units:** BM25 matches the contract IDs, which mean nothing, and generic words.
  - R2 nets -2 on these units (fails Q009:C025, Q014:C017 and Q015:C014, against R1's single failure).
  - Both hybrid runs net -1 within a contract: they fix R1's Q015:C006 but fail Q009:C025 and Q015:C014.

### Full tables

Within the selected contract (81 units):

| run | R@1 | R@5 | R@10 | MRR | full R@5 | R@1500 tok | resolvability@5 |
|-|-|-|-|-|-|-|-|
| R1 | 0.648 | 0.926 | 0.951 | 0.768 | 1.000 | 0.938 | 0.756 |
| R1q | 0.747 | 0.926 | 0.963 | 0.839 | 1.000 | 0.938 | 0.769 |
| R2 | 0.685 | 0.889 | 0.938 | 0.779 | 1.000 | 0.926 | 0.733 |
| R3 | 0.685 | 0.926 | 0.963 | 0.804 | 1.000 | 0.938 | 0.756 |
| R3b | 0.722 | 0.938 | 0.975 | 0.828 | 1.000 | 0.951 | 0.747 |

| category | n | R1 | R1q | R2 | R3 | R3b |
|-|-|-|-|-|-|-|
| clause_number | 5 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| comparison | 8 | 0.875 | 0.875 | 0.625 | 0.750 | 0.750 |
| exact | 16 | 0.875 | 0.938 | 1.000 | 1.000 | 1.000 |
| multi_clause | 7 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| negation | 4 | 0.750 | 1.000 | 0.750 | 0.750 | 0.750 |
| no_answer (redacted) | 15 | 0.933 | 0.933 | 1.000 | 0.933 | 1.000 |
| numeric | 12 | 1.000 | 0.917 | 0.917 | 0.917 | 0.917 |
| paraphrase | 14 | 0.929 | 0.857 | 0.714 | 0.929 | 0.929 |

(Recall@5 by category, within.)

Corpus-wide (73 units):

| run | R@1 | R@5 | R@10 | MRR | full R@5 | R@1500 tok | resolvability@5 |
|-|-|-|-|-|-|-|-|
| R1 | 0.514 | 0.760 | 0.856 | 0.638 | 0.857 | 0.856 | 0.776 |
| R1q | 0.514 | 0.760 | 0.856 | 0.638 | 0.857 | 0.856 | 0.776 |
| R2 | 0.610 | 0.849 | 0.890 | 0.715 | 1.000 | 0.863 | 0.785 |
| R3 | 0.623 | 0.836 | 0.877 | 0.733 | 1.000 | 0.863 | 0.797 |
| R3b | 0.651 | 0.863 | 0.890 | 0.756 | 1.000 | 0.890 | 0.788 |

| category | n | R1 | R1q | R2 | R3 | R3b |
|-|-|-|-|-|-|-|
| clause_number | 5 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| exact | 16 | 0.500 | 0.500 | 0.688 | 0.625 | 0.688 |
| multi_clause | 7 | 0.929 | 0.929 | 1.000 | 1.000 | 1.000 |
| negation | 4 | 0.750 | 0.750 | 0.750 | 0.750 | 0.750 |
| no_answer (redacted) | 15 | 0.867 | 0.867 | 1.000 | 0.933 | 1.000 |
| numeric | 12 | 0.833 | 0.833 | 0.917 | 0.917 | 0.917 |
| paraphrase | 14 | 0.714 | 0.714 | 0.714 | 0.786 | 0.786 |

(Recall@5 by category, corpus-wide. MRR and 1,500-token-budget tables are in each run's metrics.json.)

## R1q: query normalisation on R1

- **Recall@5:** identical to R1, but the units differ.
  - Fixed: Q025 and Q053, both metadata. Without the title and party names, the title and preamble unit no longer wins.
  - Lost: Q107 and Q143. Stripping "Garman", "HSNS" and "E.piphany" removed the only words tying the question to its clause.
- **Rank quality:** it improves significantly. R@1 rises 0.648 to 0.747 (net +8, p = 0.008), and MRR 0.768 to 0.839 (net +9, p = 0.022).
- **Retention:** not retained, because the rule looks only at Recall@5.
- **Distractors:** the near-miss distractor rate rises from 5 of 9 to 9 of 9.

## Failures (labelled in `reports/failures/<run>_dev.md`)

| run | failures | metadata | lexical | ranking | embedding | chunking |
|-|-|-|-|-|-|-|
| R1 (baseline) | 6 | 2 | 2 | 1 | 1 | 0 |
| R1q | 6 | 0 | 2 | 3 | 1 | 0 |
| R2 | 9 | 2 | 0 | 3 | 4 | 0 |
| R3 | 6 | 2 | 1 | 2 | 1 | 0 |
| R3b | 5 | 2 | 0 | 2 | 1 | 0 |

- **R3b fixes the most, but also breaks units:** it fixes 4 of R1's failures (the lexical Q015:C006 and Q063, the exact Q025 and Q030) and fails 3 units R1 passed. That is its 4 wins and 3 losses within a contract.
- **R3b's new failures:**
  - Q127, metadata, which appears whenever BM25 is in the mix.
  - Q009:C025 and Q015:C014, two comparison units.
- **The remaining 5:**
  - Q053 and Q127: metadata. The title and preamble unit wins whenever the question names the agreement.
  - Q009:C025: ranking. The query is mostly contract IDs.
  - Q098: ranking. A paraphrase.
  - Q015:C014: embedding. The governing-law sentence opens a 2,779-char clause 13 GENERAL, and "governing law" is not in the text.
- **Metadata (Q025, Q053, Q127) is the one failure class that persists across every retriever:** fusion does not fix it, and normalisation does.
- Lexical failures disappear with BM25, as expected.

**Abstention cannot be read from these runs.** BM25 scores (around 19 to 32), RRF scores (around 0.03) and min-max scores (0.9 to 1.0) are on different scales, and every absent question scores at or above the median scored unit. Abstention calibration needs reranker scores (R4) and more than 4 dev absent questions (docs/LIMITATIONS.md §9).

## Recommendation for the next rung

**Decision needed first: which scope the retention rule uses.**

| option | rule | consequence |
|-|-|-|
| A | within-contract R@5 only (as applied here) | R1 stays the baseline. |
| B | within OR corpus, with no loss in the other | R3b is retained over R1 (corpus net +8, p = 0.021; within net +1). |

Option B is defensible because corpus-wide search is used whenever the contract is not given, and because CLAUDE.md's architecture already specifies dense + BM25 + RRF. Note that R3b (min-max) beat R3 (RRF) by only +1 within and +2 corpus-wide, which is not significant. If B is adopted, the honest choice is RRF k=60 (R3), the architecture default with no tuned weight, unless you accept min-max on a non-significant margin.

**Next rung: R4 / R4b, cross-encoder reranking, on whichever retriever is retained.**
- **Within a contract:** 4 of R1's 6 failures (and 2 of R3b's 5) have the gold clause ranked beyond 10. A top-20 reranker (R4) only helps if gold is in the candidate set. Per-question results store only the top 10 ranks, so I cannot yet say how many are in the top 20.
  - **R4b** reranks every clause in the contract (at most 138 units in the largest contract), so it does not depend on candidate recall. **Run R4b first within a contract, with R4 (top 20) as its comparison, using bge-reranker-base.**
- **Corpus-wide:** R4 over the top 20 of the retained retriever.
- **Why rerank now:** rank quality is where the remaining differences are (R@1 and MRR move significantly while R@5 does not), and the reranker score is what CLAUDE.md plans to use for the pre-generation abstention threshold.

**Kept separate, not combined into R4:**
- **Normalisation:** query normalisation (R1q) is the only fix for the metadata class. Once the retriever is settled, try it again as one variable on top of the retained retriever plus reranker.
- **Merge rule:** the merge rule behind R1's 0.756 resolvability (R1_summary.md) is a separate chunking variable.

**Caveat:** with 81 dev units the noise band is wide. R1 over R0 is the only result in this series large enough to read with confidence. Everything here is a few units either way, so it should not be read as more than direction until the test-split write-up.

## Decisions (Ras, 17 Oct 2026)

- **Retention rule refined to option B.** A change is kept if within-contract OR corpus-wide Recall@5 improves beyond the noise band (CI excludes 0 and McNemar p < 0.05), with no net loss in the other scope and no net loss on redacted units.
  - This refinement was made after seeing the R2/R3 results, and CLAUDE.md records it as post-hoc.
  - The reason: the corpus-wide path serves queries with no selected contract and portfolio-style search.
- **R3b is the new baseline:** dense + BM25, min-max 0.5/0.5, untuned defaults. Against R1, its corpus-wide Recall@5 nets +8 (p = 0.021) and its within-contract Recall@5 nets +1, with no redacted-unit loss.
  - **R3b against R3 (RRF k=60) is not significant** (net +1 within, +2 corpus-wide), so RRF would be a defensible equivalent. R3b is retained because it has the higher point estimates and was what you chose.
  - `metrics/baseline.json` now points to R3b.
- **Per-question results store ranks up to 50** (previously 10). R3b is re-emitted with `top_k: 50`, which leaves all metrics unchanged, so failures can be placed inside a top-20 or top-50 candidate set.
