# R1, R1b, R1c and R0q against R0

Dev split only (81 scored units within-contract, 73 corpus-wide); nothing ran on the test split. 16 Oct 2026.

## Verdict

| run | the one variable changed | within R@5 (R0 0.747) | net wins, within | net wins, corpus-wide | R@1500 tok, within (R0 0.654) | redacted units | retained |
|-|-|-|-|-|-|-|-|
| **R1** | clause-aware units | **0.926** | **+15** (16 vs 1), p < 0.001, CI [+0.093, +0.272] | **+13** (17 vs 4), p = 0.007, CI [+0.048, +0.272] | **0.938** (+24, p < 0.001) | no losses (+2 within, +3 corpus) | **Keep** |
| R0q | within-contract query normalisation | 0.784 | +3 (4 vs 1), p = 0.375, CI [-0.012, +0.086] | 0 (identical by design) | 0.691 (+3, p = 0.375) | no losses (+1 within) | No: inside the noise band |
| R1b | recursive splitting (LangChain), 500/100 | 0.802 | +5 (6 vs 1), p = 0.125, CI [+0.000, +0.117] | -2 (3 vs 5), p = 0.727 | 0.710 (+5, p = 0.180) | 1 loss corpus-wide | No |
| R1c | semantic chunking (LangChain), untuned | 0.926 | +15 (18 vs 3), p = 0.001, CI [+0.074, +0.278] | +1 (13 vs 12), p = 1.000 | **0.506** (-12, p = 0.023) | no net loss | No: the gain is an artefact of oversized chunks |

**Retention rule as applied.** A change is kept only if both of these hold:
- **Wins beat the noise band:** on within-contract Recall@5, the primary metric, the paired bootstrap 95% CI of the difference excludes 0 and exact McNemar p < 0.05.
- **No regression on redacted units:** no net loss on redacted (no_answer) units in either scope.

**Equal-budget check.** Chunk sizes now differ, so a Recall@5 gain also has to hold at equal context budget (recall within 1,500 tokens). R1c fails this check. Abstention on absent questions cannot be measured at the retrieval stage; the top scores of the 4 absent questions are reported below.

**Next step:** make R1 the new baseline. The next single-variable experiment is R1 + R0q normalisation, measured against R1 (details in the last section).

## Setup and determinism

| run | config | chunks (dev) | median tokens | max tokens | over 512-token limit | git |
|-|-|-|-|-|-|-|
| R0 | `R0.yaml` fixed 500/100 | 464 | 500 | 501 | 0 | `970dec8` |
| R0q | `R0q.yaml` R0 + `strip_own_identity` | 464 | 500 | 501 | 0 | `970dec8` |
| R1 | `R1.yaml` clause-aware, max 500, merge under 40 | 1,086 | 136 | 500 | 0 | `970dec8` |
| R1b | `R1b.yaml` recursive 500/100 | 464 | 491 | 500 | 0 | `07554cd` |
| R1c | `R1c.yaml` semantic, default percentile breakpoints | 286 | 389 | **6,157** | **123** | `07554cd` |

- **Shared setup:** same embedding model (bge-base-en-v1.5, snapshot `a5beb1e3`), exact FAISS search, hit rule (at least 50% of the gold clause or the full quote), and top 20 per scope.
- **Determinism:** every run was executed twice, the second time with an empty embedding cache. metrics.json, per_question.jsonl and chunks.jsonl are byte-identical for all five pairs (`*_dev` and `*_dev_rerun` in `evaluation/results/`).
- **Code changes between the two commits:**
  - R1b and R1c ran at `07554cd`, after two changes.
    - `a8c5a14`: a fix to recursive chunk location. LangChain's `start_index` returns -1 when the overlap is in tokens, so chunks are now located directly.
    - `07554cd`: a formatting-only change.
  - Neither change touches R0, R0q or R1.
