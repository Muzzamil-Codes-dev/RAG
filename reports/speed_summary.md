# Answer speed (dev, 22 Dec 2026)

**Result: an answer can be read after a median of 1.6 s instead of 2.9 s.** The first answer is now shown while the verifier is still checking it. The time to the final, checked answer has not changed.

## Before and after

Eight dev questions, one at a time through the running server (`scripts/time_answers.py`, commit f8bfd8d, rows in `evaluation/results/answer_times/early_answer.json`). Both times come from the same request, so they are paired. Before this change, the final time was also the first moment anything could be read.

| Question | Readable (s) | Final (s) |
|-|-|-|
| Q031 | 1.62 | 2.74 |
| Q136 | 1.10 | 1.94 |
| Q060 | 1.54 | 3.07 |
| Q101 | 3.28 | 4.54 |
| Q036 | 1.24 | 2.42 |
| Q107 | 3.21 | 4.44 |
| Q032 | 1.02 | 2.10 |
| Q074 | 2.68 | 3.81 |
| **Median** | **1.58** | **2.91** |

## Accuracy

Models, prompts, evidence and rules are unchanged, so the A2 score (81 of 90) still describes the final answers, and the replay check gives 90 of 90 identical first answers.

What is new is that a reader can see an answer that is then withdrawn. In the stored A2 run, 72 of 90 first answers would have been shown early and 1 withdrawn (Q010, which was wrong). The verifier misses most flawed answers, so "still checking" is not a promise that a mistake will be caught.

## Where the time goes

| Step | Time | Source |
|-|-|-|
| Retrieval | 15 ms median, 20 ms p95 | 90 questions, local |
| First answer | 1.3 s median, 2.8 s p95 | stored G0.2 run, 90 questions |
| Verifier | 1.2 s median | 14 calls |
| Research agent, with its own check | 3.9, 4.0 and 8.2 s | 3 questions |

## Tried and not used

Small samples on stored dev answers, so these are reasons not to pursue an option, not proof.

| Option | What happened |
|-|-|
| gpt-4.1-mini as the verifier (16 calls) | Not faster, and it accepted all 8 flawed answers |
| OpenAI's fast tier at 1.75 times the price (6 pairs) | Not faster: 1.28 s median against 0.97 s |
| Verdict without a written reason (6 pairs) | 0.74 s against 0.97 s. Changes the scored system, so it needs its own config |
| No verifier on first answers | Would save about 1.2 s, and score 80 instead of 81 |

## Limits

- Questions that go to the agent (19 of 90 on dev) are not faster unless the verifier is what sent them there.
- Eight questions on one afternoon. OpenAI's response times vary by more than the differences between some options above.
