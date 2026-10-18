# Final test-split results (the one `--final` run)

Run once on 18 Oct 2026 with `uv run python scripts/final_eval.py --final`, as a detached process with a status file. Exit code 0, 6 minutes (08:17 to 08:23). Nothing was changed after the results were seen, and the run will not be repeated. Raw outputs are in evaluation/results/final_v1/ (retrieval/, generation/, portfolio/, summary.json).

## Run record

| Item | Value |
|-|-|
| git SHA | e7cd0eb1ffc6da0a7657a9f96059776585d31e59, clean tree (git_dirty false in both run.json files) |
| Test freeze | SHA-256 537b3547d398257008a46b430e46fc052bef7be3819b7c48aec153fbe977fd53, checked before launch (match) and again by guard_final |
| Parser | 2.1.0 (all 5 hold-outs) |
| Index version | parser-2.1.0-f1467bf4ce9f2ba842729f7f5826f3c183f6049f602c802e2e61673c2592de3e (test corpus: the 5 hold-outs) |
| Retrieval config | R3b, config hash 9fc4369cfed1f89d0d0c196ccbf096bf0d122e6647dbec47a2c8a038cef2cfb4 |
| Generation config | G0.2, config hash b78195ea8013be9811dba7110e9fde4ab64368c2e4661cda65dc08faa32e09bf, prompt SHA-256 35ee0f6d... |
| Embedding | BAAI/bge-base-en-v1.5, revision a5beb1e3e68b9ab74eb54cfd186867f64f240e1a |
| Generator | gpt-4.1-2025-04-14, temperature 0, seed 20261017, absence rule on, no judge |
| Grader | gpt-5.5-2026-04-23 (pinned) |
| Questions | 52 test: 51 generated (44 answered, 4 redacted, 3 absent) plus 1 portfolio (Q134) |

The pre-flight record (config file hashes, model IDs) is in data/runs/final_v1_preflight.json, which is gitignored.

## Retrieval (R3b)

| Metric | Dev (R3b_dev_p210) | Test (final_v1) |
|-|-|-|
| Scored units, within / corpus | 81 / 73 | 51 / 45 |
| Within-contract R@5 | 0.926 | 0.935 |
| Within-contract MRR | 0.823 | 0.903 |
| Within-contract R@1 | 0.722 | 0.830 |
| Within-contract R@10 | 0.963 | 1.000 |
| Corpus-wide R@5 | 0.849 | 0.963 |
| Corpus-wide R@10 | 0.877 | 0.978 |
| Corpus-wide MRR | 0.750 | 0.787 |
| Full recall@5, multi-clause (within) | 1.000 | 0.857 |

Test misses (within top 5): Q017 (gold at rank 8), Q092 (rank 8), Q096 (rank 9). Q121's third gold clause (C024:p0001, the preamble) is at rank 6. On test, "corpus-wide" means the 5 hold-outs, not 20 contracts, so corpus-wide test numbers are not comparable to dev corpus-wide numbers: the search space is a quarter of the size.

## Generation (G0.2)

Grades are from the pinned LLM grader on both splits. On dev, Ras hand-graded 47 rows, which changes the dev total to 77 / 6 / 7. The grader-only dev column is shown here so that it compares like for like with test.

| Metric | Dev (G0.2_dev, 90) | Test (final_v1, 51) |
|-|-|-|
| Correct / partial / incorrect | 77 / 5 / 8 (85.6%; Wilson 95% CI 0.77 to 0.91) | 45 / 2 / 4 (88.2%; CI 0.77 to 0.95) |
| answered | 50 / 5 / 7 of 62 | 39 / 2 / 3 of 44 |
| redacted | 14 / 0 / 1 of 15 (handled 13/15) | 4 / 0 / 0 of 4 (handled 4/4) |
| absent | 13 / 0 / 0 of 13 | 2 / 0 / 1 of 3 |
| Citation precision (strict) | 0.900 | 1.000 |
| Citation recall (strict) | 0.827 | 0.931 |
| Quote validity, first attempt | 0.978 | 0.983 |
| Gold clause in evidence | 0.922 | 0.938 |
| Schema success, first attempt | 1.000 | 1.000 |
| Retry rate | 5.6% | 3.9% |
| Abstention precision (absent only) | 0.722 (13 of 18) | 0.400 (2 of 5) |
| Abstention recall (absent only) | 1.000 (13 of 13) | 0.667 (2 of 3) |
| False abstentions (answerable questions) | 4 | 3 |
| Missed abstentions (absent questions answered) | 0 | 1 |

