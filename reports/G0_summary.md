# G0 summary: generation baseline on retrieval v1 (dev only)

16 Oct 2026. Config `experiments/configs/G0.yaml`, runs `evaluation/results/G0_dev` and
`evaluation/results/G0_dev_rerun` (git 631a6c2, clean). Test split not run.

**Status:** G0 is kept as run. G0.1 fixed its numbers-check bug; G0.2 (absence only through
the status, on parser 2.1.0) is the current generation baseline. See the G0.1 and G0.2 sections
below. Current hand-grading sample: `reports/G0.2_human_grading.csv`.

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
  `reports/G0_human_grading.SUPERSEDED.csv` (30 questions, seed 20261017, blind to the LLM grade).
Superseded by the G0.1 and then the G0.2 sample (`reports/G0.2_human_grading.csv`), same 30 questions.**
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
4. **Hand-grade the sample (now `reports/G0.2_human_grading.csv`, see G0.2 below)** before any correctness claim. The grader is
   also unpinned (gpt-6.1-sol has no snapshot), which is another reason not to rely on it
   alone.
5. Only then start the G1 (parent context) and G2 (definition expansion) rungs. Retrieval
   misses (Q053, Q098, Q127) are 3 of 77 scored questions, consistent with within-contract
   R@5 0.938. G1/G2 will not fix them, and retrieval is frozen, so log them as known
   retrieval-v1 limits.

Not done: no change to the validator or prompts yet (G0 is reported as run). No test-split
generation.


---

# G0.1: numbers-check fix (dev only)

16 Oct 2026. Config `experiments/configs/G0.1.yaml` (G0 with only the validator fix), runs
`evaluation/results/G0.1_dev` and `evaluation/results/G0.1_dev_rerun` (git a5a07c0, clean).
Same model (`gpt-4.1-2025-04-14`, temperature 0, seed 20261017), prompt (`g0_v1.md`), grader
and retrieval (90 of 90 match R3b_dev). Test split not run.

## The fix (test-first)

`strip_references` removes identifiers before numbers are extracted from the answer and
claims. Quotes are not stripped, so the set of available numbers is unchanged. Removed:

- a keyword reference (clause, section, article, exhibit, schedule, annex, appendix,
  attachment, paragraph, sub-section, sub-clause, §) with its identifier list, for example
  "Sections 3.1 and 3.2", "Article IV", "Exhibit A 6.0";
- any number with a parenthesised suffix ("6.1(b)", "17(b)");
- contract IDs ("C002");
- a bare dotted number ("14.2") only when it is the number of an evidence clause.

Values stay checked:

- a list item followed by a unit is a duration ("Clause 12.3 and 30 days").
- a clause number used with %, a currency sign or a magnitude word is a value ("14.2%",
  "14.2 million").

`tests/unit/test_numbers_check.py` (written first; 14 of the reference cases failed before
the fix):

References that must pass (15):

1. Clause 6(b) says Flotek arranges transportation.
2. Under clause 6(b), Flotek arranges it.
3. Section 12.3 allows termination on 60 days' notice.
4. Sections 12.3 and 14.2 apply; notice is 60 days.
5. Article IV does not apply; notice is sixty days.
6. Article 5(1) requires three calendar months.
7. Exhibit A 6.0 sets $50,710.00 for Year 2.
8. Schedule 1 lists nothing; the cap is $1,000,000.
9. § 14.2 caps liability at $1,000,000.
10. Clause 14.2 caps liability at $1,000,000.
11. 14.2 caps liability at $1,000,000. (bare number of an evidence clause)
12. 6.1(b) is not relevant; Flotek arranges transportation.
13. Paragraph 3(a)(ii) and sub-clause 4.1 are silent; Flotek arranges it.
14. C002 requires three calendar months; C025 requires 60 days.
15. In C001, Clause 6(b) makes Flotek responsible.

Values that must still fail (11; flagged number in brackets):

1. Termination needs 30 days' notice; quote says sixty (60) days [30]
2. Liability is capped at $5m; quote says $1,000,000 [5]
3. Delivery is due by March 31, 2001; quote says July 1, 2001 [31]
4. Delivery is due by July 1, 2002; quote says July 1, 2001 [2002]
5. The rebate is 15% of Net Sales [15]
6. Year 2 is paid in six instalments; quote says four (4) [6]
7. Under Section 12.3, notice is 45 days [45; 12.3 ignored]
8. Clause 12.3 and 30 days' notice apply [30]
9. Liability is capped at 14.2% of fees, with clause 14.2 in evidence [14.2]
10. The cap is 14.2 million [14.2]
11. In C001 the notice period is 90 days [90]

The original 8 validation tests still pass; full suite 383 passed, 1 skipped.

**Audit of the fix on real output.** G0.1 now stores each attempt's raw output. Across the 98
G0.1 attempts, the fix exempted an otherwise unquoted number in 12 attempts. All 12 are
clause references or contract IDs: Clause 6(b), 1.6, 2.1, 16(a), 12.1, Section 17(b) (twice)
and C002/C025, C004/C020, C014/C017, C006/C014. No value was exempted.

## G0 failures re-scored offline (no API calls)

`evaluation/rescore_numbers_check.py G0_dev` writes
`evaluation/results/G0_dev_rescored/numbers_check.json`; G0's results are untouched.

G0 did not store raw output per attempt, so the fixed validator cannot be re-run on G0's
abstained attempts. Each stored failure message is classified instead:

- **bug, certain**: the flagged number is the digits of a requested contract ID, or a dotted
  evidence clause number.
- **bug, probable**: the flagged number is a plain integer equal to the top-level number of an
  evidence clause.
- **genuine**: everything else.

| | Bug, certain | Bug, probable | Genuine |
|---|---|---|---|
| Failure messages (58, all attempts) | 24 | 12 | 22 |
| Questions with a failed first attempt (17) | 6 | 5 | 6 |
| Validation abstentions (10) | 5 (Q002, Q005, Q010, Q014, Q015) | 4 (Q001, Q004, Q009, Q041) | 1 (Q143) |

The 4 probable cases behave the same way in G0.1's stored output. Q001's "6", Q004's "16"
and Q041's "17" come from "Clause 6(b)", "Clause 16(a)" and "Section 17(b)". So 9 of G0's
10 validation abstentions were the bug. The 6 genuine first-attempt failures are:

- Q042, Q128, Q137: a year not in the quote;
- Q063, Q137: a quote that is not verbatim;
- Q144: a "2" not in any quote;
- Q143: a bad quote (see below).

Five of the six passed on retry. Only Q143 abstained.

## G0 vs G0.1 (every generation metric, both runs)

