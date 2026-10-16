# G0 summary: generation baseline on retrieval v1 (dev only)

17 Oct 2026. Config `experiments/configs/G0.yaml`, runs `evaluation/results/G0_dev` and
`evaluation/results/G0_dev_rerun` (git 631a6c2, clean). Test split not run.

## Setup

- Retrieval: frozen retrieval v1 (R3b). Top 5 units per contract, checked against R3b_dev
  before any API call (90 of 90 match). Comparison questions get 5 units per contract.
  Portfolio questions are skipped (they are SQL over the register), leaving 90 dev questions:
  62 answered, 15 redacted, 13 absent.
- Generator: OpenAI `gpt-4.1-2025-04-14`, Chat Completions, strict JSON schema (the clause_id
  enum is the evidence clause IDs, enforced by the server), temperature 0, seed 20261017.
  Chosen because it is OpenAI's newest non-reasoning model with a dated snapshot and strict
  structured outputs (shutdown 14 Jan 2027). Current flagships (gpt-6.x) are reasoning models
  and reject temperature 0.
- Validation: schema, every claim cited, quote is a normalised substring, numbers in the
  answer appear in a cited quote, status consistency. One retry with the failure list, then
  abstain with the 3 closest clauses. No LLM judge.
- Grader: `gpt-6.1-sol` (reasoning effort medium; no dated snapshot exists, so the grader is
  not pinned). Prompt `grader_v1.md`. **LLM grades are provisional until Ras hand-grades
  `reports/G0_human_grading.csv` (30 questions, seed 20261017, blind to the LLM grade).**
- Prompt `g0_v1.md`, sha256 d3e87958...

## Cost and tokens

| Run | Gen tokens in / out | Gen cost | Grader cost | Wall time |
|---|---|---|---|---|
| G0_dev | 243,354 / 14,793 | $0.605 | $0.127 | 387 s |
| G0_dev_rerun | 240,448 / 14,688 | $0.598 | $0.127 | 388 s |

About $0.0067 per question for generation including retries; mean latency 1.7 s per
question. One system fingerprint in both runs (`fp_0c9ee6fde1`). Every call ended with
`stop`; no refusals, no truncation, schema success 100% on the first attempt.

## Results (run 1; run 2 in brackets where it differs)

Deterministic metrics, which do not depend on the grader:

| Metric | Overall | answered (62) | redacted (15) | absent (13) |
|---|---|---|---|---|
| Schema success, first attempt | 1.000 | 1.000 | 1.000 | 1.000 |
| Quote validity, first attempt | 0.967 | 0.973 | 0.941 | 1.000 |
| Numbers-quoted check pass, first attempt | 0.822 | 0.758 | 1.000 | 0.923 |
| Retry rate | 0.189 (0.178) | 0.242 | 0.067 | 0.077 |
| Abstained by validation | 10 (9) | 10 | 0 | 0 |
| Citation precision (strict / lenient) | 0.922 / 0.984 | 0.939 / 0.980 | 0.867 / 1.000 | n/a |
| Citation recall (strict / lenient) | 0.762 / 0.814 | 0.737 / 0.769 | 0.867 / 1.000 | n/a |
| Abstention rate | 0.267 (0.256) | 0.210 | 0.000 | 0.846 |

Abstention on absent questions (positives = 13 absent): recall 0.846 (11 of 13) in both
runs; precision 0.458 (0.478), because 13 (12) answerable questions were abstained on.
Redacted questions: 15 of 15 say the value is redacted and cite the gold clause; none
abstained.

By category (LLM grades, provisional; correct / partial / incorrect):

| Category | n | Grades | Abstention rate | Citation recall |
|---|---|---|---|---|
| exact | 16 | 15 / 1 / 0 | 0.00 | 0.94 |
| paraphrase | 14 | 11 / 2 / 1 | 0.07 | 0.86 |
| numeric | 12 | 7 / 3 / 2 | 0.17 | 0.75 |
| no_answer (13 absent + 15 redacted) | 28 | 27 / 0 / 1 | 0.39 | 0.87 |
| multi_clause | 7 | 5 / 1 / 1 | 0.14 | 0.81 |
| clause_number | 5 | 0 / 0 / 5 | 0.80 | 0.20 |
| negation | 4 | 3 / 0 / 1 | 0.25 | 0.75 |
| comparison | 4 | 0 / 0 / 4 | 1.00 | 0.00 |

