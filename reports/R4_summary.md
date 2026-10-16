# R4 and R4b: cross-encoder reranking on the R3b baseline

Dev split only; nothing ran on the test split. 16 to 17 Oct 2026.
- **Gold set:** 142 questions (90 dev). Dev now has 13 absent questions; 9 were added and blind-audited on 17 Oct.
- **Scored units:** 81 within a contract, 73 corpus-wide (comparison units excluded).

## Verdict

**Refined retention rule (CLAUDE.md):** keep a change if within-contract OR corpus-wide Recall@5 improves beyond the noise band (paired bootstrap 95% CI excludes 0 and exact McNemar p < 0.05), with no net loss in the other scope and no net loss on redacted units.

| run | change vs R3b | within R@5 (R3b 0.938) | net within (W/L), p, CI | corpus R@5 (R3b 0.863) | net corpus (W/L), p, CI | redacted units | retained |
|-|-|-|-|-|-|-|-|
| **R4** | rerank first-stage top 20, both scopes | 0.963 | +2 (3/1), 0.625, [-0.025, +0.074] | 0.890 | +2 (4/2), 0.688, [-0.041, +0.096] | **-1 corpus** (Q072) | **No** |
| **R4b** | rerank every unit in the contract (within only) | 0.951 | +1 (3/2), 1.000, [-0.037, +0.062] | 0.863 | 0 (unchanged by design) | **-1 within** (Q063) | **No** |

**R3b stays the baseline.**
- **Neither reranking run beats the noise band** in either scope, and each loses one redacted unit. R4b against R4 within a contract is net -1, so scoring every unit gains nothing over the top 20.
- **The candidate set was never the limit.** With 50 ranks stored, all 5 of R3b's within-contract failures had gold in the top 20 (ranks 7 to 12). R4 had every gold clause in reach and still fixed only 3 units, while breaking 1.

**Rank metrics move further, but not beyond noise:**

| metric (vs R3b) | R4 | R4b |
|-|-|-|
| within R@1 | 0.722 -> 0.796, net +6 (13/7), p = 0.263 | same, p = 0.263 |
| within MRR | 0.828 -> 0.889, net +4, p = 0.557 | 0.885, p = 0.557 |
| corpus R@1 | 0.651 -> 0.733, net +6 (11/5), p = 0.210 | unchanged |
| corpus R@10 | 0.890 -> **0.959**, net +5 (5/0), p = 0.062, CI [+0.014, +0.137] | unchanged |
| within R@1500 tok | 0.951 -> 0.975, net +2, p = 0.500 | 0.963 |

Corpus Recall@10 is the closest to significant (5 wins, 0 losses, CI excludes 0, but p = 0.062). It is not the primary metric, and nothing is retained on it.

## Latency and input limit

**Latency** is the cross-encoder scoring time per query, measured on this machine: a 6-core / 12-thread CPU, no GPU, 6 threads, one run at a time, 94 queries per scope. The first stage is not included.

| run | scope | pairs per query | p50 added | p95 added |
|-|-|-|-|-|
| R4 | within (top 20) | 20 | **11.2 s** | **17.0 s** |
| R4 | corpus-wide (top 20) | 20 | 10.8 s | 15.2 s |
| R4b | within (every unit, 18 to 138 per contract, mean 46) | 46 | **16.1 s** | **37.7 s** |

- **CPU-only reranking is not interactive.** A single-contract question under R4 adds about 11 s at p50; R4b adds about 16 s at p50 and 38 s at p95 for the largest contracts.
- **Not a measurement artefact.** An earlier batch limited to one thread ran about 3 to 4 times slower again. That batch was discarded; none of its timings are reported.

**Input limit** (bge-reranker-base, 512 tokens per query and unit pair):

| run | pairs scored | pairs truncated |
|-|-|-|
| R4 within | 1,868 | 112 (6.0%) |
| R4 corpus-wide | 1,880 | 98 (5.2%) |
| R4b within | 4,328 | 199 (4.6%) |

- **Why truncation happens at all:** R1 units are capped at 500 tokens, so a pair overflows only when the query pushes a long unit past 512, and the tail of that unit is cut.
- **Per-unit link not checked:** I have not checked whether any individual failure traces to a truncated unit; only the pair counts above were measured.

