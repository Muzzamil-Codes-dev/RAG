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

## Not applied

| id | issue | outcome |
|-|-|-|
| Q071 | Approved flip to near_miss=true not applied. C005 3.5 reads "FUSION shall pay such invoice within [***]"; the deadline is redacted in the right clause and no other clause in C005 tempts a wrong answer. My recommendation came from the note ("do not borrow a deadline from another contract"), not the text. | Kept false by Ras. Tagged requires=redaction. |

## Agent-drafted additions

Drafted by fresh subagents that read only the contract PDFs (hold-out PDFs for test, non-hold-out PDFs for dev), with no access to the codebase, results or existing gold set; reviewed by Ras before adding. Every row carries `notes` starting `agent_drafted`. All quotes matched the extracted text on the stated page and all clause numbers agreed with the parser. Source drafts: `evaluation/gold/drafts/agent_drafts.json` and `agent_redrafts.json`.

| new id | draft id | split | category | contract | evidence |
|-|-|-|-|-|-|
| Q121 | Q902 | test | multi_clause | C024 | p1 (preamble), p4 3.1, 3.2 |
| Q122 | Q903 | test | clause_number | C015 | p14 16(M) |
| Q123 | Q904 | test | clause_number | C022 | p3 5.4 |
| Q124 | Q905 | test | no_answer, near-miss | C007 | distractors p5 VI.A, p6 VI.C |
| Q125 | Q906 | test | no_answer, near-miss | C011 | distractors p2 2.3 (two quotes) |
| Q126 | Q907 | test | no_answer | C015 | none (non-solicitation absent; checked in the full text) |
| Q127 | Q910 | dev | numeric | C003 | p6 6.1 |
| Q128 | Q911 | dev | numeric | C004 | p10 14.10 |
| Q129 | Q913 | dev | numeric | C008 | p3 (a) |
| Q130 | Q914 | dev | no_answer, near-miss | C001 | distractor p3 15 (insurance, not a liability cap) |
| Q131 | Q915 | dev | no_answer, near-miss | C006 | distractor p8 (a) (60-day breach termination) |
| Q132 | Q916 | dev | no_answer, near-miss | C009 | distractor p5 16 (arbitration seat, not governing law) |
| Q133 | Q801 (redraft of Q901) | test | multi_clause | C007 | p6 VI.D, VI.E (two quotes) |
| Q134 | Q802 (redraft of Q908) | test | portfolio (governing_law) | hold-out register | C007 p10, C011 p6, C015 p13, C022 p5, C024 p8 |
| Q135 | Q803 (redraft of Q909) | dev | numeric | C006 | p8 (c) |
| Q136 | Q912 | dev | numeric | C005 | p14 4 (Schedule 1) |

Not added: Q901 (duplicated Q077's term and extension facts), Q908 (portfolio scope was ambiguous), Q909 (duplicated Q013's C002 cure period); each was replaced by the redraft above.

Notes for the harness:
- Q134 is a portfolio test question. Its notes say `scope: holdout register (C007, C011, C015, C022, C024)`: it must be answered from a register holding only the five hold-out contracts, per CLAUDE.md.
- Q134 reuses C015's governing-law clause, which Q018 (exact, test) also cites: the same fact, asked through the register rather than retrieval.

## Decisions of 15 Oct 2026 (second round)

**Two-way split rule.** Test questions use only hold-out contracts; dev questions use only non-hold-out contracts (contract_ids, evidence and distractor_evidence all count). `check_split_rule` in `src/contract_intel/evaluation/gold.py` enforces both directions and `validate_gold.py` fails on either; unit tests cover both directions and distractor contracts. CLAUDE.md states the rule.

| id | change |
|-|-|
| Q006, Q007, Q008, Q038, Q039, Q045, Q046, Q048, Q057, Q058, Q059 | split dev -> test (all on hold-out contracts only) |
| Q013 | split dev -> test and relabelled: it compared C002 (dev) with C007 (hold-out), so it fit neither split. The C002 side (Article 5(2), 60 days) was replaced by C022 p2 4.1 ("the party in breach shall have the right to cure such breach within thirty (30) days after receipt of written notice"). New question: "Compare the breach-cure periods in C007 and C022." Answer: both 30 days. Approved by Ras. |

**Q069: trap clause named, near_miss kept true.** Two C002 preamble recitals on page 1 (unnumbered) added as distractor_evidence:
- "Ultragenyx is a biotechnology company committed to bringing life-enhancing therapeutics for patients with rare and ultra-rare genetic diseases, also known as orphan diseases". This invites answering that the Field is rare or orphan diseases.
- "Ultragenyx intends to process the Product into a pharmaceutical product in the meaning of Sec. 2 German Pharmaceuticals Act". This is the "general pharmaceutical purpose" the note warns about; the same recital defines the Purpose by reference to the Field.

The Field itself is redacted in Article 1(2), so the correct answer is still that it is redacted.

**Q134.** Register scoring is not built. TODO in docs/LIMITATIONS.md §8 and a skipped test in `tests/unit/test_portfolio_scope.py`: test-split portfolio questions must be scored against a register restricted to the hold-out contracts.

**Over-target categories** are kept as they are (no trimming).

**questions.proposed.csv** is committed as a record of what was proposed in the first review round. It is superseded by `questions.csv` and must not be used as gold.

## Final counts

136 questions: 84 dev / 52 test. Validator: 0 errors, 5 warnings (all known parser cases in reports/parser_issues_from_gold.md). No question breaks the two-way split rule.

| category | dev | test | total | target |
|-|-|-|-|-|
| exact | 16 | 4 | 20 | 20 |
| paraphrase | 14 | 6 | 20 | 20 |
| numeric | 5 | 15 | 20 | 15 |
| no_answer | 19 | 7 | 26 | 20 |
| multi_clause | 7 | 7 | 14 | 12 |
| clause_number | 5 | 5 | 10 | 8 |
| negation | 4 | 4 | 8 | 8 |
| comparison | 5 | 3 | 8 | 8 |
| portfolio | 9 | 1 | 10 | 9 |
| **total** | **84** | **52** | **136** | **120** |

No-answer near-misses: 11 of 26 (Q066, Q069, Q070, Q072, Q074, Q076, Q124, Q125, Q130, Q131, Q132); dev 9, test 2.