- **R0 was re-run under the extended harness:** per-unit results are identical to the 15 Oct run. The corpus-wide headline now excludes the 8 comparison units (Ras, 16 Oct). `metrics/baseline.json` is updated.
- **`langchain-experimental` is being sunset upstream** (it warns on import); it is used only for the R1c baseline.

## R1: clause-aware units

**What a unit is.** One unit per clause subtree that fits in 500 tokens, prefixed with its ancestors' heading path.
- **Oversized clauses** split at sub-clause boundaries; oversized leaves split at sentence ends.
- **Tiny siblings:** adjacent units under the same parent are merged when one has fewer than 40 tokens (235 of 1,086 units are merged).
- **Citations:** every unit records the clause IDs it cites. Units cover 99.8% to 99.9% of each contract's text.

**Results.**
- **Every metric improves in both scopes.**
  - Within-contract: R@1 0.560 to 0.648, MRR 0.672 to 0.768, full multi-clause R@5 0.857 to 1.000.
  - Corpus-wide: R@10 0.628 to 0.856.
- **Citation resolvability** (share of top-5 hits that map to exactly one clause) rises from 0.027 to **0.756** within and from 0.037 to 0.776 corpus-wide. Fixed windows almost never map to a single clause.
- **At equal budget the gain is larger than at Recall@5:** R@1500 rises from 0.654 to 0.938 within and from 0.532 to 0.856 corpus-wide. Small units fit more distinct clauses into the same context.
- **Redacted units:** within 0.800 to 0.933 (2 wins, 0 losses); corpus-wide 0.689 to 0.867 (3 wins, 0 losses).
- **Fewer distractors retrieved:** the rate falls from 9 of 9 near-miss units to 5 of 9 (0.556), because smaller units leave more room between the gold clause and a trap.

**Failures fall from 21 to 6.**
- **Fixed (16):** all 4 R0 chunking failures, plus 4 of 6 metadata, 3 of 5 lexical, 3 of 4 ranking and both embedding failures.
- **New (1):** Q030. "Construction and enforcement" matches the "12.10 Construction" unit, and the 123-char 12.3 Governing Law unit ranks beyond 10.
- **Remaining:**

| failure_category | units |
|-|-|
| metadata | Q025, Q053 (the title and preamble unit still ranks 1 when the question names the agreement) |
| lexical | Q015:C006, Q063 |
| embedding | Q030 |
| ranking | Q098 |

## R0q: deterministic query normalisation

**What it does.** For within-contract search, removes the selected contract's own ID, title and party names. Names come from two new manifest columns built from CUAD annotations by a fixed rule:
- Role words such as "Customer" or "Service Provider" are excluded by a rare-token filter.
- No single-word prefixes, and no hand-added names.
- Names inside Title Case defined terms are kept.

46 of the dev units' queries changed. Corpus-wide queries are untouched, so corpus results equal R0's.

**Results.**
- **Within-contract R@5:** 0.747 to 0.784; 4 wins (Q067, Q127, Q129, Q140), 1 loss (Q138); p = 0.375. Inside the noise band, so **not retained on its own**.
- **The metadata category it targets:** falls from 6 to 1. Q127, Q129 and Q140 fixed; Q025 and Q053 move to other causes once identity is stripped; Q139 survives because "Agape" is a single-word prefix the rule excludes.
- **One regression, Q138:** stripping "XIMAGE maintenance agreement" left a short query, and a table-of-contents chunk took rank 1.
- **Metadata failures came mainly from one drafting style:** 4 of the 6 R0 metadata failures were agent-drafted questions that name the contract (see R0_summary.md). The ceiling for R0q on this gold set is small, and so is the evidence for or against it.
- **Absent questions:** R0q is the only run that lowers their within-contract top scores, to 0.497 to 0.632 (R0: 0.691 to 0.741). That is directionally useful for abstention, but n = 4 is not evidence.

## R1b and R1c: chunking comparison (one untuned run each)

**Protocol (per CLAUDE.md):**
- same parser text;
- same clause-level hit rule;
- the same 500-token budget for the fixed and recursive runs;
- citation resolvability;
- over-limit chunks logged.

