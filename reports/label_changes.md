# Gold label changes

Applied to `evaluation/gold/questions.csv` under Ras's decisions of 15 Oct 2026 (items 1, 4, 5, 7). Every new or changed quote was matched against the extracted text by `scripts/validate_gold.py` (0 quote errors) and checked on the rendered PDF page. `evaluation/gold/questions.proposed.csv` is superseded by this file.

New columns: `requires` (`redaction`) and `evidence_kind` (blank = evidence, `distractor` = near-miss trap clause, loaded as `distractor_evidence`).

## Applied

### Clause numbers (decision 1)

| id | field | old | new | reason | confidence |
|-|-|-|-|-|-|
| Q007 | evidence_clause_number | 7.1(b) | 6.1(b) | C022 p3 prints "6.1"; the "7.1(a) and (b)" cross-reference is a source drafting error (docs/LIMITATIONS.md §7) | high |
| Q007 | answer | Clause 7.1(b). | Clause 6.1(b). | follows the clause number | high |
| Q020 | evidence_clause_number | 7.1(b) | 6.1(b) | same quote and page | high |

### Near-miss rule (decision 4)

Rule as applied: **near_miss = a separate clause tempts a wrong answer.** Whether the true value is blacked out is tracked independently by `requires=redaction`, so a question can be both. This wording replaces my earlier "a redacted value is not a near-miss": the text showed that Q069, Q070, Q072 and Q076 are redacted *and* have trap clauses, and only this wording matches every approved flip.

| id | field | old | new | confidence |
|-|-|-|-|-|
| Q057, Q059, Q062, Q064, Q067, Q068 | near_miss | true | false | high (redacted, no trap clause) |
| Q070, Q072 | near_miss | false | true | high (trap: insurance limits 7.5.1; renewal term 6.2) |
| Q066, Q069, Q074, Q076 | near_miss | true | true (kept) | high |

### Redaction questions (decision 4)

18 questions tagged `requires=redaction`. Each now cites the clause holding the redaction (evidence row) and its answer states the value is redacted and where, e.g. Q067: "The liability cap is redacted ([***]) in clause 11.2."

| ids | evidence clause |
|-|-|
| Q057, Q058 | C007 clause I, definitions of "List Price" (p1) and "Transfer Price" (p2). Your notes said clause II, which is LICENSE |
| Q059 | C022 p6, BANKING DETAILS (unnumbered) |
| Q060, Q065, Q069 | C002 Article 2(3), Article 3(3), Article 1(2) |
| Q061, Q062 | C013 p18, Exhibit D items 1 and 2. Your notes said Exhibit A; the page is headed "EXHIBIT D Services Fee Schedule" |
| Q063 | C019 p2, Datec Contact Details (unnumbered) |
| Q064 | C024 2.2(c) |
| Q066, Q070 | C003 4.2, 9.1 |
| Q067, Q071, Q072 | C005 11.2, 3.5, 6.1 |
| Q073 | C006 2.1(a) |
| Q075, Q076 | C008 2(c), 5(a) |

Notes text was not edited, so Q057/Q058/Q061/Q062 notes still name the old clause.

### Distractor evidence (decision 5)

| id | trap clause | note |
|-|-|-|
| Q066 | C003 4.1, ownership of pre-existing IP | |
| Q070 | C003 7.5.1 (p7), insurance limits | |
| Q072 | C005 6.2, one-year renewal term | |
| Q074 | C006 6.2 (p11), "consistent with its Records Retention Policy" | |
| Q076 | C008 5(a), CPI cap on charges | same clause as the redacted rate, so the mapper cannot separate trap from target for this question |

### Rewordings (decision 7)

| id | old question | new question |
|-|-|-|
| Q092 | When is a Product considered sold by SCIEN? | At what point does a unit count as a SCIEN sale? |
| Q100 | Which terms control if a Master Purchase Commitment conflicts with this agreement? | If a purchase commitment and the main agreement disagree, which wins? |
| Q108 | How long does the agreement and its license remain in effect if fees are paid and it is not otherwise terminated? | How long can Sparkling keep using the software if it keeps paying? |

## Not applied: NEEDS RAS

| id | issue | recommendation |
|-|-|-|
| Q071 | Approved flip to near_miss=true not applied. C005 3.5 reads "FUSION shall pay such invoice within [***]"; the deadline is redacted in the right clause and no other clause in C005 tempts a wrong answer. My recommendation came from the note ("do not borrow a deadline from another contract"), not the text. | Keep false. Tagged requires=redaction. |
| Q069 | Near-miss with no identifiable trap clause in C002; the note's "general pharmaceutical purpose" does not point to a specific clause. Validator warns. | Name the trap clause or set near_miss=false. |
| Q006, Q007, Q008, Q013, Q038, Q039, Q045, Q046, Q048, Q057, Q058, Q059 | 12 dev questions use hold-out contracts (C007, C011, C015, C022, C024), which contradicts "dev on non-hold-out contracts". All except Q013 (which mixes C002 and C007) could legally move to test. | Move the 11 to test and draft fewer new hold-out questions, or replace them in dev. Your call before the test set is frozen. |
| near-miss count | 6 of 20 (Q066, Q069, Q070, Q072, Q074, Q076) against a target of 10. The 3 drafted near-misses would make 9; Q071 would make 10. | Decide Q071, then review the drafts. |
