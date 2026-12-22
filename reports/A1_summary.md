# A1: verifier and research agent on top of G0.2 (dev, 22 Dec 2026)

One paired run on the 90 dev questions of `G0.2_dev`. Both arms share the stored first answer, so only changed answers were graded again. Run: `evaluation/results/A1_dev/`, commit b3bf218, clean tree. This is a post-final result: the test split was not touched.

| | G0.2 | A1 |
|-|-|-|
| Correct / partial / incorrect | 77 / 5 / 8 | 79 / 5 / 6 |
| Abstention precision / recall | 0.722 / 1.000 | 0.765 / 1.000 |
| False abstentions | 4 | 3 |
| Added cost | | $0.86 for 90 questions, plus $0.01 grading |

**2 gained (Q010, Q053), 0 lost. Exact McNemar p = 0.5, 95% CI for the difference [0, +0.056].**

## Verdict: not shown to help

The retention rule asks for p < 0.05 and an interval that excludes 0. Two gains and no losses meet neither, and 2 questions is also the size of the generator's run-to-run noise. No harm was seen. One run is preliminary.

## What worked

- **Q010, the wrong-source answer that G0.3 missed.** The first answer cited C004:7.3. The verifier saw that C004:1.3 covers termination at a party's option, and the agent returned the correct six months. This is what showing the verifier all the evidence was meant to do.
  This gain is not stable. Asked again live, the generator wrote a different first answer that mixed the two C004 clauses, and the verifier accepted it.
- **Q053, a retrieval miss.** The agent found the clause that says the agreement is nonexclusive.
- **No false alarms.** The verifier rejected 1 of 72 first answers, and that one was wrong.

## What did not work

- **The verifier is too lenient.** Of the 8 answers that were wrong or partial, it caught 1. It accepted Q143 (wrong fee), Q009 and Q015 (one side of a comparison reported as missing), and four answers that left out a qualifier (Q014, Q043, Q135, Q142). For Q009 and Q015 the missing clause was never retrieved, so the verifier could not have seen it.
- **The agent never concludes.** It was used on 19 questions. It answered 2 and ran into its turn or cost limit on the other 17. It never submitted "no answer" itself. All 13 absent questions still end in a correct abstention, but because the limit was reached, not because the agent decided. Watching Q130 live showed it repeating the same search, which returns new clauses each time, until it had paged through the contract.
- **Three retrieval misses remain:** Q098, Q127 and Q128.

## Next experiment (not run)

One change: tell the agent how many turns are left, and allow only `submit_answer` on the last one. It should make absent questions cheaper and turn the limit into a decision. It was suggested by these results, so its score on the same questions would be optimistic.