**R1b, recursive splitting (LangChain defaults).** Within R@5 0.802, net +5 (p = 0.125); corpus-wide net -2, including 1 loss on a redacted unit. At equal budget it is effectively R0 (0.710 vs 0.654 within; 0.525 vs 0.532 corpus-wide). Its windows are almost the same size as R0's (median 491 tokens), and resolvability is the worst of the five (0.013).

**R1c, semantic chunking (SemanticChunker defaults).** The Recall@5 gain does not hold up:
- **Within-contract R@5 rises to 0.926** (net +15), but **123 of 286 chunks exceed the 512-token model limit (up to 6,157 tokens)** and are truncated when embedded.
- **Large chunks inflate recall:** a few large chunks cover more of each contract, so Recall@5 credits them.
- **At equal context budget it is the worst strategy:** R@1500 is 0.506 within (net -12, p = 0.023) and 0.370 corpus-wide (net -12, p = 0.036).
- **Its 6 failures:**
  - 5 are chunking: gold inside an over-limit chunk.
  - 1 is metadata.
- **Resolvability:** 0.091.

| strategy | R@5 within | R@1500 within | R@1500 corpus | resolvability@5 within | over limit |
|-|-|-|-|-|-|
| fixed (R0) | 0.747 | 0.654 | 0.532 | 0.027 | 0 |
| recursive (R1b) | 0.802 | 0.710 | 0.525 | 0.013 | 0 |
| **clause-aware (R1)** | **0.926** | **0.938** | **0.856** | **0.756** | 0 |
| semantic (R1c) | 0.926 | 0.506 | 0.370 | 0.091 | 123 |

## Metrics in full

### Within the selected contract (81 units)

| run | R@1 | R@5 | R@10 | MRR | full R@5 | R@1500 tok | resolvability@5 |
|-|-|-|-|-|-|-|-|
| R0 | 0.560 | 0.747 | 0.901 | 0.672 | 0.857 | 0.654 | 0.027 (74 hits) |
| R1 | 0.648 | 0.926 | 0.951 | 0.768 | 1.000 | 0.938 | 0.756 (78 hits) |
| R1b | 0.527 | 0.802 | 0.926 | 0.662 | 1.000 | 0.710 | 0.013 (78 hits) |
| R1c | 0.506 | 0.926 | 1.000 | 0.672 | 0.857 | 0.506 | 0.091 (77 hits) |
| R0q | 0.535 | 0.784 | 0.951 | 0.671 | 0.857 | 0.691 | 0.025 (79 hits) |

Recall@5 by category (within):

| category | n | R0 | R1 | R1b | R1c | R0q |
|-|-|-|-|-|-|-|
| clause_number | 5 | 0.600 | 1.000 | 0.800 | 1.000 | 0.600 |
| comparison | 8 | 0.500 | 0.875 | 0.625 | 0.750 | 0.500 |
| exact | 16 | 0.688 | 0.875 | 0.750 | 0.875 | 0.688 |
| multi_clause | 7 | 0.929 | 1.000 | 1.000 | 0.857 | 0.929 |
| negation | 4 | 0.750 | 0.750 | 0.750 | 1.000 | 0.750 |
| no_answer (redacted) | 15 | 0.800 | 0.933 | 0.800 | 1.000 | 0.867 |
| numeric | 12 | 0.667 | 1.000 | 0.750 | 0.917 | 0.833 |
| paraphrase | 14 | 0.929 | 0.929 | 0.929 | 1.000 | 0.929 |

Recall within 1,500 tokens by category (within):