The two confidence intervals overlap almost completely. Test correctness is consistent with dev, not better than it.

### Every non-correct test answer

| Question | Type | Grade | What happened | Failure class |
|-|-|-|-|-|
| Q017 | answered, exact | incorrect | Gold clause C007:V(D) at retrieval rank 8, outside the top 5; the generator abstained | Retrieval miss, false abstention (safe failure) |
| Q092 | answered, paraphrase | incorrect | Gold clause C007:V(B) at rank 8; abstained | Retrieval miss, false abstention (safe failure) |
| Q096 | answered, paraphrase | incorrect | Gold clause C022:8.3 at rank 9; abstained | Retrieval miss, false abstention (safe failure) |
| Q125 | absent, no-answer | incorrect | The first attempt said the value was not stated under partially_answered, so the absence rule rejected it. The retry gave a formula from C011:2.3 ($40,000 plus cost increases) as partially_answered, which passed validation. Gold: the second-year fee is not in the contract | Missed abstention (dangerous: an answer where none exists) |
| Q121 | answered, multi-clause | partial | Correct end date and notice period, but the effective date was omitted: its clause (C024:p0001) was at rank 6 | Partial retrieval, omitted detail |
| Q123 | answered, clause-number | partial | Correct clause 5.4 and cap, but the carve-outs were omitted | Omitted qualifier (as on dev) |

All three false abstentions are retrieval misses where the generator correctly declined to answer from the evidence it had. That is the same pattern as dev Q053, Q098 and Q127. The only dangerous test failure is Q125.

Grader note: Q121's stored grade reason ends in garbled text that the grader returned after a well-formed first sentence. The grade itself (partial) matches that first sentence and the gold. It is recorded here and was not re-graded.

## Portfolio: Q134

0 of 5 hold-out contracts correct. The route returned insufficient_evidence. The template mapper chose field governing_law with operator list, but set fits=false, so no SQL ran. This is the same failure as dev Q153 (LIMITATIONS §12, the "subset and the rest" question shape). That limitation was recorded on dev and deliberately not fixed, and the test result confirms it. Q134 is answerable by SQL over the blind hold-out register (LIMITATIONS §8). The route fails at template selection, not in the register.

## Cost and latency

| | Dev (G0.2_dev) | Test (final_v1) |
|-|-|-|
| Generation | $0.556 (90 questions) | $0.348 (51) |
| Grading | $0.364 | $0.216 |
| Portfolio | (not in G0.2_dev) | $0.001 |
| Total | $0.920 | $0.565 (dry-run estimate $0.52) |
| Latency per question, mean | 1,576 ms | 1,376 ms |
| Latency p50 / p95 / max | | 1,110 / 2,578 / 3,475 ms |

Latency is the per-question generation-and-validation time recorded by generation_eval; retrieval is not included. The retrieval step for the whole test split took 120 s wall clock, including model loading and indexing.

## Caveats (read before quoting any number)

- **Small test set.** There are 51 generated questions over 5 contracts. One question moves correctness by 2 points. The dev and test correctness intervals overlap; neither split shows that the system is better on unseen contracts.
- **Abstention on test rests on 3 absent questions** (LIMITATIONS §9). Precision 0.40 and recall 0.67 are indicative only. They come from one missed abstention (Q125) and three retrieval-driven false abstentions.
- **The grader was validated on dev only.** That validation was 47 human grades: round 1 30/30, round 2 blind 0.53. No test answer was hand-graded. The grader is stricter than the human on omitted qualifiers, and it has missed a wrong-clause answer before (Q107 in G0.1). Test citation precision of 1.0 is a deterministic metric against gold clause IDs, not a grader judgement.
- **Corpus-wide test metrics cover 5 contracts, not 20.** They are not comparable to dev corpus-wide metrics.
- **Q134 is one portfolio question.** It shows the known template-refusal limitation and nothing about portfolio accuracy in general.
- **Dev grades shown are grader-only** for like-for-like comparison. The reported dev figure with Ras's hand grades is 77 / 6 / 7.
