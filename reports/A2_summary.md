# A2: the agent keeps its last turn for a conclusion (dev, 22 Dec 2026)

One change from A1: the agent is told how many turns are left, and its last affordable turn offers only `submit_answer`. Two runs, commit 8d070ba, clean tree: `evaluation/results/A2_dev/` and `A2_dev_rerun/`. The test split was not touched.

| | G0.2 | A1 | A2 | A2 rerun |
|-|-|-|-|-|
| Correct / partial / incorrect | 77 / 5 / 8 | 79 / 5 / 6 | 81 / 5 / 4 | 81 / 5 / 4 |
| Gained / lost against G0.2 | | 2 / 0 | 4 / 0 | 4 / 0 |
| Exact McNemar p | | 0.5 | 0.125 | 0.125 |
| 95% CI for the difference | | [0, 0.056] | [0.011, 0.089] | [0.011, 0.089] |
| False abstentions | 4 | 3 | 1 | 1 |
| Abstention precision / recall | 0.722 / 1.000 | 0.765 / 1.000 | 0.867 / 1.000 | 0.867 / 1.000 |
| Agent runs that ended in a decision | | 2 of 19 | 18 of 19 | 18 of 19 |
| Cost of the 19 agent questions | | $0.52 | $0.41 | $0.41 |

Both runs gave the same grade and the same path on every question.

## Verdict: promising, below the bar

The retention rule needs an interval that excludes 0 **and** p < 0.05. A2 meets the first and not the second: with no losses, the exact test needs 6 gains, and there are 4. It is kept as the current agent because it is better and cheaper than A1, not because it is proven against G0.2.

## What changed

- **Q098 and Q127** are now answered correctly. In A1 the agent ran out of turns on both.
- **All 13 absent questions** end in the agent's own "no answer", not in a limit.
- **Still wrong:** Q128 (stops on cost), Q063 (redacted value reported as not found), and Q015 and Q143 (accepted by the verifier).

## How to read this

- **The score is optimistic.** The change was chosen after reading A1's failures on these same questions. Only new questions could confirm it, and the test split is spent.
- **The two runs are not independent of the first answers.** Both reuse the stored G0.2 answers and the 71 verdicts from A1, and re-run only the 19 agent questions. They show that the agent is stable, not that the whole system is. Asked live, Q010 has produced a different first answer that the verifier wrongly accepted (`reports/A1_summary.md`).
- **The verifier is now the weak part.** It still catches 1 of 8 flawed first answers. More agent work cannot fix answers that never reach the agent.