| category | n | R0 | R1 | R1b | R1c | R0q |
|-|-|-|-|-|-|-|
| clause_number | 5 | 0.400 | 1.000 | 0.800 | 0.200 | 0.400 |
| comparison | 8 | 0.375 | 0.875 | 0.375 | 0.500 | 0.375 |
| exact | 16 | 0.562 | 0.938 | 0.688 | 0.375 | 0.562 |
| multi_clause | 7 | 0.857 | 1.000 | 0.929 | 0.571 | 0.857 |
| negation | 4 | 0.500 | 0.750 | 0.500 | 0.500 | 0.750 |
| no_answer (redacted) | 15 | 0.733 | 0.933 | 0.733 | 0.600 | 0.800 |
| numeric | 12 | 0.667 | 1.000 | 0.667 | 0.583 | 0.750 |
| paraphrase | 14 | 0.857 | 0.929 | 0.857 | 0.571 | 0.857 |

### Corpus-wide (73 units; comparison units excluded)

| run | R@1 | R@5 | R@10 | MRR | full R@5 | R@1500 tok | resolvability@5 |
|-|-|-|-|-|-|-|-|
| R0 | 0.374 | 0.600 | 0.628 | 0.486 | 0.571 | 0.532 | 0.037 (54 hits) |
| R1 | 0.514 | 0.760 | 0.856 | 0.638 | 0.857 | 0.856 | 0.776 (58 hits) |
| R1b | 0.365 | 0.573 | 0.692 | 0.484 | 0.714 | 0.525 | 0.019 (53 hits) |
| R1c | 0.342 | 0.616 | 0.712 | 0.465 | 0.429 | 0.370 | 0.065 (46 hits) |
| R0q | 0.374 | 0.600 | 0.628 | 0.486 | 0.571 | 0.532 | 0.037 (54 hits) |

Recall@5 by category (corpus-wide):

| category | n | R0 | R1 | R1b | R1c | R0q |
|-|-|-|-|-|-|-|
| clause_number | 5 | 0.400 | 1.000 | 0.600 | 0.400 | 0.400 |
| exact | 16 | 0.375 | 0.500 | 0.375 | 0.500 | 0.375 |
| multi_clause | 7 | 0.643 | 0.929 | 0.786 | 0.571 | 0.643 |
| negation | 4 | 0.750 | 0.750 | 0.500 | 0.750 | 0.750 |
| no_answer (redacted) | 15 | 0.689 | 0.867 | 0.622 | 0.800 | 0.689 |
| numeric | 12 | 0.667 | 0.833 | 0.667 | 0.750 | 0.667 |
| paraphrase | 14 | 0.714 | 0.714 | 0.571 | 0.500 | 0.714 |

Recall within 1,500 tokens by category (corpus-wide):

| category | n | R0 | R1 | R1b | R1c | R0q |
|-|-|-|-|-|-|-|
| clause_number | 5 | 0.200 | 1.000 | 0.600 | 0.200 | 0.200 |
| exact | 16 | 0.250 | 0.625 | 0.312 | 0.250 | 0.250 |
| multi_clause | 7 | 0.643 | 0.929 | 0.714 | 0.286 | 0.643 |
| negation | 4 | 0.500 | 0.750 | 0.500 | 0.500 | 0.500 |
| no_answer (redacted) | 15 | 0.622 | 0.867 | 0.556 | 0.600 | 0.622 |
| numeric | 12 | 0.667 | 1.000 | 0.667 | 0.500 | 0.667 |
| paraphrase | 14 | 0.714 | 0.929 | 0.500 | 0.214 | 0.714 |

Per-category n is 4 to 16; one unit moves a category by 0.06 to 0.25. Per-category McNemar tests are all non-significant on their own (`compare_*.json` in each run directory).

### Absent questions and distractors

| run | absent top-1 scores, within (Q074, Q130, Q131, Q132 sorted) | scored-unit median | distractor in top 5 (of 9 near-miss units) |
|-|-|-|-|
| R0 | 0.691, 0.703, 0.707, 0.741 | 0.643 | 9 |
| R1 | 0.695, 0.726, 0.735, 0.738 | 0.675 | 5 |
| R1b | 0.686, 0.714, 0.737, 0.752 | 0.644 | 8 |
| R1c | 0.621, 0.683, 0.733, 0.743 | 0.623 | 6 |
| R0q | 0.497, 0.595, 0.616, 0.632 | 0.587 | 8 |