## Absent questions: can a reranker score signal abstention? (report only, nothing adopted)

**What is measured:**
- **Signals:** within the selected contract, (1) the top-1 score and (2) the margin between the top-1 and top-2 scores.
- **Scores:** R4 and R4b use **raw reranker logits** (no sigmoid); R3b uses fused min-max scores, for reference.
- **Groups (units):** answered n = 66, redacted n = 15, absent n = 13.
- **Separation measures:** AUC is P(answered unit scores higher than absent unit). "Best threshold" maximises balanced accuracy on dev; it is reported, not tuned or adopted.

| run | signal | answered: min / median / max | redacted: min / median / max | absent: min / median / max | AUC answered > absent | best threshold: kept answered / caught absent |
|-|-|-|-|-|-|-|
| R3b (fused) | top-1 | 0.754 / 1.000 / 1.000 | 0.932 / 1.000 / 1.000 | 0.870 / 0.993 / 1.000 | 0.583 | 0.70 / 0.54 |
| R3b (fused) | margin | 0.003 / 0.234 / 0.688 | 0.037 / 0.282 / 0.553 | 0.014 / 0.088 / 0.582 | 0.657 | 0.77 / 0.62 |
| **R4 (logits)** | top-1 | -7.98 / 2.95 / 8.65 | -2.38 / 3.24 / 7.57 | -6.03 / -1.17 / 6.22 | 0.634 | 0.62 / 0.69 |
| **R4 (logits)** | **margin** | 0.02 / 3.91 / 10.88 | 0.19 / 5.26 / 8.10 | 0.05 / 1.60 / **3.93** | **0.748** | 0.48 / 1.00 |
| R4b (logits) | top-1 | -7.98 / 2.95 / 8.65 | -2.38 / 3.24 / 7.57 | -5.56 / -1.17 / 6.22 | 0.634 | 0.62 / 0.69 |
| R4b (logits) | margin | 0.02 / 3.88 / 10.88 | 0.06 / 5.26 / 8.10 | 0.05 / 1.60 / 3.93 | 0.735 | 0.47 / 1.00 |

**No signal separates absent from answered on dev.**
- **Top-1 logit:** distributions overlap heavily. The highest absent logit (6.22) sits above the median answered logit (2.95), and some answered units score as low as -7.98, below every absent unit.
- **Margin:** the most promising signal.
  - **Every absent question has a margin of at most 3.93**, while answered units reach 10.88 (median 3.91).
  - **Cost:** a margin threshold of about 4.0 abstains on all 13 absent questions but also on 52% of answered units.
  - **Reading:** absent questions rarely produce a clearly dominant unit, but many answerable questions don't either.
- **Redacted units score like answered units on both signals,** which is correct: their evidence exists and is retrieved.
- **The R3b fused score is close to useless for abstention.** Min-max normalisation pins the top unit near 1.0 for nearly every query.
- **Sample size:** 13 absent units is enough to see the overlap, not enough to set a threshold.

## Failures (labelled in `reports/failures/<run>_dev.md`)

| run | failures (within) | metadata | embedding | lexical | units |
|-|-|-|-|-|-|
| R3b (baseline) | 5 | 2 | 1 | 0 | Q009:C025, Q015:C014, Q053, Q098, Q127 (2 ranking) |
| R4 | 3 | 2 | 1 | 0 | Q025 (new), Q053, Q009:C025 |
| R4b | 4 | 2 | 1 | 1 | Q025 (new), Q053, Q009:C025, Q063 (new) |

**What the reranker changes:**
- **Fixed by R4 (within a contract):**
  - Q015:C014, the California sentence inside a 2,779-char clause.
  - Q098, a paraphrase.
  - Q127, a numeric question naming the contract.
  - Corpus-wide it fixes Q014:C017, Q098, Q102, Q110 and Q127; paraphrase is its clearest gain (corpus R@5 0.786 -> 0.929).
- **Broken by R4:**
  - Q025: the reranker prefers 1.3, which repeats "Master Supply Agreement".
  - Q072: a redacted unit, corpus-wide.
  - Q101: a paraphrase, corpus-wide.