Overall LLM grades: 68 / 7 / 15 (run 2: 72 / 5 / 13). Not a headline until the human grades
agree with them.

## Main finding: the numbers check is the largest failure source, and it is a validator bug

`numbers_in` extracts every digit run, so clause references ("Clause 6(b)", "Section 17(b)",
"Article 5") and contract IDs ("C002" becomes "002") count as numbers that must appear in a
cited quote. They almost never do. That one check accounts for 9 of the 13 false
abstentions in run 1 (the tenth validation abstention, Q143, is a bad quote) and for every
clause_number and comparison failure:

- clause_number 0 of 5 correct: four abstained by validation; the fifth (Q003) passed only
  because the retry dropped the clause number, so the answer no longer answers the question.
- comparison 0 of 4 correct: every answer names the contract IDs it compares.
- Q041 (multi_clause): the question itself says "Section 17(b)".

54 of the 58 validation failure messages across all attempts were "number not quoted". The generator
was mostly right; validation threw away correct answers. The fix is narrow: exclude clause
numbers that match an evidence clause ID, and contract IDs, from the numbers check. It must
come with unit tests, and the real hallucinated-number cases must still be caught.

## Failure categories (run 1, the 23 questions not graded correct, plus Q074)

| Category | Count | Questions |
|---|---|---|
| Validator false positive (clause numbers, contract IDs) | 10 | Q001, Q002, Q003, Q004, Q005, Q009, Q010, Q014, Q015, Q041 |
| Retrieval miss (gold clause text not in the 5 units) | 3 | Q098, Q127, Q053 (see note) |
| Bad quote (not verbatim; table text) | 1 | Q143 |
| Missed abstention (near-miss absent) | 2 | Q144 (status answered), Q074 (partially_answered, graded correct) |
| Wrong clause cited | 1 | Q107 |
| Omitted qualifier or exception (partial) | 5 | Q034, Q043, Q135, Q138, Q142 |
| Extra claim beyond the question (partial) | 1 | Q106 |
| Unsupported claim / wrong number | 0 | none: no answer stated a value that was not in a cited quote |
| Redaction mishandled | 0 | none |

Note on Q053: `gold_in_evidence` is true only through the ancestor rule (clause 1's heading
was retrieved; 1.8 itself was not). The model saw no nonexclusivity text, so this is a
retrieval miss. `gold_in_evidence` therefore overstates coverage when only an ancestor
heading is retrieved; it should count a hit only when the gold clause's own text is inside
a unit.

## The 10 worst answers

Ordered by harm: confident wrong answers first, then lost answers.

1. **Q144** (no_answer, absent, near-miss). "How much notice must a party give to
   terminate this agreement for convenience, without cause, during the term?" Gold: not
   provided. Evidence: C002 Article 5, Article 9, Article 4(7), 4(8), 4(4). Output
   `answered`: "three calendar months before the expiration of the then current Term ...
   There is no provision for termination for convenience during the Term", citing
   Article5(1) (the non-renewal notice). The text half-admits the absence but the status
   says answered. Run 2 rewrote the text correctly but kept `answered`.
2. **Q074** (no_answer, absent, near-miss). "What exact number of years must Integra
   retain the Net Sales records?" Gold: not stated. Output `partially_answered`: not stated,
   retained "consistent with its Records Retention Policy", citing C006:6.2. The content is
   right, but the status should be insufficient_evidence. This is a missed abstention by
   the metric; the grader marked it correct.
3. **Q107** (paraphrase). "What does Garman have to deliver to keep the licensed software
   current?" Gold: 10(a) (corrections, bug fixes, Improvements, new releases, updated
   manuals). 10(a) was unit E3. The model cited 16(a) twice (source code kept on each AS400)
   and answered with source-code escrow content. Wrong clause, plausible-looking answer.
4. **Q003** (clause_number). "Which clause allocates product-registration documentation
   fees and costs to the Customer?" Gold: Clause 2.1. The first attempt said 2.1 and was
   rejected ("2.1" not in the quote). The retry dropped the clause number: "The contract
   allocates ... to the Customer." It cites C004:2.1 but never names it.
5. **Q143** (numeric). Year 2 maintenance instalments for HSNS. Gold quote (Exhibit A 6.0)
   states $12,677.50 and four dates. The unit was retrieved (E2, ExhibitA/4.2 + ExhibitA/7).
   Both attempts quoted a table row that is not a verbatim substring of the parsed text, so
   every number then failed. Abstained by validation.
