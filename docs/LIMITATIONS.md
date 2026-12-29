# Parser limitations (V1, parser 2.0.0)

This parser provides citation units, not a complete legal-document model. The Phase 1
hold-out run is diagnostic only. Retrieval and generation accuracy have not yet been
measured, and Phase 2 requires approval. The parser was frozen before the five hold-outs
were rerun once; none of the findings below prompted post-hold-out code changes.

## 1. Indentation does not determine hierarchy

**Example:** In C019, page 22, the (a)-(c) list under 2.19 is attached to 2.19.2.
The current IDs are `C019:2.19.2(a)` through `C019:2.19.2(c)`, although the visual
indentation indicates the broader 2.19 parent. Numbering and its sequence determine
parentage; x coordinates are used for table detection, not clause hierarchy.

**Impact:** The clause text remains searchable, but its parent, heading path and any
future parent-context expansion can imply the wrong scope. An existing clause ID is
not proof that the legal hierarchy is correct.

**V2 fix:** Combine numbering with document-relative indentation clusters, font/style
signals and continuation geometry. Develop and validate against independent annotated
non-hold-out examples; explicitly test lists following a deeper decimal subsection.

## 2. All-caps blocks without vertical gaps remain one node

**Example:** C013's all-caps block remains a 5,872-character paragraph spanning pages
14-16, now `C013:p0009` (formerly `C013:p0020`). Without useful gaps or accepted
numbering, the fallback paragraph builder does not infer boundaries from each capitalised
line. Capitals alone are not a reliable heading signal in legal drafting.

**Impact:** Several distinct provisions can share one citation unit. Retrieval may surface
irrelevant neighbouring text, and citation-level scoring can hide a weakly localised answer.

**V2 fix:** Evaluate boundaries using font changes, sentence structure, layout and heading
classification with independently read PDF goldens. Do not split every all-caps line.

## 3. Long multi-paragraph clauses are single citation units by design

**Example:** C020 clause 4 is 5,668 characters on pages 2-3. It remains `C020:4`.
C014 clause 14 is also over 4,000 characters. The summary lists every unit over that
threshold, including hold-out C007's remaining 6,458-character `C007:Exhibit4/7`.

**Impact:** Passing a whole clause to an embedding model can truncate evidence or consume
too much retrieval context. A citation can correctly identify the clause while still
needing a short, exact quote to identify the supporting statement.

**V2 fix:** Preserve the real clause as the citation unit. Split only at the retrieval
layer and map chunk character spans back to clauses. Phase 2 will first measure the
fixed 500-token/100-overlap baseline and truncation counts; clause-aware alternatives
must earn their place through evaluation. This retrieval layer is not implemented yet.

## 4. Tables are flattened into row text, not stored as structured tables

**Example:** C025 Exhibit B's fee table on physical pages 14-15 becomes one table node,
`C025:ExhibitB/table1`, attached to Exhibit B. Regions use PyMuPDF `find_tables()`
for ruled tables plus column-gap heuristics for unruled EDGAR layouts. Clear recognised
headers yield `header: value | header: value`. Where headers are absent or ambiguous,
rows retain `label | value` rather than inventing header names. The conservative header
heuristic currently requires at least three cells, so two-column headers may remain unnamed.

**Impact:** Row text preserves readable labels and amounts, but loses explicit cell
coordinates, merged cells, column types and some multi-line associations. A line such
as `Number of lists or labels | See` can separate the reference from its continuation.
Number-like table rows are not clause numbers. Signature blocks can be recognised as
tables; adjacent tables at a page boundary can be incorrectly joined. Regions outside
the heuristics can still be missed. Character spans refer to flattened parser text,
not raw PDF byte positions or a reversible cell representation.

**V2 fix:** Retain a cell grid with page bounding boxes, header provenance, row/column
spans and explicit cross-page continuation evidence. Render retrieval text from that
structure, while citing the table node and relevant row/cell evidence. Add independent
fixtures for two-column headers, merged cells, continuations and false-positive regions.

## 5. Definition coverage and alias context remain incomplete

**Examples and patterns added:**

