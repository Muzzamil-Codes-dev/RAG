# Proposed gold label changes

Source: `evaluation/gold/questions.csv` (120 questions, 140 evidence rows), not modified.
Proposed file: `evaluation/gold/questions.proposed.csv` (identical except the rows below).
Checks run: `scripts/validate_gold.py` (schema, manifest IDs, quotes against extracted text, split rule, and the new clause-number check against the parser), plus a consistency audit of answers, categories and near-miss flags. Every clause disagreement was checked on the rendered PDF page.

Validator result on the original file: 0 schema errors, 0 duplicate IDs, 0 quotes not found (all 140 found on the labelled page), 0 split-rule violations, 7 clause-number disagreements (2 label, 5 parser; see `parser_issues_from_gold.md`).

## High-confidence changes (applied in questions.proposed.csv)

| id | field | old value | new value | reason | confidence |
|-|-|-|-|-|-|
| Q007 | evidence_clause_number | 7.1(b) | 6.1(b) | PDF page 3 heads the section "6.0 Inventions and Proprietary Information" / "6.1 CRO agrees ..."; the quoted text is item (b) of 6.1 on page 4. The contract's own cross-reference to "paragraph 7.1(a) and (b)" is a drafting error in the source, not the printed number. | high |
| Q007 | answer | Clause 7.1(b). | Clause 6.1(b). | clause_number question: the answer is the printed clause number, so it follows the field above. | high |
| Q020 | evidence_clause_number | 7.1(b) | 6.1(b) | Same quote and page as Q007. | high |

No other label problems were found: no typos, wrong pages, wrong contracts or curly-quote mismatches (quote matching normalises typography, and every quote matched on its labelled page).

## NEEDS RAS (judgement calls, not changed)

| id | field | issue | why it needs you |
|-|-|-|-|
| (all) | split | 88 dev / 32 test against the 80 / 40 target. All 32 test questions correctly use only hold-out contracts. | CLAUDE.md forbids moving dev-contract questions into test. Test needs 8 more questions written on C007, C011, C015, C022 or C024; deciding whether to also drop 8 dev questions is yours. |
| Q077-Q091 (all 15 numeric) | split / category | All 15 numeric questions are in test; dev has 0 numeric. | Dev cannot measure or tune numeric answers (the "numbers in answer appear in quotes" validator and abstention threshold are calibrated on dev). Adding dev numeric questions changes the category balance, so it is your call. |
| true: Q057, Q059, Q062, Q064, Q066, Q067, Q068, Q069, Q074, Q076; false: Q058, Q060, Q061, Q063, Q065, Q073, Q075 | near_miss | Redacted-value questions are split inconsistently: e.g. Q057 (List Price ${***}) is true but Q058 (Transfer Price ${***}) is false. | Decide one rule: is a redacted value in the right clause a near-miss or not? CLAUDE.md wants half of no_answer to be near-miss, so the rule determines which questions flip. |
| Q071, Q072 | near_miss | Marked false, but the notes describe a classic near-miss ("do not use the one-year renewal period as the initial term", "do not borrow a deadline"). | Likely true under any rule; confirm before flipping because it affects the 10/10 balance. |
| Q057, Q059, Q062, Q064, Q066, Q067, Q068, Q069, Q074, Q076 | evidence | Near-miss questions record the related clause only in `notes`; the schema forbids evidence for no_answer, so retrieval cannot be scored on whether the near clause was found. | Schema decision: allow optional evidence on no_answer (recommended), then move the source locations from notes into evidence rows. |
| Q092, Q100, Q108 | category | Labelled paraphrase, but every content word of the question appears in the quote (overlap 1.0). | They test lexical match, not paraphrase. Re-labelling as exact would put exact at 23 and paraphrase at 17, so it needs a replacement plan. |