- **The metadata class persists under every retriever and the reranker.** When a question names the agreement, a unit that repeats the title wins (Q025, Q053). Only query normalisation (R1q) has fixed these so far.
- **Q009:C025 gets worse with reranking** (rank 8 -> 13 -> 31). The query is mostly contract IDs, and the cross-encoder has nothing to work with.

## Determinism

- **Byte-identical reruns:** R3b (on the 90-question dev set), R4 and R4b were each run twice; metrics.json, per_question.jsonl and chunks.jsonl match within each pair.
- **Clean provenance:** all runs were recorded from a clean tree; R4 and R4b at `68e2345`, R3b at `a762ab9` and `dcaaaf5`.
- **Cache use:** the reruns used the normal embedding cache. Fresh-cache determinism was already shown for eight earlier configurations, and reranking is computed fresh in every run.
- **Latency:** timings vary run to run, so they live in `latency.json`, outside the determinism check.

## Recommendation

1. **Do not retain reranking.** R4 and R4b fail the rule: no significant Recall@5 gain in either scope, and one redacted loss each. Even with every gold clause inside the reranked set, the cross-encoder fixed only 3 within-contract units and broke 1. On CPU it adds 11 to 16 s per query at p50.
2. **Retrieval is close to its ceiling on this dev set.**
   - **Remaining failures:** R3b leaves 5 within-contract failures. Two are metadata, which only query normalisation fixes; one is a comparison query made of contract IDs.
   - **Next step:** further retrieval rungs (R5 alternative embedding, other rerankers) can move at most a handful of units, inside the noise band at n = 81. I recommend moving to **G0 (generation over the top 5 clauses of R3b)**, where the generation metrics in CLAUDE.md and abstention precision/recall can be measured for the first time.
3. **Abstention needs more than a retrieval score.**
   - **The best signal so far is the reranker margin** (AUC 0.75), but it would discard about half of answerable questions before catching every absent one.
   - **Proposal for G0:** record the R4 margin as a candidate pre-generation signal alongside the generation-time checks (validation order, entailment judge). Calibrate only once generation-level abstention results exist.
   - **Running the reranker for this signal alone** costs about 11 s per query on CPU. Run it only if the signal earns its place, or on a GPU.
4. **Open, for your decision:**
   - **Normalisation:** whether to retry query normalisation (R1q's rule) on R3b as a single variable. It is the only fix for the persistent metadata failures, and on R1 it gave significant R@1 and MRR gains without changing R@5.
   - **Lighter reranker:** whether to test the lighter ms-marco-MiniLM reranker (CLAUDE.md's comparison model) purely for latency.

## Addendum: R3bq and the retrieval freeze (17 Oct 2026)

**What R3bq is:** R3b plus deterministic query normalisation. It strips the selected contract's own ID, title and party names, and now also every contract ID named in the request (so both IDs of a comparison), from the within-contract query. It ran twice, byte-identical, at `e2297fc`.

| comparison vs R3b | net (W/L) | p | 95% CI |
|-|-|-|-|
| within R@5 (0.938 -> 0.975) | +3 (3/0) | 0.250 | [+0.000, +0.086] |
| corpus R@5 (0.863 -> 0.863) | 0 | 1.000 | identical by design |
| within R@1 (0.722 -> 0.759) | +3 (5/2) | 0.453 | [-0.025, +0.099] |
| within MRR (0.828 -> 0.864) | +4 (9/5) | 0.424 | [-0.004, +0.076] |
| within R@1500 tok (0.951 -> 0.988) | +3 (3/0) | 0.250 | [+0.000, +0.086] |

- **Wins:** Q015:C014 (comparison), negation Q053 (metadata) and numeric Q127 (metadata). No losses, and no redacted unit lost.

**Verdict: not retained.** It fails the retention rule, because within R@5 is not significant and the CI includes 0. It also fails the alternative criterion (a significant within R@1 or MRR gain with no Recall@5 or redacted loss): R@1 has p = 0.45 and MRR has p = 0.42. The criterion applied was the retention rule first, then the alternative; neither was met.

**Why it didn't qualify:** R3bq is directionally better everywhere and worse nowhere. It fails only because three units cannot clear the noise band at n = 81.

**Retrieval v1 is frozen as R3b.** CLAUDE.md and `metrics/baseline.json` (`retrieval_v1: true`) record this.
