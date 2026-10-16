# G0 summary: generation baseline on retrieval v1 (dev only)

17 Oct 2026. Config `experiments/configs/G0.yaml`, runs `evaluation/results/G0_dev` and
`evaluation/results/G0_dev_rerun` (git 631a6c2, clean). Test split not run.

**Status:** G0 is kept as run. Its numbers-check bug is fixed in G0.1 (same model, prompt and
retrieval); see the G0.1 section at the end, which is now the current generation baseline.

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
Superseded by `reports/G0.1_human_grading.csv`, the same 30 questions answered by G0.1.**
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
4. **Hand-grade the sample (now `reports/G0.1_human_grading.csv`, see G0.1 below)** before any correctness claim. The grader is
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

17 Oct 2026. Config `experiments/configs/G0.1.yaml` (G0 with only the validator fix), runs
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
6. **Hand-grade `reports/G0.1_human_grading.csv`** before any correctness claim. It holds the
   same 30 questions (seed 20261017) as the superseded G0 sample
   (`reports/G0_human_grading.SUPERSEDED.csv`).
7. Then G1 (parent context) and G2 (definition expansion), compared per question over two
   runs each.

Not done: no prompt or status-rule changes, no parser change, no test-split generation.