- C004, page 2: single-quoted parenthetical aliases such as `(‘the Manufacturer’)` and
  `(‘the Customer’)`. Single and double quotes, straight and curly, are now recognised.
  This is a general party-alias notation, not a contract-specific term list.
- C008, page 1: unparenthesised `hereinafter referred to as "MMMW"` and `"Customer"`.
  The explicit alias introducer is general and avoids treating every quoted word as a definition.
- C008, clause 1(b): `Maintenance refers to ...`. A capitalised term at the start of
  a clause/line followed by an explicit defining verb is recognised. Ordinary prose such
  as `The Customer refers to the manual ...` is excluded.
- Explicit definition bodies now continue to the next recognised definition or the
  end of their own clause, including multiple sentences. There is no 1,500-character cap.

**Remaining gaps:** Unquoted colon definitions (for example C016 Annex 1's
`IT Department:`), descriptive `X is ...` prose (C008's support-plan description),
complex nested quotes, split terms, and definitions spanning multiple clause nodes are
not comprehensively supported. An unrecognised next definition may be absorbed into the
previous body. Clause-end extension can include unrelated closing prose. Parenthetical
and hereinafter aliases use a bounded preceding-text heuristic, not entity resolution:
C004's Manufacturer context can reduce to `Vanuatu`, and Customer context can include
the preceding party. Recognising an alias name does not mean its definition text correctly
identifies the legal entity.

**Impact:** Definition expansion may omit a relevant term, include unrelated material,
or attach an incomplete entity description. It must retain the source-clause citation and
must not be treated as a reviewed contract register or trusted entity resolver.

**V2 fix:** Add definition-section/layout detection, quote-pair handling, term-boundary
annotations and address-aware party extraction. Support cross-clause definitions while
preserving all source spans. Measure coverage and false positives on independent dev
examples before enabling definition expansion by default.

## 6. Clause IDs depend on parser_version

**Example:** C013's long block changes from `p0020` to `p0009` when earlier table and
paragraph boundaries change. A roman-section fix, table detection or a schedule-title
fix can similarly change numbering keys and descendants without changing the PDF.

**Impact:** Persisting a bare clause ID across parser changes can point to a different
unit or to nothing. Old embedding indexes and gold mappings cannot silently be reused.

**V2 fix / current safeguard:** Every new parse contains `parser_version=2.0.0`.
The index-version helper hashes the parser version, complete parsed records and resolved
index configuration, and refuses missing/mixed parser versions. No FAISS index exists
yet; Phase 2 must use this helper. Consumers should identify a citation by contract,
parser version and clause ID, and verify its quote. Gold is labelled by PDF quote/page
and re-mapped on every parse for this reason: `scripts/map_gold.py` writes
`data/gold/clause_map.jsonl` with the parser version on every row, keeping
`distractor_clause_ids` (near-miss traps) separate from `gold_clause_ids` so a trap is
never scored as a hit. A later span/geometry fingerprint may support
cross-version links but must never replace quote verification.

## 7. Source cross-references can contradict printed numbering

**Example:** C022 (a hold-out) prints the section as `6.0 Inventions and Proprietary
Information` / `6.1 CRO agrees ...` (PDF page 3), and the quoted ownership text is item
(b) of 6.1 on page 4. Item (c) on page 4 refers to "paragraph 7.1(a) and (b)", a
drafting error in the source. Gold questions Q007 and Q020 were first labelled 7.1(b)
from that cross-reference and corrected to 6.1(b).

**Impact:** A system that resolves cross-references literally, or a labeller reading
the reference instead of the heading, cites a clause that does not exist (there is no
7.1 in C022). The parser is unaffected because it builds IDs from printed headings.

**V2 fix:** When cross-reference resolution is added, check every resolved target
against the parsed clause tree and report unresolvable references instead of guessing.
Gold labels use the printed heading number, never a cross-reference.

## 8. Portfolio test questions need a hold-out-only register (register built; Q134 scored 0/5)

**Example:** Q134 (test, portfolio, governing law) asks across the register. Its notes
scope it to `holdout register (C007, C011, C015, C022, C024)`.

**Impact:** Scored against the full 25-contract register, a test portfolio answer would
aggregate dev contracts, breaking the split rule.

**Status (18 Oct 2026):**

- **Hold-out register built blind.** `experiments/configs/register_holdout_v1.yaml` uses the
  same extractor, model and settings as the dev register. Its 35 rows (5 contracts x 7 fields)
  are stored in `contract_register` with `split = 'holdout'`. No hold-out value was printed,
  inspected or written outside SQLite; `evaluation/results/register_holdout_v1/` holds counts
  only (quote-check pass rate 0.971, cost $0.18).
- **Q134 is answerable by SQL** over the hold-out rows only:
  `SELECT contract_id, value, clause_id, quote FROM contract_register WHERE split = 'holdout' AND field = 'governing_law' ORDER BY contract_id`.
  All 5 hold-out contracts have a governing_law row.
- **Dev portfolio scoring exists** (`evaluation/score_register.py`, dev split only).

**Final result (18 Oct 2026, the one `--final` run; reports/FINAL_test_results.md):** Q134
scored **0 of 5** hold-out contracts. Q134 asks "which are governed by Delaware law, and what
governing law applies to each of the others", the same "subset and the rest" shape as dev
Q153. The template mapper chose governing_law with operator `list` but set `fits: false`, so
no SQL ran and the route returned insufficient_evidence. This is the §12 refusal, not a
register error: the failure happens before the register is queried, so it says nothing
about the hold-out register's values. Scored by `evaluation/portfolio_scoring.py` inside
`scripts/final_eval.py` (behind `guard_final`); results in
`evaluation/results/final_v1/portfolio/results.json`. Not fixed after the result (see §12).

## 9. Gold-set gaps open at freeze

Status of `evaluation/gold/questions.csv` after the label audits (reports/label_audit.md, reports/label_audit_full.md, reports/label_changes.md):

- **Dev portfolio questions: 3** (updated 18 Oct 2026; was 0). The nine register-count questions (Q112 to Q120) were deleted because they counted hold-out contracts and had no evidence. Q153 (governing law), Q154 (automatic renewal) and Q155 (no liability cap) were added: agent_drafted by an isolated subagent from the PDFs, approved by Ras, one evidence row per dev contract (20 each). Where a contract has no such term, its row quotes the clause the decision rests on or, failing that, the agreement title (scope only; listed in each question's notes). Three is still thin against the original target of 9.
- **Near-misses: 11 of 26 no_answer questions** (target: half).
- **Absent questions: 16 (13 dev, 3 test), 9 of them near-misses** (updated 17 Oct 2026: 9 agent-drafted absent dev questions added after a blind audit). Only `answer_type=absent` questions are used for abstention accuracy and threshold calibration; the 19 redacted no_answer questions are not. Thirteen dev questions are enough to describe score separation but still thin for calibrating a threshold; 3 test absent questions remain indicative only.
- **Negation 7 and comparison 7**, each one under the target of 8.
- **Six accepted parser warnings** (reports/parser_issues_from_gold.md): those questions' mapped clause IDs cite a neighbouring unit, so clause-level citation scoring will count them wrong until the parser is fixed.

## 10. A quote can be attached to the wrong clause of a multi-clause unit

Logged 16 Oct 2026 (generation, not parser). An evidence unit often holds several clause
nodes. The generator sometimes copies a quote correctly but cites the neighbouring clause
in the same unit. The quote check then fails ("quote not in <cited clause>"); the retry
feedback names only the cited clause, and the retry has so far either repeated the
mistake or abstained. Citations are never auto-reassigned.

Offline audit (`evaluation/quote_relocation_audit.py`, results in
`evaluation/results/quote_relocation_audit.json`, no API calls) over every stored G0.1 and
G0.2 attempt, each re-validated on the parse it ran with:

| Run | Parser | Attempts | Failed quotes | Found verbatim in another evidence clause |
|---|---|---|---|---|
| G0.1_dev | 2.0.0 | 98 | 7 | 5 quotes in 3 attempts: Q063 (attempt 0), Q143 (attempts 0 and 1) |
| G0.1_dev_rerun | 2.0.0 | 97 | 6 | 5 quotes in 3 attempts: same questions |
| G0.2_dev | 2.1.0 | 95 | 2 | 1 quote in 1 attempt: Q063 (attempt 0) |
| G0.2_dev_rerun | 2.1.0 | 95 | 3 | 1 quote in 1 attempt: Q063 (attempt 0) |

- **Q063 (redacted):** cites C019:p0003, a heading paragraph ("... Outsourcing
  Agreement / Datec Contact Details"). The quoted text with the [*****] marker is in
  C019:p0001, the gold clause.
  - In G0.1 the retry answered (partially_answered).
  - In G0.2 the retry abstained, which is G0.2's one redacted false abstention.
- **Q143:** cited ExhibitA/7 for the Year 2 fee schedule, which parser 2.0.0 had merged into
  ExhibitA/4.2. Parser 2.1.0 fixed the merge, so this case no longer occurs.

**Decision:** no change. The 8 raw attempts are 2 questions repeated across runs and
retries. In the retained configuration (G0.2, parser 2.1.0) the pattern is one question
(Q063), below the threshold of 3 set for adding retry feedback that names the clause where
the quote actually appears. Revisit if the pattern recurs on more dev questions.

## 11. Supported but wrong-source answers

Logged 17 Oct 2026 (generation and retrieval). An answer can cite a real clause on a related
subject, quote it verbatim and state it accurately, and still be wrong because that clause is
not the one that answers the question. Every deterministic check passes: quotes are
verbatim, every number is quoted, the status is consistent. The G0.3 entailment judge also
passed these answers, because it sees only the cited clauses and the clause that actually
answers the question is not among them.

| Question | Cited | Gold | Gold in the evidence? | Failure |
|---|---|---|---|---|
| Q010 (G0.2) | C004:7.3, termination effective on service | C004:1.3, six months' notice | yes (unit rank 2) | citation selection |
| Q107 (G0.1) | C010:16(a), source code kept on each AS400 | C010:10(a), software updates | yes (unit rank 3) | citation selection |
| Q143 (G0.2) | C014:ExhibitA/4.1, sell-through minimum payment | C014:ExhibitA/6.0, annual maintenance fee | no (rank 16, parser 2.1.0) | retrieval |

- **Q143** needs the gold clause retrieved. Retrieval v1 is frozen, so it stays a known miss.
- **Q010 and Q107** had the gold clause in front of the generator. A judge that sees all
  evidence units, not only the cited ones, might catch them; that is untested.
- **Status:** G0.3 (the cited-evidence judge) was not retained. Its benchmark is in
  `reports/G0_summary.md` and `evaluation/results/G0.3_offline_judge_{v1,v2}/`.

**Absent-question variant: Q125 (test, final run, 18 Oct 2026).** "What is the monthly
Service Fee payable under the C011 Maintenance Agreement in its second year?" The gold
answer is absent: the contract does not state the second-year fee. The first attempt said
so under partially_answered, and the absence rule rejected it. The retry cited C011:2.3,
quoting the $40,000 first-year fee and the clause that raises it each anniversary by the
provider's actual cost increase. It answered with that formula as partially_answered, with
the unknown percentage in missing_information. It passed every check; the grader marked
it incorrect.

- This is not wrong-source in the strict sense above: C011:2.3 is the clause that governs
  the fee. The failure is that a supported, partial answer was given where the expected
  behaviour is abstention. The supporting clause answers a neighbouring question (how the
  fee is set), not the one asked (what the fee is).
- The absence rule catches an answer that states absence under the wrong status. It does
  not catch an answer that describes a mechanism instead of the value, which is how the
  retry got through.
- It is the only test question where the system answered when it should have abstained
  (abstention recall 2 of 3). Not fixed after the result. Details:
  reports/FINAL_test_results.md, `evaluation/results/final_v1/generation/per_question.jsonl`.

## 12. Portfolio route refuses "subset and the rest" questions

V2 note (22 Dec 2026): query plans can express this shape. This section describes the V1 route, which is still available as `"mode": "baseline"`. Q153 shaped the plan design, so it is a regression check, not evidence.

Logged 18 Oct 2026 (serving layer). The portfolio mapper (prompt
`src/contract_intel/generation/prompts/portfolio_v1.md`) must set `fits: false` for questions
"needing more than one condition".

**Example:** Q153 ("Which contracts are governed by Delaware law, and what law governs each of
the others?"). The mapper chose the right template (governing_law, `list`) but set
`fits: false`, so the route returned insufficient_evidence. The register itself answers Q153
correctly (20/20 by SQL).

**Not fixed.** The only remedy is a prompt rule for this question shape, written after seeing
Q153 and checkable only on Q153 (three dev portfolio questions). Removing the rule would let
genuinely two-condition questions through, which one template cannot answer.

**Related scoring gap.** A `list` answer must be scored per contract, not as a matched set.
Diagnosis: reports/serving_parity.md.

**Confirmed on test:** Q134, the one test portfolio question, has the same shape and failed
the same way (0/5; see §8).

## Hold-out findings retained without further tuning

C007 and C015 exposed the roman-section and exhibit-heading failure classes but were
not used to develop the fixes. F001, outside the selected 25, drove roman-section work;
synthetic heading tests and C016 drove title handling. C007 still has 13 duplicate-key
warnings in Exhibit 4 plus a numbering-gap warning. C015 now has full schedule titles
but still has a duplicate clause 6 and a numbering gap. C022 retains two numbering gaps.

These are limitations for future independently developed work, not permission to tune
on the hold-outs. See [the before/after report](../reports/parse/holdout_comparison.md)
and [the full parse summary](../reports/parse/summary.md). No test-split evaluation was run.

## 13. V2: the agent, uploads and the web app (22 Dec 2026)

- **Not proven to help.** 4 answers gained, 0 lost on dev, p = 0.125, and the agent was improved using the same questions (`reports/A2_summary.md`).
- **The verifier is lenient.** It caught 1 of 8 flawed first answers.
- **A first answer can be read before it is checked.** It is marked, and withdrawn if the verifier objects, but someone may act on it in that second. On dev, 1 of 72 would have been withdrawn.
- **The verifier can reject a correct answer.** The agent then has to find it again, and if it fails the user gets an abstention where G0.2 was right. The paired comparison counts these as losses.
- **Verifier, agent and generator are the same model,** so they can share a blind spot. This was chosen to keep the architecture as the only variable.
- **Portfolio search is not exhaustive.** A question the register cannot answer is searched, so the answer is always marked partial.
- **Unknown register values make an answer partial.** The dev register has 5 unknown values. A contract that might match is named instead of being left out silently.
- **The spending limit is per process.** Two processes that spend at the same moment can pass it by the calls in flight.
- **Closing the page does not stop a first answer already being written.** It finishes, with its one retry if needed. The verifier and the agent do not start.
- **The A1 and A2 result files name only the G0.2 config hash.** Later runs also record the agent config hash. The git SHA identifies the earlier ones.
- **Uploads are less certain than the evaluated corpus.** The parser was tuned on 20 contracts, and no accuracy has been measured on other documents. Scanned PDFs are refused because there is no OCR.
- **Privacy.** The text of an upload is sent to OpenAI when a question needs it. Agent tracing is off for uploads.
- **Saved answers stay on this machine, but they are not encrypted.** `data/answer_cache.sqlite` keeps answers with their quotes, including quotes from uploads, and the searches behind them, which may repeat words from the question. The question itself is not stored. Delete the file to clear it. A repeat also returns the same mistake if the saved answer was wrong, until "Check again" replaces it.
- **Summaries are checked, not scored.** Code confirms that each quote and its numbers are in the PDF. It cannot tell whether the wording is fair or an important point is missing, and the overview and unclear points only have their numbers checked. No quality was measured.
- **A summary sends the whole PDF text to OpenAI.** The PDF and the Word file are not kept on the server.
- **The Health page can undercount spending.** A question whose reader leaves before the end is not counted, and a failed one has no known cost, although both may have cost money. Summaries are not counted at all. `data/spend.jsonl` has the real total.
- **The Health page's times include failed questions,** so quick failures make the app look faster.
- **The release check uses average cost and stored grades.** It inherits the weaknesses of the model that graded them, and it says nothing about uploads or summaries. The agent version fails it on cost, and its time was never measured on all 90 questions.
- **Not tested on a public address.** There are accounts now, but accounts and limits live in one SQLite file, so this is for one server. The known gaps are in SECURITY.md.