6. **Q053** (negation). "Does the master supply agreement establish an exclusive supply
   relationship between PNC and Fonterra?" Gold 1.8: "This Agreement is nonexclusive ...".
   The units were C003 pages 3 to 7 with heading 1, 1.3, 1.1, 3, and 1.5 to 1.7; 1.8 was
   not included. The model correctly abstained on what it saw; this is a retrieval miss.
7. **Q098** (paraphrase). "What becomes of open manufacturing orders if the supply deal
   ends?" Gold 7.6(b): active Production Orders "deemed to have been cancelled by FUSION".
   All 5 units were from clause 3 (3.2(b) to 3.4). Retrieval miss; correct abstention given
   the evidence.
8. **Q127** (numeric). Non-renewal notice under the Premier Nutrition / Fonterra MSA.
   Gold 6.1: "no less than 12 months prior". The units were pages 3 to 7, 21, 1.1, 1.3 and
   1.5 to 1.7. Retrieval miss; the party names in the query probably pulled in the preamble and
   definitions (the failure R0q/R3bq normalisation targeted).
9. **Q009** (comparison). Non-renewal notice in C002 versus C025. Gold: three calendar
   months (Article 5(1)) and 60 days (clause 2), both retrieved. Both attempts were rejected
   for "002" and "025" (contract IDs). Abstained by validation. The same mechanism hit Q010,
   Q014 and Q015.
10. **Q001** (clause_number). "Which clause states who arranges transportation of the
    Terpene Product?" Gold 6(b), retrieved as unit E1. Rejected for "6", then "001" and "6".
    Abstained by validation. The same mechanism hit Q002, Q004, Q005 and Q041.

## Non-determinism (run 1 vs run 2, same fingerprint, temperature 0, fixed seed)

| Field | Questions that differ (of 90) |
|---|---|
| Final status | 1 (Q015: abstained by validation, then partially_answered) |
| Answer text | 15 (mostly rewording: Q022 "Delaware law governs" vs "governed by the laws of the state of Delaware") |
| Cited clause IDs | 2 (Q015, Q144) |
| Quotes | 7 |
| Retried | 1 (Q042) |
| LLM grade | 5 (Q015, Q106, Q138, Q142, Q144) |

Every grade change follows a change in the generator output; no grade changed on
identical output. Two of them (Q138, Q142) changed only in the quoted spans while the
answer text was identical, so the grader is sensitive to claim wording. Net effect on
headline counts: correct 68 to 72, abstention precision 0.458 to 0.478. Single-run
differences of about 4 questions on 90 are therefore noise, which matters when judging G1
and G2 against G0: compare paired per-question outcomes over two runs, not one run.

## Recommendation

1. **Fix the numbers check before anything else** (validator bug, not a new rung). Exclude
   tokens that are clause references matching an evidence clause number, and contract IDs
   named in the request. Keep catching invented amounts, durations and dates; add unit
   tests for both sides, using Q001, Q009, Q041 and a hallucinated "45 days" case. Rerun G0
   as G0.1 (twice). Expected recovery: up to 10 questions (9 abstained by validation plus Q003),
   clause_number and comparison in particular. This is a correctness fix, so it does not
   need the retention rule; but report G0.1 against G0 per question so it is visible.
2. **Status consistency for near-miss absent questions** (Q144, Q074): add a validation
   check or prompt rule. If the answer says the item is not stated, the status must be
   insufficient_evidence. Measure it on the 13 absent questions. With only 13, any change of
   1 or 2 is within noise, so treat this as a correctness rule, not a tuned threshold.
3. **Fix `gold_in_evidence`** to require the gold clause's own text in a unit, not an
   ancestor heading.
4. **Hand-grade `reports/G0_human_grading.csv`** before any correctness claim. The grader is
   also unpinned (gpt-6.1-sol has no snapshot), which is another reason not to rely on it
   alone.
5. Only then start the G1 (parent context) and G2 (definition expansion) rungs. Retrieval
   misses (Q053, Q098, Q127) are 3 of 77 scored questions, consistent with within-contract
   R@5 0.938. G1/G2 will not fix them, and retrieval is frozen, so log them as known
   retrieval-v1 limits.

Not done: no change to the validator or prompts yet (G0 is reported as run). No test-split
generation.