In every run except R0q, all 4 absent questions score above the median scored unit, so dense scores still cannot separate absent from answered. With 4 dev absent questions, none of this can calibrate a threshold (docs/LIMITATIONS.md §9).

## Failure categories (labelled with one-line reasons in `reports/failures/<run>_dev.md`)

| run | failures | metadata | lexical | chunking | ranking | embedding |
|-|-|-|-|-|-|-|
| R0 | 21 | 6 | 5 | 4 | 4 | 2 |
| R0q | 18 | 1 | 4 | 4 | 6 | 3 |
| **R1** | **6** | 2 | 2 | 0 | 1 | 1 |
| R1b | 16 | 4 | 5 | 0 | 5 | 2 |
| R1c | 6 | 1 | 0 | 5 | 0 | 0 |

## What to combine next

**1. Make R1 the baseline.** It is the only change that clears the retention rule, and it clears it in both scopes and at equal budget. Update `metrics/baseline.json` to R1 once you agree.

**2. Next experiment, R1q: R1 + R0q normalisation, measured against R1.**
- **Why:** 2 of R1's 6 remaining failures (Q025, Q053) are metadata, with the title and preamble unit ranking 1. That is exactly what normalisation removes, and in R0 normalisation cleared the metadata category except for one name its rule cannot catch.
- **The other evidence is too thin to promote R0q on its own merits:**
  - On R0 it stayed inside the noise band, with only 6 metadata failures available to fix.
  - Its lower absent scores are suggestive but rest on n = 4.
- **Retention:** apply the same rule against R1.

**3. Then R2 and R3 on clause units.**
- R2 is BM25 only, with the contract-aware tokeniser; R3 is hybrid RRF k=60.
- The remaining lexical failures (Q015:C006, Q063) are exact-heading and exact-phrase cases, as are R0's lexical failures.

**4. Defer R4 (reranking).** Only 1 of R1's 6 failures is ranking.

**Not to pursue:** recursive splitting (indistinguishable from fixed windows) and untuned semantic chunking (oversized chunks, worse at equal budget). Semantic chunking would need a token cap to be a fair comparison; that would be a tuned variant, not the CLAUDE.md baseline.

**Caveat.** With 81 dev units, the noise band is wide. Only R1's improvement is large enough to read with confidence. Every other difference here is a few units in either direction.

## Decisions (Ras, 16 Oct 2026)

- **R1 is the baseline.** `metrics/baseline.json` now holds the R1 dev numbers, and CLAUDE.md records the promotion.
- R1c is rejected, and the reason is kept here as the worked example below.

## Worked example: why R1c's Recall@5 is not the fair number

**R1c (semantic chunking) appears to tie R1:** both reach within-contract Recall@5 0.926, and R1c beats R0 by net +15 (p = 0.001). Read alone, that is a strong result. It is wrong for three reasons.

1. **Chunk size is not controlled.**
   - Fixed and recursive windows are capped at 500 tokens.
   - Semantic chunks are not capped: **123 of 286 exceed the 512-token embedding limit**, and the largest is 6,157 tokens.
   - With 286 chunks across 20 contracts (14 per contract on average), the top 5 often covers a third or more of a contract. The hit rule credits a chunk that contains the full gold quote, however large the chunk.
2. **The embedding does not see the whole chunk.** bge-base truncates at 512 tokens, so text past the first ~510 tokens of a large chunk is invisible to retrieval. The hit rule still credits it when the gold quote sits in that tail.
3. **Budget-matched recall corrects both effects.** Recall within a 1,500-token context budget takes chunks in rank order until the budget is spent.
   - R1c scores **0.506** within the contract (R0 0.654, R1 0.938) and 0.370 corpus-wide: net -12 against R0 in both scopes (p = 0.023 and 0.036).
   - 5 of R1c's 6 failures have the gold clause inside an over-limit chunk.

**Rule recorded in CLAUDE.md:** when chunk sizes differ, judge on recall within the token budget, not on Recall@5, and always report chunks over the embedding limit.

