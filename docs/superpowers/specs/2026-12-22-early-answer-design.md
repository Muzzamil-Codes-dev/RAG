# Show the first answer while it is checked

Approved by the user on 22 December 2026.

## Why

An answer should be readable sooner. Where the time goes, on dev questions:

| Step | Median | Source |
|-|-|-|
| Retrieval | 15 ms | 90 questions, local |
| First answer | 1.3 s | stored G0.2 run, 90 questions |
| Verifier | 1.2 s | 14 timed calls |
| Research agent, with its own check | 3.9 to 8.2 s | 3 timed questions |

71 of 90 questions take only the first three steps. The verifier ran on 72 first answers and changed one, correctly (Q010).

## Approaches

| Option | Effect | Decision |
|-|-|-|
| Show the first answer while the verifier runs | Readable after about half the wait. The final answer is the same. | **Chosen by the user** |
| Verdict without a written reason | About 0.3 s saved (6 pairs). Changes the scored system, so it needs a new config. | Not now |
| No verifier on first answers | About 1.2 s saved, but 80 correct on dev instead of 81 | No: the check is a safety step |
| gpt-4.1-mini as the verifier | Not faster, and it caught 0 of 8 flawed answers (16 calls) | No |
| OpenAI's paid fast tier | Not faster (6 pairs), 1.75 times the price | No |

## The rule that changes

Before: an answer the verifier rejects is never shown. Now: a **first** answer that passed the quote and number checks is shown at once, marked "Still checking this". If the verifier rejects it, it is taken off the page at once and the final result says why. A researched answer is still never shown before it passes.

## Design

- `/ask/stream` sends at most one `first_answer` event, after the `generate` step and before the verifier runs. It carries the answer schema, the route and the clause headings.
- Nothing is sent early when the first answer is an abstention, for a portfolio question, or in baseline mode.
- `/ask` is unchanged. Steps and logs still hold no answer text.
- Models, prompts, evidence and rules are unchanged, so the A2 score stands and no A3 is needed.
- The page shows the early answer in the same place and layout as the final one, so nothing jumps. Its quotes can be opened. Copying waits for the check.
- `scripts/time_answers.py` measures the time to the first readable answer and to the final one, on dev questions, against a running server.