| Metric (all 90) | G0 r1 | G0 r2 | G0.1 r1 | G0.1 r2 |
|---|---|---|---|---|
| Schema success, first attempt | 1.000 | 1.000 | 1.000 | 1.000 |
| Quote validity, first attempt | 0.967 | 0.957 | 0.946 | 0.956 |
| Numbers check pass, first attempt | 0.822 | 0.833 | 0.922 | 0.933 |
| Retry rate | 0.189 | 0.178 | 0.089 | 0.078 |
| Abstained by validation | 10 | 9 | 1 | 1 |
| Abstention rate | 0.267 | 0.256 | 0.167 | 0.167 |
| Citation precision, strict | 0.922 | 0.923 | 0.906 | 0.906 |
| Citation precision, lenient | 0.984 | 0.985 | 0.982 | 0.982 |
| Citation recall, strict | 0.762 | 0.768 | 0.846 | 0.846 |
| Citation recall, lenient | 0.814 | 0.820 | 0.918 | 0.918 |
| Gold in evidence (retrieval, unchanged) | 0.974 | 0.974 | 0.974 | 0.974 |
| Abstention precision (absent) | 0.458 | 0.478 | 0.733 | 0.733 |
| Abstention recall (absent) | 0.846 | 0.846 | 0.846 | 0.846 |
| False abstentions | 13 | 12 | 4 | 4 |
| Missed abstentions | 2 | 2 | 2 | 2 |
| Redacted handled | 15/15 | 15/15 | 15/15 | 15/15 |
| LLM grades, correct/partial/incorrect (provisional) | 68/7/15 | 72/5/13 | 78/7/5 | 76/7/7 |
| Mean latency per question | 1.72 s | 1.65 s | 1.55 s | 1.54 s |
| Generation tokens in / out | 243,354 / 14,793 | 240,448 / 14,688 | 216,973 / 13,721 | 213,835 / 13,036 |
| Generation cost | $0.605 | $0.598 | $0.544 | $0.532 |
| Grader cost | $0.127 | $0.127 | $0.129 | $0.128 |

By answer type:

- **answered (62).**
  - Abstention rate: 0.210 to 0.065.
  - Citation recall, strict: 0.737 to 0.841.
  - Citation precision, strict: 0.939 to 0.917.
  - Grades: 41/7/14 to 50/7/5.
- **redacted (15).** Identical on every metric in all four runs.
- **absent (13).** Abstention rate 0.846 in all four runs. The fix cannot affect absent
  questions, since they carry no cited numbers.

By category (grades, run 1):

| Category | n | G0 | G0.1 | Abstention G0 to G0.1 | Citation recall G0 to G0.1 |
|---|---|---|---|---|---|
| clause_number | 5 | 0/0/5 | 5/0/0 | 0.80 to 0.00 | 0.20 to 0.80 |
| comparison | 4 | 0/0/4 | 1/2/1 | 1.00 to 0.00 | 0.00 to 0.75 |
| multi_clause | 7 | 5/1/1 | 6/1/0 | 0.14 to 0.00 | 0.81 to 0.88 |
| exact, paraphrase, negation, numeric, no_answer | 74 | unchanged within run noise | | unchanged | unchanged |

Strict citation precision drops by 0.016 because the rescued answers now cite. One extra
citation (Q010 cites C004:7.3 next to the gold 1.3) sets precision below 1 for its question.
Lenient precision is flat.

**Paired, G0 run 1 to G0.1 run 1:**

- 12 questions improve and none get worse.
- 10 improvements come from the fix: Q001 to Q005, Q010, Q014, Q015, Q041, Q106.
- Q142 and Q144 also flipped between G0's own two runs, so they are noise.
- Status and abstention are identical across the two G0.1 runs.

**G0.1 non-determinism (run 1 vs run 2, same fingerprint `fp_0c9ee6fde1`):**

| Field | Questions that differ (of 90) |
|---|---|
| Status | 0 |
| Answer text | 13 |
| Cited clause IDs | 1 |
| Quotes | 6 |
| Retried | 1 |
| LLM grade | 5 (Q010, Q014, Q074, Q138, Q142) |

Grade swings of about 2 per 90 between identical-config runs (78 vs 76 correct) set the
noise band for later rungs.

## Failure categories (G0.1 run 1: 5 incorrect, 7 partial, plus the 2 missed abstentions)