## Why R1 citation resolvability is 0.756, not near 1.0

**Definition.** A top-5 hit is resolvable when its unit maps to exactly one clause (`contract_intel.evaluation.citation`):
- touched clauses whose ancestor is also touched collapse into it;
- slivers under 5% of the unit are ignored.

**Breakdown of unresolved hits** (no change made yet):

| cause | within (78 hits) | corpus-wide (58 hits) |
|-|-|-|
| merged siblings (unit cites 2+ sibling clauses) | **19** | **13** |
| split piece of an oversized clause | 0 | 0 |
| table node | 0 | 0 |
| other | 0 | 0 |
| **unresolved total** | **19 (24.4%)** | **13 (22.4%)** |

- **Every unresolved hit is a merged-sibling unit.** Split pieces always cite their one clause, and no hit landed on a table node.
- **Merged hits:** 21 top-5 hits (21 units) landed on merged units: 16 citing 2 clauses, 3 citing 3 and 2 citing 4. Two of them collapse to one clause (a parent heading merged with its child), leaving 19 unresolved.
- **Mechanism:** the merge rule joins a unit under 40 tokens to an adjacent sibling, and the merged unit keeps absorbing tiny neighbours.
  - Example: Q002's gold clause C003 1.6 is 141 characters, about 30 tokens, so it was merged into the unit 1.5 + 1.6 + 1.7.
  - The hit is correct, but a single-clause citation is ambiguous.
- **Corpus-wide:** 235 of the 1,086 R1 units are merged (166 cite two clauses, 69 cite three to seven).
- **These hits are still citable:** each merged unit records its clause IDs, so the generator can cite the right member. Resolvability measures whether the retrieval unit alone pins the clause.
- **Possible fixes, for later experiments and not applied:** lower the merge threshold, cap a merge at two clauses, or stop merging and accept more tiny units.

## R1 remaining dev failures

A failure is a scored unit with within-contract Recall@5 < 1: **6 of 81**. Labels and reasons are in `reports/failures/R1_dev.md` (`R1_dev.labels.yaml`). Precedence is the same as R0's: parsing, label, chunking, metadata, lexical, context, then ranking (gold at 6 to 10) or embedding (beyond 10). Ranks are within-contract ranks among R1 units.

| failure_category | count | units |
|-|-|-|
| metadata | 2 | Q025, Q053 |
| lexical | 2 | Q015:C006, Q063 |
| embedding | 1 | Q030 |
| ranking | 1 | Q098 |
| chunking, parsing, context, label, generation | 0 | |

- **Q025 (exact), metadata:** "the master supply agreement" still pulls the title and preamble unit to rank 1 (0.610); 12.1 ranks 6.
- **Q053 (negation), metadata:** "master supply agreement between PNC and Fonterra" pulls the title and preamble unit to rank 1 (0.764); 1.8 (nonexclusive) ranks beyond 10.
- **Q015:C006 (comparison), lexical:** the 123-character "12.3 Governing Law" unit is an exact heading match, but among 89 units the representations and dispute-resolution clauses that mention "laws" outrank it; beyond rank 10.
- **Q063 (no_answer, redacted), lexical:** "Datec Contact Details [*****]" is a 29-character line inside the 573-character cover-page paragraph, and "Datec" appears in most of the 97 units; beyond rank 10.
- **Q030 (exact), embedding, new under R1:**
  - "Construction and enforcement" matches the "12.10 Construction" unit at rank 1.
  - The 12.3 unit ("construed and enforced ... laws of the State of New Jersey") ranks beyond 10 of 89.
  - In R0 it shared a hitting chunk with its neighbours.
- **Q098 (paraphrase), ranking:** the paraphrase ("open manufacturing orders", "deal ends") loses to the Survival and Production Order units; the 135-character 7.6(b) unit ranks 9 of 61.

By question category: comparison 1, exact 2, negation 1, no_answer (redacted) 1, paraphrase 1.