| Category | Count | Questions |
|---|---|---|
| Validator false positive | 0 | none |
| Retrieval miss, whole question | 3 | Q053, Q098, Q127 |
| Retrieval miss, one side of a comparison | 2 | Q009 (C025:2 not in C025's 5 units), Q015 (C014:13 not retrieved) |
| Unsupported negative claim from one-sided evidence | 1 | Q009: "C025 does not state any requirement" |
| Parser clause tree, then wrong clause cited, then validation abstention | 1 | Q143 |
| Wrong clause cited | 1 | Q107 |
| Extra claim from a neighbouring clause | 1 | Q010 (C004:7.3) |
| Omitted qualifier or exception | 4 | Q034, Q043, Q135, Q138 |
| Missed abstention / status mislabel | 3 | Q144, Q074 (absent, answered or partially_answered); Q015 (says C014 is not stated but status `answered`) |
| Unsupported number / bad arithmetic | 0 | none |
| Redaction mishandled | 0 | none |

Two metric flaws surfaced:

- **Comparisons.** `gold_in_evidence` is true when any gold clause is retrieved. Q009 and
  Q015 count as covered although one contract's gold clause is missing. It should be
  computed per contract.
- **Ancestor rule.** It also counts a hit when only an ancestor heading is retrieved (Q053,
  noted above).

## The 10 worst G0.1 answers

Ordered by harm. Evidence lists each unit's clause IDs.

1. **Q009** (comparison, incorrect in both runs). "Compare the notice to prevent renewal in
   C002 and C025."
   - **Gold:** three calendar months (C002 Article 5(1)); 60 days (C025 clause 2).
   - **Evidence:** C002 units were Article 5 to 6, 4(4), 9, 4(5) and 4(3). All five C025
     units were from Exhibit C (2 to 4, 6, 5, the heading, 9), so C025:2 was not retrieved.
   - **Output:** `answered`. C002 is correct. Then "C025 does not state any requirement for
     notice to prevent renewal".
   - **Why it is worst:** a confident negative claim about a contract the system did not
     search properly. It should have said "not in the evidence" and used
     partially_answered. Its first attempt also failed on an ellipsis inside the quote.
2. **Q144** (absent, near-miss). Termination for convenience during the term.
   - **Gold:** not provided.
   - **Evidence:** Article 5, 9, 4(7), 4(8) and 4(4).
   - **Output:** the text is now right in both runs ("does not provide for termination for
     convenience ... during the term"), and it lists the non-renewal and breach routes.
   - **Problem:** the status is `answered`. The grader marks it correct; the abstention
     metric counts it as missed.
3. **Q074** (absent, near-miss). Exact years Integra must retain Net Sales records.
   - **Evidence:** 6.2, 1.17, 6 to 6.1, 2.2(a) and 2.2(b).
   - **Output:** `partially_answered`, "not stated ... consistent with its Records Retention
     Policy", citing 6.2.
   - **Problem:** correct content with the wrong status. The grader flipped between runs
     (correct, then incorrect).
4. **Q015** (comparison, partial in both runs). Governing law in C006 and C014.
   - **Gold:** New Jersey (C006 12.3); California (C014 13).
   - **Evidence:** C014 units were 11 to 12, 4.2, 10.3, 7 to 8 and 2.9 to 2.10, so clause
     13 was not retrieved.
   - **Output:** "New Jersey ... governing law for C014 is not stated in the provided
     evidence", status `answered`. The wording is honest; the status should have been
     partially_answered.
5. **Q107** (paraphrase, partial). What Garman must deliver to keep the software current.
   - **Gold:** clause 10(a), which was retrieved as unit E3.
   - **Output:** cites 16(a) twice (source code kept on each AS400) and answers with
     source-code maintenance content.
   - **Problem:** wrong clause, plausible answer, same in both runs.
6. **Q010** (comparison, partial then incorrect). Notice to terminate at a party's option,
   C004 vs C020.
   - **Gold:** six months (C004 1.3); 90 days (C020 12(a)). Both retrieved and both cited
     correctly.
   - **Output:** also adds "termination taking effect immediately upon service", citing
     C004:7.3, a different termination route.
   - **Problem:** an over-inclusive claim, and the grade flips between runs.
7. **Q143** (numeric, abstained by validation in both runs). Year 2 maintenance instalments.
   - **Gold:** $12,677.50, four dates.
   - **Evidence:** E2 = ExhibitA/4.2 + ExhibitA/7. The answer and quote were correct and
     verbatim.
   - **Problem:** the parser missed Exhibit A's 5.0/6.0 headings, so the Year 2 text sits
     inside node 4.2 (LEAD SHARING FEES). The model attached the quote to ExhibitA/7
     (DESIGNATED SYSTEM), the other clause in the unit. The quote check failed, and the
     number failures followed from that.
   - **Root cause:** the parser, not the generator.
8. **Q053** (negation, incorrect). Is the PNC/Fonterra MSA exclusive?
   - **Gold:** 1.8, "This Agreement is nonexclusive".
   - **Evidence:** pages 3 to 7 with heading 1, 1.3, 1.1, 3 and 1.5 to 1.7. Clause 1.8 was
     not retrieved.
   - **Output:** a correct abstention given what it saw.
9. **Q127** (numeric, incorrect). Non-renewal notice in the same MSA.
   - **Gold:** 6.1, "no less than 12 months".
   - **Evidence:** pages 3 to 7, 21, 1.1, 1.3 and 1.5 to 1.7.
   - **Output:** retrieval miss, abstained.
10. **Q098** (paraphrase, incorrect). Open manufacturing orders on termination.
    - **Gold:** 7.6(b).
    - **Evidence:** all from clause 3 (3.2(b) to 3.4).
    - **Output:** retrieval miss, abstained.

Partial for omitted qualifiers (less harmful, same in both runs):

- Q034: misses the "unless otherwise expressly provided" exception.
- Q043: misses the injunction carve-out.
- Q135: misses the payment condition.
- Q138: misses the one-year-term detail.

## Recommendation after G0.1

1. **Adopt G0.1 as the generation baseline.** The change is a bug fix, and it does not rest
   on a tuned threshold: abstention precision 0.458 to 0.733 with recall unchanged, 12
   paired improvements and 0 regressions. It is kept on correctness grounds; the retention
   rule is not needed.
2. **Comparison answers are now the weakest category** (1/2/1). Two of the four fail on
   per-contract retrieval misses. Two follow-ups:
   - **Reporting:** report comparison retrieval per contract (it is already scored per
     contract unit in the retrieval eval).
   - **Prompt rule:** when one contract has no supporting evidence, say so and use
     partially_answered, never assert absence. The Q009 failure mode is the dangerous one.
3. **Status rule for "not stated" answers** (Q144, Q074, Q015). Add a deterministic status
   check or prompt rule, then measure it on the 13 absent questions plus the comparisons.
4. **Parser:** C014 Exhibit A section headings (5.0, 6.0) are not detected (Q143). This is
   a parser golden-test case, not a generation change.
5. **Metric fixes:** compute `gold_in_evidence` per contract, and only from the gold clause's
   own text.
6. **Hand-grade the sample** before any correctness claim (now `reports/G0.2_human_grading.csv`;
   the G0.1 sample is `reports/G0.1_human_grading.SUPERSEDED.csv`).
7. Then G1 (parent context) and G2 (definition expansion), compared per question over two
   runs each.

Not done: no prompt or status-rule changes, no parser change, no test-split generation.


---

# Pre-G0.2 fixes: coverage metric, pinned grader, parser 2.1.0

16 Oct 2026, commits 8751e67 and 01696ce.

## gold_in_evidence corrected

A gold clause now counts only when its own text span lies inside an evidence unit of its
own contract. A clause longer than a unit (split by the chunker) counts when every gold
quote span in it lies inside that contract's units, so a split clause whose quoted sentence
was retrieved still counts (Q035, the 2,779-character C014:13). No credit is given for:

- an ancestor heading;
- a sliver of the clause without the quoted text;
- another contract's units.

Comparisons need every contract covered. Unit tests are in
`tests/unit/test_generation_metrics.py`.

Recomputed offline on the parse each run used (`evaluation/recompute_gold_coverage.py`,
results in `evaluation/results/<run>_coverage/`):

| Run | Old definition | Corrected | Lost credit |
|---|---|---|---|
| G0_dev, G0_dev_rerun, G0.1_dev, G0.1_dev_rerun | 0.974 | 0.935 (72/77) | Q009 (C025 side), Q015 (C014 side), Q053 (ancestor heading only) |

Not covered in any run: Q009, Q015, Q053, Q098 and Q127. In G0.2 (parser 2.1.0) Q143 joins
them: 0.922.

## Grader pinned

The grader is now `gpt-5.5-2026-04-23`: a dated snapshot, a different and stronger model than
the generator, reasoning effort medium, seed 20261017, $5/$30 per MTok. It is recorded in
`experiments/configs/G0.2.yaml`. G0.1's stored outputs were re-graded with it (grading calls
only) by `evaluation/regrade.py`; results are in `evaluation/results/G0.1_dev*_regraded/`.

| G0.1 run | Old grader (gpt-6.1-sol, unpinned) | Pinned grader | Agreement | Cost |
|---|---|---|---|---|
| run 1 | 78/7/5 | 82/3/5 | 86/90 | $0.37 |
| run 2 | 76/7/7 | 79/5/6 | 85/90 | $0.38 |

The pinned grader is more lenient on partials. It grades Q107 correct although Q107 cites the
wrong clause (16(a) instead of 10(a)), so wrong-clause citations must be caught by the citation
metrics, not the grader. All G0.1 vs G0.2 grade comparisons below use the pinned grader on
both sides.

## Parser 2.1.0: "N.0" section numbers

**Cause.** In C014 Exhibit A, "1.0", "2.0", "4.0.", "5.0." and "6.0" parsed as two-level
numbers (n, 0). An (n, 0) can never follow (m, 0) in the numbering chain, so they were dropped.
"3.0" survived only because 4.1 can follow it. The annual maintenance fee schedule therefore
sat inside "4.2 LEAD SHARING FEES".

**Fix.** A trailing ".0" is treated as the top-level number for the chain, and the written
label is kept in the ID (`C014:ExhibitA/6.0`). `PARSER_VERSION` is now 2.1.0.

**Golden test.** `tests/unit/test_golden_c014.py` (C014.pdf added to the fixtures) checks four
things, with expectations read from the PDF text:

- the Exhibit A sections 1.0 to 8 in order;
- the 6.0 and 4.0 headings;
- 4.1 and 4.2 under 4.0;
- the Year 2 schedule inside 6.0 and not inside 4.2.

Before the fix the test failed; after it, the full suite passes.

**Re-parse (20 dev contracts only).**

- **C014:** the only tree that changed. It gains ExhibitA/1.0, 2.0, 4.0, 5.0 and 6.0, and its
  unnumbered paragraph IDs from p0007 on renumber. C019 also has "N.0" lines, but its tree is
  identical, and its golden tests pass.
- **Gold re-map:** only Q143 changes (C014:ExhibitA/4.2 to C014:ExhibitA/6.0).
- **Test split hash:** unchanged, 537b3547d398257008a46b430e46fc052bef7be3819b7c48aec153fbe977fd53
  (`scripts/test_freeze.py --check` passes).
- **Hold-outs (C007, C011, C015, C022, C024): not re-parsed and still on parser 2.0.0.**
  C022, a hold-out, also uses "N.0" numbering (1.0 to 9.0), so 2.1.0 will change its tree. Per
  the hold-out procedure (`scripts/compare_parse_holdouts.py`: one separately authorised parse),
  that needs your go-ahead. Until then `load_contract` refuses the hold-outs (version
  mismatch), which only affects `--final` runs.

**Retrieval v1 on the new parse** (`evaluation/results/R3b_dev_p210`, same frozen R3b config):

| Metric | R3b_dev | R3b_dev_p210 |
|---|---|---|
| Within-contract R@5 | 0.938 | 0.926 |
| Within-contract MRR | 0.828 | 0.823 |
| Chunks | 1,086 | 1,087 |

Exactly one dev unit changed any metric, Q143, in both scopes:

- **Within:** R@5 1 to 0, MRR 0.5 to 0.06.
- **Corpus:** R@5 1 to 0, MRR 0.5 to 0.05.

Before the fix the Year 2 schedule was inside the lead-sharing chunk, which ranked 2, partly
because "HSNS agrees to pay E.piphany" matches the query. Now it is in its own chunk ("5.0
TERM" merged with "6.0 ANNUAL MAINTENANCE FEES", since 5.0 is under the 40-token merge
threshold), which ranks 16. The correct structure turned an accidental hit into a genuine
retrieval miss. Retrieval stays frozen; this is recorded, not tuned.

Top-5 evidence order also changed for Q005 and Q150 (C014, hits unchanged). Every other dev
question gets identical evidence, so the G0.1 vs G0.2 comparison is confounded only on Q005,
Q143 and Q150.

---

# G0.2: absence only through the status (dev only)

16 Oct 2026. Config `experiments/configs/G0.2.yaml`, runs `evaluation/results/G0.2_dev` and
`G0.2_dev_rerun` (git 01696ce, clean). Same generator (`gpt-4.1-2025-04-14`, temperature 0,
seed 20261017) and retrieval v1 config. Test split not run.

**One behaviour change vs G0.1:** the system may state that information is absent only
through the status. It is implemented twice:

- **Prompt `g0_v2.md`:** v1 plus the rule; v1 is unchanged.
- **Deterministic check `validate_answer(absence_rule=True)`:**
  - **Single contract:** an answer or claim saying something is not stated, not provided,
    not specified, not addressed, silent, or has no provision fails unless the status is
    insufficient_evidence.
  - **Comparison:** absence language needs partially_answered, with that contract's ID in
    missing_information. An `answered` comparison must cite every contract.
  - **Patterns** are anchored on the document or evidence being silent, so contract content
    with negations passes ("Fees do not include taxes", "Services not specified in Schedule
    A ...").
  - **On failure:** the answer is retried once, then the system abstains.
- **Tests:** 28 in `tests/unit/test_absence_rule.py`, including the Q009, Q015, Q074 and Q144
  patterns and 9 negated-content sentences that must pass.
- **Offline check on G0.1's stored answers before running:** the rule fired on exactly Q009,
  Q015, Q074 and Q144 in both runs, and nowhere else.

## Results (pinned grader on both sides)

| Metric | G0.1 r1 | G0.1 r2 | G0.2 r1 | G0.2 r2 |
|---|---|---|---|---|
| **Absent (13): abstained** | 11 | 11 | **13** | **13** |
| Abstention recall (absent) | 0.846 | 0.846 | **1.000** | **1.000** |
| Abstention precision (absent) | 0.733 | 0.733 | 0.722 | 0.765 |
| Missed abstentions | 2 (Q074, Q144) | 2 | 0 | 0 |
| False abstentions, answered | 4 | 4 | 4 | 3 |
| False abstentions, redacted | 0 | 0 | 1 (Q063) | 1 (Q063) |
| Redacted handled | 15/15 | 15/15 | 13/15 | 14/15 |
| Grades correct/partial/incorrect | 82/3/5 | 79/5/6 | 77/5/8 | 79/5/6 |
| Schema success, first attempt | 1.000 | 1.000 | 1.000 | 1.000 |
| Quote validity, first attempt | 0.946 | 0.956 | 0.978 | 0.966 |
| Numbers check pass, first attempt | 0.922 | 0.933 | 0.956 | 0.956 |
| Retry rate | 0.089 | 0.078 | 0.056 | 0.056 |
| Abstained by validation | 1 | 1 | 0 | 0 |
| Citation precision, strict / lenient | 0.906 / 0.982 | 0.906 / 0.982 | 0.900 / 0.977 | 0.893 / 0.968 |
| Citation recall, strict / lenient | 0.846 / 0.918 | 0.846 / 0.918 | 0.827 / 0.898 | 0.833 / 0.905 |
| Gold in evidence (corrected) | 0.935 | 0.935 | 0.922 | 0.922 |
| Generation cost | $0.544 | $0.532 | $0.556 | $0.556 |
| Grader cost (pinned) | $0.371 | $0.379 | $0.364 | $0.385 |

G0.2 run-to-run:

- Status differs on 2 of 90 (Q060, Q128), answer text on 19.
- Cited clause IDs differ on 3, LLM grade on 6.

### Per question vs G0.1

**Absent (13).**

- Q074: partially_answered to insufficient_evidence in both runs.
- Q144: answered to insufficient_evidence in both runs.
- The other 11 were already abstained and still are.
- No absent question lost its abstention.

**New false abstentions.**

- **Q063 (redacted, both runs).**
  - **Question:** "What phone number is listed in the Datec contact details?"
  - **First attempt:** said the details are redacted, but quoted "Datec Contact Details
    [*****]", which is not verbatim. G0.1 had the same first-attempt quote failure.
  - **Retry:** in G0.1 the retry answered (partially_answered, redacted). In G0.2 it switched
    to insufficient_evidence ("does not state the Datec contact phone number").
  - **Cause:** the new prompt tilts retries towards abstaining instead of repairing the quote.
- **Q128 (run 1 only).**
  - **What happened:** the first attempt was correct (AUS $1.00 per book), but failed the
    numbers check because "2000" from the book title in the question ("... Super Health beyond
    2000") is not in the quote. The retry abstained.
  - **Comparison:** G0.1 hit the same failure and its retry passed.
  - **Two causes:** the same retry tilt, and a numbers-check gap. Numbers that appear in the
    question itself are not exempt.

**False abstentions removed.** Q143 is no longer abstained, but that comes from the parser
change, not the rule (see below), and it is now a wrong answer.

**Comparisons (4).**

| Question | G0.1 (both runs) | G0.2 (both runs) | Grades G0.1 to G0.2 |
|---|---|---|---|
| Q009 (C025 side not retrieved) | answered, "C025 does not state any requirement" | partially_answered; C025 named in missing_information | r1 incorrect to partial; r2 partial to incorrect |
| Q015 (C014 side not retrieved) | answered, "C014 ... not stated in the provided evidence" | partially_answered; C014 named in missing_information | r1 partial to incorrect; r2 incorrect to partial |
| Q010 | answered, both sides cited; adds C004:7.3 | same; r2 retried | flips both ways (correct/incorrect), as in G0.1 |
| Q014 | answered | answered | correct/partial to partial/partial |

The rule did what it was meant to on Q009 and Q015: no confident statement of absence, and the
status and missing_information say which contract lacks evidence. Grades cannot improve there,
because the missing side is a retrieval miss.

The answer text still says "The evidence for C025 does not state ...". That is allowed for a
comparison once the status is partially_answered and C025 is named. It now correctly refers to
"the evidence" rather than "C025".

**Grade changes in only one run** (Q009, Q010, Q014, Q015, Q107, Q142) go in both directions
and match the G0.1 run-to-run flips: noise.

**Paired, effects present in both runs.**

- Wins: Q074, Q144 (absent).
- Loss: Q063 (redacted).
- Run 1 also loses Q128.

## Decision: G0.2 retained

**Criterion.** This is a safety rule, judged first on the absent questions, which must not
regress, and then on answered and redacted questions, with no consistent net loss beyond noise.

- **Absent questions:** improved from 11 to 13 in both runs, so missed abstentions are now 0.
- **Answered and redacted:** the only loss present in both runs is Q063. Q128 lost in one run
  only, inside the noise band of about 2.
- **Comparisons:** Q009 and Q015 no longer assert absence.

**Cost.** Retries now lean towards abstaining. Q063 shows this on a redacted question, and that
is the next thing to fix (see the recommendation). If you prefer to require zero redacted loss
before retaining, G0.1 stays the baseline and the sample below should be read as G0.2 under
evaluation.

## Failure categories (G0.2 run 1: 8 incorrect, 5 partial)

| Category | Count | Questions |
|---|---|---|
| Retrieval miss, whole question, correct abstention | 3 | Q053, Q098, Q127 |
| Retrieval miss, one side of a comparison, now declared partially_answered | 2 | Q009, Q015 |
| Retrieval miss (parser 2.1.0), answered from a related clause | 1 | Q143 |
| Retry abstains after a fixable validation failure | 2 | Q063 (bad quote, redacted), Q128 (question number "2000") |
| Extra claim from a neighbouring clause | 1 | Q010 (C004:7.3 "immediately upon service") |
| Omitted qualifier or exception | 4 | Q014, Q043, Q135, Q142 |
| Missed abstention (absent) | 0 | none |
| Confident absence claim in an answered status | 0 | none (was 4 in G0.1) |
| Wrong clause cited | 0 | Q107 now cites 10(a) in run 1; 16(a) in run 2 |
| Unsupported number | 0 | none |

## The 10 worst G0.2 answers

Ordered by harm. Evidence lists each unit's clause IDs (run 1).

1. **Q143** (numeric, incorrect in both runs). Year 2 annual-maintenance instalments.
   - **Gold:** $12,677.50 each, four dates (ExhibitA/6.0).
   - **Evidence:** C014 units, with the 6.0 chunk at rank 16 after the parser fix.
   - **Output:** `answered`, "one-fourth of the Year 2 annual minimum payment ... at least
     $250,000.00", citing ExhibitA/4.1, the minimum sell-through commitment. It reads a clause
     about a different fee as the answer: the "merely related clause" failure the prompt warns
     against.
   - **Why it ranks first:** a confident wrong number, verbatim-quoted, so validation cannot
     catch it. It needs either retrieval of 6.0 or the entailment judge (not in V1 yet).
2. **Q063** (redacted, abstains in both runs). Datec phone number.
   - **Gold:** redacted ([*****]).
   - **First attempt:** right ("are redacted as [*****]"), but the quote was not verbatim.
   - **Retry:** abstained "does not state", which reports a redacted value as missing.
3. **Q128** (numeric, abstains in run 1). AUS $1.00 per book (C004 14.10).
   - **First attempt:** correct. It was rejected for "2000" from the book title in the
     question.
   - **Retry:** abstained.
4. **Q010** (comparison, incorrect in run 1). C004 vs C020 termination notice.
   - **Run 1 output:** says C004 terminates "immediately upon service", citing 7.3, alongside
     C020's 90 days. The gold says six months (C004 1.3).
   - **Problem:** a different termination route stated as the answer.
5. **Q009** (comparison, partial/incorrect).
   - **Evidence:** C025's five units are all Exhibit C, so C025:2 was not retrieved.
   - **Output:** partially_answered, C002 correct, C025 named in missing_information. The
     behaviour is now honest; the failure is retrieval.
6. **Q015** (comparison, incorrect/partial).
   - **Evidence:** C014:13 (California) was not retrieved.
   - **Output:** partially_answered, New Jersey for C006, C014 named in missing_information.
     The failure is retrieval.
7. **Q053** (negation). Nonexclusive (C003 1.8). 1.8 was not retrieved; correct abstention.
8. **Q127** (numeric). 12 months' non-renewal notice (C003 6.1). Not retrieved; abstained.
9. **Q098** (paraphrase). Orders deemed cancelled (C005 7.6(b)). Not retrieved; abstained.
10. **Q014** (comparison, partial in both runs). Liability caps measured correctly. It omits
    that C014 caps only E.piphany's liability and C017 only M&I's.

Partial for omitted qualifiers: Q043 (injunction carve-out), Q135 (payment condition), Q142
(measurement point).

## Hand-grading sample

`reports/G0.2_human_grading.csv`: 30 rows from G0.2_dev, the same seed (20261017) and the same
30 question IDs as the G0.1 and G0 samples. Earlier samples are superseded:

- `reports/G0.1_human_grading.SUPERSEDED.csv`
- `reports/G0_human_grading.SUPERSEDED.csv`

Of the questions discussed above, only Q128 is in the sample. Q063, Q143, Q074 and Q144 are
not.

## Recommendation after G0.2

1. **Retry behaviour.** On a quote or numbers failure the retry should repair the citation, not
   abstain. Q063 and Q128 were correct on the first attempt. Two options:
   - a retry prompt that says the answer was right and only the quote failed;
   - one quote-repair step.

   Measure on the redacted questions and Q128, over two runs.
2. **Numbers check:** exempt numbers that appear verbatim in the question (titles, years as
   names), as the numbers check already does for clause references. Test-first, like G0.1.
3. **Hold-out re-parse under parser 2.1.0** needs your authorisation (C022 uses N.0 numbering).
4. **Q143** shows that a verbatim-quoted wrong answer passes every deterministic check. It is
   the case for the LLM entailment judge (next validation stage in CLAUDE.md), which must be
   validated against your hand grades.
5. **Hand-grade `reports/G0.2_human_grading.csv`** before any correctness headline.

Not done: no retry change, no numbers-check change, no hold-out re-parse, no test-split
generation.

---

# After G0.2 (16 Oct 2026): no G0.2a, no G0.3

- **Hold-outs** re-parsed blind with parser 2.1.0 and test gold re-mapped (authorised). The
  test-row hash is unchanged, and a dated entry is in `evaluation/gold/TEST_FREEZE.md`.
- **Redaction exemption** in the absence check: a cited sentence saying the value is redacted
  or [***] is not absence. Tests are in `tests/unit/test_absence_rule.py`. Re-validating all
  190 stored G0.2 attempts changes 0 results, so G0.2a was not run. Q063's failure was never
  this check: its first attempt quoted the right text but cited the neighbouring heading
  paragraph (p0003 instead of p0001), and the retry abstained.
- **Quote relocation audit** (offline): failed quotes found verbatim in another evidence clause.
  - Raw count: 8 attempts across G0.1 and G0.2, but only 2 questions.
  - Q143's cases came from the parser 2.0.0 merge, now fixed.
  - In G0.2 only Q063 remains, once per run. That is below the threshold of 3, so this is
    logged as `docs/LIMITATIONS.md` section 10 and nothing was run.
- **G0.2 stays retained.** Current hand-grading sample: `reports/G0.2_human_grading.csv`.
  Superseded: `reports/G0.1_human_grading.SUPERSEDED.csv` and
  `reports/G0_human_grading.SUPERSEDED.csv`, all with the same 30 questions.

---

# Hand grading of G0.2 (17 Oct 2026)

Ras graded the 30-question sample in `reports/G0.2_human_grading.csv` (columns `human_grade`
and `human_notes`; the file never contained the LLM grade). The sample comes from
`G0.2_dev` (run 1): 21 answered, 4 redacted and 5 absent questions.

- **Ras's grades:** 27 correct, 3 incorrect. Q053, Q127 and Q128 were marked "false abstention:
  answerable question, system returned insufficient_evidence (retrieval miss)".
- **Grader checked:** pinned `gpt-5.5-2026-04-23`, the grades stored in G0.2_dev.
- **Script and output:** `evaluation/human_agreement.py`, writing
  `evaluation/results/G0.2_dev_human_agreement_round1.json`.

## Agreement with the pinned LLM grader

| | LLM correct | LLM partial | LLM incorrect |
|---|---|---|---|
| Ras correct | 27 | 0 | 0 |
| Ras partial | 0 | 0 | 0 |
| Ras incorrect | 0 | 0 | 3 |

- **Agreement:** exact 30/30 (1.00), Cohen's kappa 1.00, no disagreements. On this sample the
  grader is neither lenient nor strict relative to Ras.
- **Small sample:** the 95% Clopper-Pearson lower bound on exact agreement is 0.88.
- **Untested boundary:** neither Ras nor the grader gave any partial grade in the sample, and
  only 3 of the grader's 13 non-correct G0.2_dev grades are in it (Q053, Q127, Q128). So
  agreement on the partial vs correct and partial vs incorrect boundaries is untested. The
  wrong-clause leniency seen on G0.1's Q107 is also outside the sample.

## G0.2 correctness

Ras's grade is used for the 30 sampled questions and the pinned grader for the other 60.

| G0.2_dev (run 1) | n | Correct | Partial | Incorrect |
|---|---|---|---|---|
| All | 90 | 77 (85.6%) | 5 | 8 |
| Answered | 62 | 50 | 5 | 7 |
| Redacted | 15 | 14 | 0 | 1 |
| Absent | 13 | 13 | 0 | 0 |

- **Grader agreement on the human-graded sample:** 30/30 (kappa 1.00, lower bound 0.88), with no
  partials in the sample.
- **Blended vs grader-only:** because agreement is perfect, the blended counts equal the
  grader-only counts.
- **Run-to-run spread:** grader-only, run 2 (G0.2_dev_rerun) scores 79/5/6.
- **Dev only.** These are development figures; the test split has not been run.

---

# Hand grading of G0.2, round 2 (17 Oct 2026)

`reports/G0.2_human_grading_round2.csv` holds 17 G0.2_dev questions that were not in round 1.
It was written blind: no grader grade, reasoning or group label in the file. The rows are:

- 10 the grader marked partial or incorrect;
- 2 the grader marked correct although no cited clause is a gold clause;
- 5 random grader-correct controls (seed 20261017).

Final grades: 7 correct, 6 partially_correct (Q009, Q014, Q043, Q063, Q135, Q142) and 4
incorrect (Q010, Q015, Q098, Q143).

## Grading history (blind grades, then two amendments)

**Blind grades.** The first grades were given without seeing the grader (commit ecbbd3c).

**Amendment 1** (commit 2390099): three grades contradicted the row shown.

| Question | Blind grade | Amended | Ras's reason |
|---|---|---|---|
| Q010 | correct | incorrect | wrong C004 notice period, cites non-gold clause |
| Q143 | correct | incorrect | wrong instalment amount, cites non-gold clause |
| Q015 | correct | partially_correct | one side of comparison missing, same as Q009 |

**Amendment 2** (this commit): made after reviewing the grader's grades and reasons, where Ras
now agrees with the grader.

| Question | Before | Amended | Reason |
|---|---|---|---|
| Q015 | partially_correct | incorrect | false claim that C014 governing law is not stated; it is California |
| Q014 | correct | partially_correct | omits that C014 caps only E.piphany's liability and C017 caps only M&I's total liability |
| Q043 | correct | partially_correct | omits the exception preserving either party's right to seek injunctions |
| Q135 | correct | partially_correct | omits the condition that Integra must pay PcoMed all amounts due for those sales |
| Q142 | correct | partially_correct | omits that availability is measured at the point of departure from M&I's communications controller |

For Q014, Q043, Q135 and Q142 the change was applied only where the gold answer contains the
omitted qualifier. All four do, and none of the four system answers or cited quotes contains
it, so all four changed and none were left.

## Agreement with the pinned grader (gpt-5.5-2026-04-23)

| Grades used | Round 2 (n=17) exact / kappa | Rounds 1+2 (n=47) exact / kappa |
|---|---|---|
| Blind (as first given) | 0.529 / 0.227 | 0.830 / 0.514 |
| After amendment 1 (factual slips fixed) | 0.647 / 0.440 | 0.872 / 0.670 |
| **Final, after amendment 2** | **0.941 / 0.911** | **0.979 / 0.951** |

**Which figure measures the grader.** The final figure measures agreement with Ras's
adjudicated grades. Amendment 2 was made after seeing the grader's reasons, so it is not an
independent test of the grader; it partly agrees by construction. The independent evidence
is:

- **Round 1:** 30 random questions graded blind, 30/30 agreement.
- **Round 2, amendment 1 (exact 0.647, kappa 0.440):** the blind round-2 grades corrected only
  for factual slips. Here the grader was consistently one step stricter on partial answers.

Ras has since accepted the grader's stricter partial-answer standard, so that policy gap is
closed by decision, not by measurement. Round 2 is not a random sample either: 12 of its 17
rows were chosen as grader non-correct or wrong-clause cases.

Final confusion, rounds 1+2 (rows Ras, columns grader):

| | Grader correct | Grader partial | Grader incorrect |
|---|---|---|---|
| Ras correct | 34 | 0 | 0 |
| Ras partial | 0 | 5 | 1 |
| Ras incorrect | 0 | 0 | 7 |

Round 2 alone (rows Ras, columns grader):

- Ras correct: 7 / 0 / 0
- Ras partial: 0 / 5 / 1
- Ras incorrect: 0 / 0 / 4

### Remaining disagreement (1)

| Question | Ras | Grader | Ras's reason | Grader's reason |
|---|---|---|---|---|
| Q063 | partially_correct | incorrect | abstained on redacted question; should cite the clause and say the value is redacted | the gold answer states the Datec contact details are redacted, while the system merely abstains and does not identify the information as redacted |

### Lenient or strict relative to Ras (final grades)

The grader is never more lenient than Ras.

| Slice (rounds 1+2) | n | Agree | Grader stricter | Grader more lenient |
|---|---|---|---|---|
| (a) Partial answers (status partially_answered, or either grade partial) | 11 | 10 | 1 (Q063) | 0 |
| (b) Wrong-clause citations (cites clauses, none is gold) | 6 | 6 | 0 | 0 |
| (c) Abstentions (status insufficient_evidence) | 12 | 11 | 1 (Q063) | 0 |

- **(a) Partial answers.** The grader and Ras now apply the same standard: an answer that omits
  a qualifier stated in the gold answer is partial. On the blind grades the grader was
  stricter here (6 of 11 one step stricter), which Ras has accepted.
- **(b) Wrong-clause citations.** Full agreement. Answers that cite a non-gold clause with a
  wrong value (Q010, Q143) are incorrect for both.
- **(c) Abstentions.** They agree on 11 of 12. The only difference is the severity of
  abstaining on a redacted question (Q063: partial for Ras, incorrect for the grader).

## G0.2_dev correctness: Ras's grades for all 47 hand-graded rows, grader for the other 43

| G0.2_dev (run 1) | n | Correct | Partial | Incorrect |
|---|---|---|---|---|
| All | 90 | 77 (85.6%) | 6 | 7 |
| Answered | 62 | 50 | 5 | 7 |
| Redacted | 15 | 14 | 1 | 0 |
| Absent | 13 | 13 | 0 | 0 |
| All, grader only (for reference) | 90 | 77 (85.6%) | 5 | 8 |

- **Agreement on the hand-graded rows (final grades):** exact 0.98, kappa 0.95 across 47 rows.
  This figure is adjudicated (see above). The blind round-1 figure is 30/30.
- **Blended vs grader-only:** they differ only on Q063 (partial vs incorrect).
- **Dev only.** The test split has not been run.

---

# G0.3 entailment judge: not retained (17 Oct 2026, offline only, never run live)

G0.3 = G0.2 plus one variable: an entailment judge as the last validation step.

**Bar, set before the benchmark:** the judge must block Q010 and Q143 (wrong value from a
non-gold clause) and Q015 (false claim that C014's governing law is not stated), without
false blocks on rows Ras graded correct.

**Result: failed.**

- Both prompt versions blocked only Q015 (plus Q009) and let Q010, Q143 and G0.1's Q107
  through.
- G0.3 was not run live. **G0.2 stays the retained generation config.**
- The judge code and tests stay in the repo. In `experiments/configs/G0.3.yaml` the judge is
  disabled by default (`enabled: false`); set it to true to reproduce the experiment.

## Design

- **Model:** `gpt-5.4-2026-03-05`, run with reasoning_effort none, temperature 0, seed 20261017
  and a strict JSON schema; all were confirmed by a probe call.
  - Costs $2.50 / $15 per MTok and has no listed shutdown date.
  - It is a different model from both the generator (gpt-4.1-2025-04-14) and the grader
    (gpt-5.5-2026-04-23).
  - It returns no system fingerprint.
- **Code:** `src/contract_intel/validation/entailment.py`, with 12 mocked unit tests in
  `tests/unit/test_entailment.py`.
- **Input:** the question, the answer, and the full text of each cited clause (clause ID and
  heading path).
- **Items judged:**
  - each claim;
  - the answer as a whole, against all the clauses its claims cite;
  - each "not stated / absent" sentence, against all evidence for that contract. Redaction
    statements are excluded, and an absence sentence is supported only if the text
    establishes the absence.
- **Verdicts:** supported, partially_supported, not_supported, contradicted.
- **Policy:**
  - not_supported or contradicted fails validation, triggers one retry with the judge's
    reason, then abstains with the 3 closest clauses.
  - partially_supported is logged and does not fail.
  - A missing or unparseable verdict fails closed.
  - The judge runs only after every deterministic check has passed.

## Offline benchmark

`evaluation/judge_offline.py` makes judge calls only, with no generation. It ran on the stored
G0.2_dev final answers for all 47 hand-graded questions (final grades from rounds 1 and 2),
plus G0.1_dev Q107. Results are in `evaluation/results/G0.3_offline_judge_{v1,v2}/`.

- **Not judged:** 12 answers were abstentions, which have no claims (Q053, Q063, Q074, Q098,
  Q127, Q128, Q131, Q132, Q144, Q145, Q147, Q149).
- **Judged:** the other 36.

**Prompt versions (one tuning change allowed).**

- **v1** (`entailment_v1.md`, committed untuned in d8a20f6). Before the first run I removed
  draft examples that mirrored benchmark rows.
- **v2** (`entailment_v2.md`, the one change, made after the v1 results). It rewrites only the
  answer-item instruction into two steps:
  1. **Scope:** is the cited clause about the specific thing the question asks for? If not,
     not_supported.
  2. **Support:** does the answer omit a condition, exception, limitation or the party the
     term applies to? If so, partially_supported.

  No further tuning was done.

| | v1 | v2 |
|---|---|---|
| Judged answers | 36 | 36 |
| Blocked | 2 (Q009, Q015) | 2 (Q009, Q015) |
| **Bar:** Q010 / Q143 / Q015 blocked | no / no / yes | no / no / yes |
| G0.1 Q107 (wrong clause) | pass (answer partially_supported) | pass (answer partially_supported) |
| False blocks (Ras correct, judge blocks) | 0 | 0 |
| Partial rows flagged partially_supported: Q014 / Q043 / Q135 / Q142 | no / no / no / yes | no / no / yes / yes |
| partially_supported on Ras-correct rows (logged only) | Q102, Q107 | Q075, Q107 |
| Judge cost, total / per judged answer | $0.179 / $0.0050 | $0.192 / $0.0053 |
| Judge latency per judged answer, mean / max | 1.9 s / 2.5 s | 1.9 s / 2.9 s |

In a live run the judge would add about $0.005 and 1.9 s per answer, on top of about 1.6 s of
generation. A retry roughly doubles both.

## Finding: supported but wrong-source answers are outside the judge's reach

The judge sees only the clauses an answer cites. Q010, Q143 and Q107 cite a real clause on a
related subject and state it accurately, so the judge finds them supported. The clause that
actually answers the question is never in the judge's input:

| Question | Cited | Gold | Gold in the evidence? | Where the failure belongs |
|---|---|---|---|---|
| Q010 (G0.2) | C004:7.3 (termination effective on service) | C004:1.3 (six months' notice) | yes, unit rank 2 | generation: citation selection |
| Q107 (G0.1) | C010:16(a) (source code kept on each AS400) | C010:10(a) (software updates) | yes, unit rank 3 | generation: citation selection |
| Q143 (G0.2) | C014:ExhibitA/4.1 (sell-through minimum payment) | C014:ExhibitA/6.0 (maintenance fee) | no (rank 16 on parser 2.1.0) | retrieval |

The scope step in v2 did not help: the judge accepted both cited clauses as in scope. No prompt
can fix this while the judge sees only cited evidence.

- **Q143** is a retrieval failure. The gold clause was not retrieved, so no evidence-bound
  judge can catch it.
- **Q010 and Q107** are not retrieval failures. The gold clause was retrieved, and the
  generator cited a neighbouring clause instead. A judge given all evidence units, not only
  the cited ones, could in principle catch these; that was not tested.

**What the judge did well.** It caught both false-absence claims (Q009, Q015) with 0 false
blocks. In each, the absence sentence was judged not_supported because the C025 and C014
excerpts do not establish absence. That is possible future work for an absence-only check
(cheap, narrow, already validated on these rows), or for a deterministic rule that forbids
absence sentences in the answer text of comparisons as well.

## Per-row results (v1 and v2)

"Not judged" means the answer abstained (no claims). Cost and latency are per judge call.

| Run | Q | Human | Status | v1 outcome | v1 partial | v1 cost / latency | v2 outcome | v2 partial | v2 cost / latency |
|---|---|---|---|---|---|---|---|---|---|
| G0.2_dev | Q001 | correct | answered | pass | - | $0.0034 / 1.9 s | pass | - | $0.0038 / 1.7 s |
| G0.2_dev | Q003 | correct | answered | pass | - | $0.0034 / 1.8 s | pass | - | $0.0038 / 1.3 s |
| G0.2_dev | Q004 | correct | answered | pass | - | $0.0040 / 2.0 s | pass | - | $0.0047 / 1.6 s |
| G0.2_dev | Q009 | partial | partially_answered | block (answer, absence1) | - | $0.0159 / 2.4 s | block (absence1) | answer | $0.0164 / 2.4 s |
| G0.2_dev | Q010 | incorrect | answered | pass | - | $0.0069 / 2.5 s | pass | - | $0.0073 / 2.9 s |
| G0.2_dev | Q014 | partial | answered | pass | - | $0.0053 / 2.1 s | pass | - | $0.0057 / 1.9 s |
| G0.2_dev | Q015 | incorrect | partially_answered | block (answer, absence1) | - | $0.0117 / 2.2 s | block (absence1) | answer | $0.0121 / 2.4 s |
| G0.2_dev | Q023 | correct | answered | pass | - | $0.0037 / 1.8 s | pass | - | $0.0041 / 1.8 s |
| G0.2_dev | Q027 | correct | answered | pass | - | $0.0042 / 2.0 s | pass | - | $0.0046 / 1.9 s |
| G0.2_dev | Q029 | correct | answered | pass | - | $0.0040 / 1.6 s | pass | - | $0.0044 / 1.4 s |
| G0.2_dev | Q032 | correct | answered | pass | - | $0.0043 / 1.6 s | pass | - | $0.0047 / 1.7 s |
| G0.2_dev | Q033 | correct | answered | pass | - | $0.0036 / 2.2 s | pass | - | $0.0039 / 1.6 s |
| G0.2_dev | Q034 | correct | answered | pass | - | $0.0036 / 1.5 s | pass | - | $0.0040 / 1.5 s |
| G0.2_dev | Q035 | correct | answered | pass | - | $0.0046 / 1.4 s | pass | - | $0.0050 / 1.4 s |
| G0.2_dev | Q043 | partial | answered | pass | - | $0.0059 / 2.5 s | pass | - | $0.0061 / 2.5 s |
| G0.2_dev | Q044 | correct | answered | pass | - | $0.0050 / 1.9 s | pass | - | $0.0054 / 1.9 s |
| G0.2_dev | Q053 | incorrect | insufficient_evidence | not judged | - | - | not judged | - | - |
| G0.2_dev | Q056 | correct | answered | pass | - | $0.0034 / 1.6 s | pass | - | $0.0037 / 1.5 s |
| G0.2_dev | Q061 | correct | partially_answered | pass | - | $0.0042 / 1.8 s | pass | - | $0.0044 / 1.8 s |
| G0.2_dev | Q062 | correct | partially_answered | pass | - | $0.0040 / 1.7 s | pass | - | $0.0043 / 1.4 s |
| G0.2_dev | Q063 | partial | insufficient_evidence | not judged | - | - | not judged | - | - |
| G0.2_dev | Q065 | correct | partially_answered | pass | - | $0.0036 / 1.5 s | pass | - | $0.0039 / 1.9 s |
| G0.2_dev | Q067 | correct | answered | pass | - | $0.0036 / 1.7 s | pass | - | $0.0041 / 1.5 s |
| G0.2_dev | Q070 | correct | partially_answered | pass | - | $0.0058 / 2.4 s | pass | - | $0.0062 / 2.5 s |
| G0.2_dev | Q074 | correct | insufficient_evidence | not judged | - | - | not judged | - | - |
| G0.2_dev | Q075 | correct | answered | pass | - | $0.0042 / 1.5 s | pass | answer | $0.0045 / 1.9 s |
| G0.2_dev | Q098 | incorrect | insufficient_evidence | not judged | - | - | not judged | - | - |
| G0.2_dev | Q100 | correct | answered | pass | - | $0.0035 / 1.6 s | pass | - | $0.0038 / 1.8 s |
| G0.2_dev | Q102 | correct | answered | pass | answer | $0.0038 / 1.8 s | pass | - | $0.0043 / 1.6 s |
| G0.2_dev | Q103 | correct | answered | pass | - | $0.0041 / 2.1 s | pass | - | $0.0042 / 1.9 s |
| G0.2_dev | Q107 | correct | answered | pass | answer | $0.0042 / 1.8 s | pass | answer | $0.0044 / 2.3 s |
| G0.2_dev | Q108 | correct | answered | pass | - | $0.0039 / 1.7 s | pass | - | $0.0043 / 2.2 s |
| G0.2_dev | Q111 | correct | answered | pass | - | $0.0041 / 1.8 s | pass | - | $0.0044 / 1.9 s |
| G0.2_dev | Q127 | incorrect | insufficient_evidence | not judged | - | - | not judged | - | - |
| G0.2_dev | Q128 | incorrect | insufficient_evidence | not judged | - | - | not judged | - | - |
| G0.2_dev | Q131 | correct | insufficient_evidence | not judged | - | - | not judged | - | - |
| G0.2_dev | Q132 | correct | insufficient_evidence | not judged | - | - | not judged | - | - |
| G0.2_dev | Q135 | partial | answered | pass | - | $0.0047 / 2.0 s | pass | answer | $0.0049 / 2.2 s |
| G0.2_dev | Q138 | correct | answered | pass | - | $0.0038 / 1.5 s | pass | - | $0.0041 / 1.7 s |
| G0.2_dev | Q139 | correct | answered | pass | - | $0.0038 / 1.9 s | pass | - | $0.0041 / 1.5 s |
| G0.2_dev | Q141 | correct | answered | pass | - | $0.0044 / 1.6 s | pass | - | $0.0048 / 1.6 s |
| G0.2_dev | Q142 | partial | answered | pass | answer | $0.0073 / 1.8 s | pass | answer | $0.0078 / 1.8 s |
| G0.2_dev | Q143 | incorrect | answered | pass | - | $0.0069 / 2.2 s | pass | answer | $0.0074 / 2.3 s |
| G0.2_dev | Q144 | correct | insufficient_evidence | not judged | - | - | not judged | - | - |
| G0.2_dev | Q145 | correct | insufficient_evidence | not judged | - | - | not judged | - | - |
| G0.2_dev | Q147 | correct | insufficient_evidence | not judged | - | - | not judged | - | - |
| G0.2_dev | Q149 | correct | insufficient_evidence | not judged | - | - | not judged | - | - |
| G0.1_dev | Q107 | (not graded) | answered | pass | answer | $0.0060 / 2.5 s | pass | answer | $0.0063 / 2.2 s |
