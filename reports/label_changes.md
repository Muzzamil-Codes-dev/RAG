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

## Audit fixes (approved by Ras 15 Oct 2026, applied)

From reports/label_audit.md and reports/label_audit_full.md. These fixes were proposed in `evaluation/gold/questions.proposed.csv` (kept as the record of the proposal; that file holds `questions.csv` plus these fixes). That file validates with 0 errors and the same 5 parser warnings. COSMETIC findings are not proposed.

Every question whose wording changed is tagged `agent_drafted`, following the Q013 convention: Q011, Q095, Q096, Q098, Q101, Q102, Q103, Q104, Q106 and Q107. Their notes record the change as an audit fix.

### BLOCKING

| id | field | old | new | evidence |
|-|-|-|-|-|
| Q011 | question | Compare the invoice-payment deadline and its trigger in C006 and C016. | Compare when the main recurring payments fall due in C006 and C016. | C006 p7 2.3(c): "*** Run Fees shall be due and payable within thirty (30) days of each *** Run"; C006 p11 6.1: "Payments due under Section 2.2 shall be payable to PcoMed by Integra on a quarterly basis" (no invoice trigger) |
| Q011 | answer | C006 payments are due within 45 days following each calendar quarter; C016 invoices are due within 45 days of issuance. | C006: payments due under Section 2.2 are payable quarterly, within 45 days after the end of each calendar quarter (6.1). C016: each invoice must be paid within 45 days of the date it is issued (7.2.1). | C006 p7 2.3(c): "*** Run Fees shall be due and payable within thirty (30) days of each *** Run"; C006 p11 6.1: "Payments due under Section 2.2 shall be payable to PcoMed by Integra on a quarterly basis" (no invoice trigger) |
| Q112 | question (delete) | Across the contract register, how many entries have a counterparty recorded? | - | Answer counts all 25 register contracts, including the 5 hold-outs (two-way split rule); no evidence rows, so the count cannot be checked. C024 p1: "by and between [ * * * ]" |
| Q113 | question (delete) | How many register entries include an effective date? | - | Answer counts all 25 register contracts, including the 5 hold-outs (two-way split rule); no evidence rows, so the count cannot be checked. C024 p1: "by and between [ * * * ]" |
| Q114 | question (delete) | How many contracts in the register have an expiry recorded? | - | Answer counts all 25 register contracts, including the 5 hold-outs (two-way split rule); no evidence rows, so the count cannot be checked. C024 p1: "by and between [ * * * ]" |
| Q115 | question (delete) | How many register entries specify a renewal type? | - | Answer counts all 25 register contracts, including the 5 hold-outs (two-way split rule); no evidence rows, so the count cannot be checked. C024 p1: "by and between [ * * * ]" |
| Q116 | question (delete) | How many register entries record a termination notice? | - | Answer counts all 25 register contracts, including the 5 hold-outs (two-way split rule); no evidence rows, so the count cannot be checked. C024 p1: "by and between [ * * * ]" |
| Q117 | question (delete) | How many contracts in the register have a liability cap recorded? | - | Answer counts all 25 register contracts, including the 5 hold-outs (two-way split rule); no evidence rows, so the count cannot be checked. C024 p1: "by and between [ * * * ]" |
| Q118 | question (delete) | How many register entries record a governing law? | - | Answer counts all 25 register contracts, including the 5 hold-outs (two-way split rule); no evidence rows, so the count cannot be checked. C024 p1: "by and between [ * * * ]" |
| Q119 | question (delete) | Which register field is unrecorded for the greatest number of contracts? | - | Answer counts all 25 register contracts, including the 5 hold-outs (two-way split rule); no evidence rows, so the count cannot be checked. C024 p1: "by and between [ * * * ]" |
| Q120 | question (delete) | How many more entries record an expiry than a governing law? | - | Answer counts all 25 register contracts, including the 5 hold-outs (two-way split rule); no evidence rows, so the count cannot be checked. C024 p1: "by and between [ * * * ]" |

### INCOMPLETE

| id | field | old | new | evidence |
|-|-|-|-|-|
| Q014 | answer | C014 measures the cap by the sum of payments made under the Initial Term; C017 measures it by payments made during the three months before the event. | C014 caps only E.piphany's liability, at the total payments made by HSNS under the Initial Term; C017 caps only M&I's total liability, at payments made to M&I by Customer in the three months before the event. | C014 p6 11: "IN NO EVENT SHALL E.PIPHANY'S LIABILITY HEREUNDER EXCEED THE SUM TOTAL OF PAYMENTS MADE BY HSNS"; C017 p13 13.4: "M&I's total liability under this Agreement shall not exceed payments made to M&I by Customer" |
| Q016 | answer | C011 specifies a fixed fee of $40,000 per month for the first twelve months; C024 uses Provider's actual service cost plus a 10% service fee. | C011: a Service Fee of $40,000 per month for the first twelve months, increased on each anniversary by the Provider's actual cost increase, with Repairs and out-of-scope work billed at the Provider's actual cost plus a 10% service/overhead fee. C024: Provider's actual cost of providing the Services plus a 10% service fee, plus reimbursement of Out-of-Pocket Costs. | C011 p2 2.3: "Upon each anniversary of the commencement of this Agreement, the Service Fee shall be increased ..." and "... at a rate equal to the Provider's actual cost plus 10% service/overhead fee"; C024 p3 2.2(a): "Recipient shall reimburse Provider for all such Out-of-Pocket Costs" |
| Q016 | evidence (add) | - | C011 p2 2.3: Upon each anniversary of the commencement of this Agreement, the Service Fee shall be increased by a percentage that reflects the actual increases in the Provider's cost of providing the Services, if any. | C011 p2 2.3: "Upon each anniversary of the commencement of this Agreement, the Service Fee shall be increased ..." and "... at a rate equal to the Provider's actual cost plus 10% service/overhead fee"; C024 p3 2.2(a): "Recipient shall reimburse Provider for all such Out-of-Pocket Costs" |
| Q016 | evidence (add) | - | C011 p2 2.3: in addition to the Service Fee as adjusted, at a rate equal to the Provider's actual cost plus 10% service/overhead fee | C011 p2 2.3: "Upon each anniversary of the commencement of this Agreement, the Service Fee shall be increased ..." and "... at a rate equal to the Provider's actual cost plus 10% service/overhead fee"; C024 p3 2.2(a): "Recipient shall reimburse Provider for all such Out-of-Pocket Costs" |
| Q016 | evidence (add) | - | C024 p3 2.2(a): Recipient shall reimburse Provider for all such Out-of-Pocket Costs. | C011 p2 2.3: "Upon each anniversary of the commencement of this Agreement, the Service Fee shall be increased ..." and "... at a rate equal to the Provider's actual cost plus 10% service/overhead fee"; C024 p3 2.2(a): "Recipient shall reimburse Provider for all such Out-of-Pocket Costs" |
| Q040 | answer | Customer must give 30 days' prior written notice to cancel, and may reject a charge increase by notifying MMMW in writing that it cancels forthcoming service within 30 days after notice of the change. | Customer may cancel on thirty days' prior written notice, but only at the end of the Initial Term or on a later anniversary of it; it may reject a charge increase by advising MMMW in writing, within 30 days after notice of the change, that it cancels the forthcoming service. | C008 p2 2(d): "may cancel this Agreement at the end of the Initial Term and thereafter on each anniversary of the end of the Initial Term" |
| Q042 | answer | The annual amount is EUR 200,000 excluding taxes; communication lines and local server costs remain the Customer's responsibility and are excluded. | EUR 200,000 excluding taxes; the costs of communication lines, network infrastructure, local servers and micro computing material (PCs and printers) are the Customer's responsibility and excluded. | C016 p8 7.2.3: "The costs of the communication lines, the network infrastructure, the local servers, the micro computing material (PC and printers) are the Customer's responsibility" |
| Q043 | answer | The dispute must be brought exclusively before the competent courts in the Tel-Aviv-Jaffa District in Israel; NICE may not stop or delay payment or other performance because of the dispute. | The dispute must be brought exclusively before the competent courts in the Tel-Aviv-Jaffa District in Israel, without affecting either party's right to seek injunctions before the competent Court; NICE may not stop or delay payment or other performance because of the dispute. | C018 p25 17.9.4: "The foregoing shall not affect the right of the parties to seek injunctions before the competent Court." |
| Q043 | evidence (add) | - | C018 p25 17.9.4: The foregoing shall not affect the right of the parties to seek injunctions before the competent Court. | C018 p25 17.9.4: "The foregoing shall not affect the right of the parties to seek injunctions before the competent Court." |
| Q046 | answer | Compensation equals Provider's actual service cost plus a 10% fee, and Provider must continue performing while an invoice dispute is resolved. | Compensation equals Provider's actual cost of providing the Services plus a 10% service fee, plus reimbursement of Out-of-Pocket Costs; Provider must continue performing while an invoice dispute is resolved. | C024 p3 2.2(a): "In addition to such amount ... Recipient shall reimburse Provider for all such Out-of-Pocket Costs." |
| Q046 | evidence (add) | - | C024 p3 2.2(a): Recipient shall reimburse Provider for all such Out-of-Pocket Costs. | C024 p3 2.2(a): "In addition to such amount ... Recipient shall reimburse Provider for all such Out-of-Pocket Costs." |
| Q070 | answer | The Liability Cap is redacted ([***]) in clause 9.1. | The Liability Cap amount is redacted ([***]) in clause 9.1; the cap does not apply to material confidentiality breaches, Section 7.1 indemnification obligations, or intentional misconduct or gross negligence (9.1.1, 9.1.2). | C003 p9 9.1.1: "The Liability Cap will not apply to any (1) material confidentiality breach under Section 5, and/or (2) indemnification obligations under Section 7.1."; 9.1.2: "The Liability Cap will not apply to intentional misconduct and/or gross negligence." |
| Q070 | evidence (add) | - | C003 p9 9.1.1: The Liability Cap will not apply to any (1) material confidentiality breach under Section 5, and/or (2) indemnification obligations under Section 7.1. | C003 p9 9.1.1: "The Liability Cap will not apply to any (1) material confidentiality breach under Section 5, and/or (2) indemnification obligations under Section 7.1."; 9.1.2: "The Liability Cap will not apply to intentional misconduct and/or gross negligence." |
| Q070 | evidence (add) | - | C003 p9 9.1.2: The Liability Cap will not apply to intentional misconduct and/or gross negligence. | C003 p9 9.1.1: "The Liability Cap will not apply to any (1) material confidentiality breach under Section 5, and/or (2) indemnification obligations under Section 7.1."; 9.1.2: "The Liability Cap will not apply to intentional misconduct and/or gross negligence." |
| Q070 | distractor (remove) | C003 p7 7.5.1: Comprehensive General Liability (CGL) Insurance with limits of not less than [***] each occurrence and [***] in the aggregate | - | C003 p8: "Employers Liability $500,000 each accident" and 7.5.4 "Auto Liability $1,000,000 combined single limit." invite a numeric cap; 7.5.1 is itself [***], so it cannot produce a distinguishable wrong figure |
| Q070 | distractor (add) | - | C003 p8 7.5.3: Employers Liability $500,000 each accident | C003 p8: "Employers Liability $500,000 each accident" and 7.5.4 "Auto Liability $1,000,000 combined single limit." invite a numeric cap; 7.5.1 is itself [***], so it cannot produce a distinguishable wrong figure |
| Q070 | distractor (add) | - | C003 p8 7.5.4: Auto Liability $1,000,000 combined single limit. | C003 p8: "Employers Liability $500,000 each accident" and 7.5.4 "Auto Liability $1,000,000 combined single limit." invite a numeric cap; 7.5.1 is itself [***], so it cannot produce a distinguishable wrong figure |
| Q074 | distractor (remove) | C006 p11 6.2: Integra shall retain such records and documentation for a period that is consistent with its Records Retention Policy. | - | C006 p11 6.2 has no number ("for a period that is consistent with its Records Retention Policy"); C006 p9 5.1: "for the term of this Agreement and for 20 years thereafter" invites "20 years" |
| Q074 | distractor (add) | - | C006 p9 5.1: for the term of this Agreement and for 20 years thereafter | C006 p11 6.2 has no number ("for a period that is consistent with its Records Retention Policy"); C006 p9 5.1: "for the term of this Agreement and for 20 years thereafter" invites "20 years" |
| Q123 | answer | Clause 5.4, which limits each party's total liability to the sum of all amounts received from Client under the agreement. | Clause 5.4. It limits each party's total liability for damages to the sum of all amounts received from Client, except for claims relating to clause 6 (Inventions and Proprietary Information), indemnification obligations, or damages from a party's gross negligence or willful misconduct. | C022 p3 5.4: "provided, however, that this limitation shall not apply with respect to any claims arising out of or relating to clause 6 (Inventions and Proprietary Information), indemnification obligations or damages arising from a party's gross negligence or willful misconduct." |
| Q123 | evidence (add) | - | C022 p3 5.4: provided, however, that this limitation shall not apply with respect to any claims arising out of or relating to clause 6 (Inventions and Proprietary Information), indemnification obligations or damages arising from a party's gross negligence or willful misconduct | C022 p3 5.4: "provided, however, that this limitation shall not apply with respect to any claims arising out of or relating to clause 6 (Inventions and Proprietary Information), indemnification obligations or damages arising from a party's gross negligence or willful misconduct." |
| Q136 | answer | $45,000 per month. | $45,000 per month; what the fee applies to is redacted ([***]) in Schedule 1, item 4. | C005 p14 Schedule 1 item 4: "Production Standby Fee: a fee of $45,000 per month shall apply to [***]." |
| Q136 | requires | - | redaction | C005 p14 Schedule 1 item 4: "Production Standby Fee: a fee of $45,000 per month shall apply to [***]." |
| Q136 | evidence_quote | Production Standby Fee: a fee of $45,000 per month shall apply to | Production Standby Fee: a fee of $45,000 per month shall apply to [***]. | C005 p14 Schedule 1 item 4: "Production Standby Fee: a fee of $45,000 per month shall apply to [***]." |

### CATEGORY

| id | field | old | new | evidence |
|-|-|-|-|-|
| Q050 | category | negation | exact | C022 p2 4.2: "Client may terminate this Agreement on thirty (30) days written notice without cause." (a positive right; nothing turns on a prohibition or exception) |
| Q110 | category | paraphrase | negation | C012 p11 10.9: "A party may assign this Agreement to any Affiliate. Otherwise, neither party may assign this Agreement without the other party's prior written consent" (answer turns on the exception; question reuses assign, Affiliate, prior written consent) |
| Q095 | question | Which document prevails if the Agreement conflicts with a Project-specific Addendum? | If the master terms and a study-specific add-on disagree, which one wins? | C022 p2 2.6: "In the event of a conflict between the terms of this Agreement and the Project-specific Addenda the terms of this Agreement shall prevail" (question reused the clause's distinctive terms) |
| Q096 | question | How must CRO notify Client of suspected fraud? | If the research organisation suspects dishonest dealing, how and when must it tell its customer? | C022 p4 8.3: "CRO will inform Client in writing immediately of any suspected fraud." (question reused the clause's distinctive terms) |
| Q098 | question | What happens to active Production Orders when the agreement terminates? | What becomes of open manufacturing orders if the supply deal ends? | C005 p8 7.6(b): "all then active Production Orders shall be deemed to have been cancelled by FUSION" (question reused the clause's distinctive terms) |
| Q101 | question | Who must be named as Additional Insured on the Customer’s product liability insurance? | Whose name must appear as an extra covered party on the buyer's insurance for the goods it buys? | C004 p6 6.2: "maintain product liability insurance ... which policy shall name the Manufacturer as Additional Insured." (question reused the clause's distinctive terms) |
| Q102 | question | What happens when the last day of a contractual time period is not a business day? | If a deadline lands on a weekend or holiday, when does it actually run out? | C005 p11 20: "If the last day of a time period is not a business day, the time period shall end on the next business day." (question reused the clause's distinctive terms) |
| Q103 | question | How can Customer reject an announced increase in charges for forthcoming service? | If MMMW announces it is raising its prices, how can the Customer back out of the next service period? | C008 p3 5(b): "If MMMW notifies the Customer of any increase in charges ... the Customer may cancel the forthcoming service" (question reused the clause's distinctive terms) |
| Q104 | question | What must happen to proprietary information when the agreement ends or is cancelled? | What must the customer do with MMMW's confidential materials once the contract is over? | C008 p3 6: "On the ending or cancellation of this Agreement any proprietary information shall be destroyed or returned to MMMW." (question reused the clause's distinctive terms) |
| Q106 | question | After termination under Section 17(b), what must Sparkling certify to Garman, and by when? | If Sparkling ends the licence on notice, what written confirmation about the software does it owe Garman, and how soon? | C010 p5 17(b): "If Sparkling terminates this Agreement pursuant to this Section 17(b) ... shall certify to Garman within thirty (30) calendar days of termination" (question reused the clause's distinctive terms) |
| Q107 | question | What four kinds of updates are included in the Software Update Service? | What does Garman have to deliver to keep the licensed software current? | C010 p3 10(a): "(a) SOFTWARE UPDATE SERVICE As part of the Software Update Service, Garman shall provide" (question reused the clause's distinctive terms) |

### Deletions (applied)

Q112 to Q120 (all 9 dev portfolio questions). Their answers count all 25 register contracts, including the 5 hold-outs, which breaks the two-way split rule. They have no evidence rows, so they cannot be checked. A clean fix needs a reviewed dev-only register (20 contracts) with a source clause per field, and that register does not exist yet. Deleting them leaves portfolio at 0 dev / 1 test. Replacements should be drafted as evidence-backed portfolio questions over named non-hold-out contracts, like Q134.

### Numeric drafts added

The numeric drafts with no BLOCKING or INCOMPLETE finding in the full audit were added as dev questions, tagged `agent_drafted`:

| new id | draft id | contract | evidence |
|-|-|-|-|
| Q137 | Q951 | C001 | p1 3: two quotes. I added the first sentence of clause 3 ("... shall expire December 31, 2023 ..."), because the answer states that date and the quote did not cover it (the audit's COSMETIC finding). |
| Q138 | Q955 | C009 | p2 2 |
| Q139 | Q956 | C004 | p9 14.8 |
| Q140 | Q957 | C025 | p5 8(a) |
| Q141 | Q958 | C013 | p18 Exhibit D (unnumbered) |

Not added: Q952 and Q954 (BLOCKING: the quote did not cover the measurement period or the due dates) and Q953 (INCOMPLETE: the 5% cap came from an uncited clause, and the Force Majeure and NICE-caused-delay exceptions were missing).

### Re-audit of changed and new questions

A fresh subagent re-audited all 27 changed or added questions (Q011, Q014, Q016, Q040, Q042, Q043, Q046, Q050, Q070, Q074, Q095, Q096, Q098, Q101, Q102, Q103, Q104, Q106, Q107, Q110, Q123, Q136, Q137 to Q141). It used the same checklist and severity scheme, worked blind under opaque IDs B001 to B027, and had only the contract PDFs and text. Result: 25 PASS and 2 FAIL (0 BLOCKING, 1 INCOMPLETE, 1 CATEGORY, 6 COSMETIC). Both failures were fixed once more:

| id | severity | finding (proof) | second fix |
|-|-|-|-|
| Q011 | INCOMPLETE | The C016 side omitted the quarterly invoicing. C016 p8 7.2.1: "The invoicing of this amount will be carried out quarterly. The invoices will be issued by EIT at the start of each term." | Answer now states that invoices are issued quarterly at the start of each term and paid within 45 days. That sentence is added as evidence (7.2.1). |
| Q070 | CATEGORY | The approved carve-out fix turned a no_answer question into a partial answer. C003 p9 9.1.1: "The Liability Cap will not apply to any (1) material confidentiality breach ..." | Kept no_answer. The answer is reverted to "The Liability Cap is redacted ([***]) in clause 9.1.", and the 9.1.1 and 9.1.2 evidence rows are removed. The new distractors 7.5.3 and 7.5.4 are kept. This reverses part of the approved INCOMPLETE fix: the carve-outs are scope, not the cap amount, and a no_answer question must not carry a partial answer. |

COSMETIC findings were left as they are. One is worth knowing: Q140's "24 times the monthly administrative fee" can be computed from C025 Exhibit B ($36,000), and the gold answer gives only the formula.

## Counts after the audit-fix round (superseded below)

132 questions: 80 dev / 52 test. `validate_gold.py` reports 0 errors and the 5 known parser warnings (Q004, Q032, Q041 on C010; Q012, Q090 on C024). There are no split-rule breaks, and `map_gold.py` maps all 132.

| category | dev | test | total | target |
|-|-|-|-|-|
| exact | 16 | 5 | 21 | 20 |
| paraphrase | 13 | 6 | 19 | 20 |
| numeric | 10 | 15 | 25 | 15 |
| no_answer | 19 | 7 | 26 | 20 |
| multi_clause | 7 | 7 | 14 | 12 |
| clause_number | 5 | 5 | 10 | 8 |
| negation | 5 | 3 | 8 | 8 |
| comparison | 5 | 3 | 8 | 8 |
| portfolio | 0 | 1 | 1 | 9 |
| **total** | **80** | **52** | **132** | **120** |

Open gaps: there are no dev portfolio questions (they need evidence-backed replacements); near-misses are 11 of 26 no_answer questions; and dev clause_number has only 5 questions.

## Round 3: closing gaps before freeze (15 Oct 2026)

| id | field | old | new | reason |
|-|-|-|-|-|
| Q110 | question, category | "Is an assignment to an Affiliate subject to the other party's prior written consent?", negation | "Does handing the contract to a group company need the other side's sign-off?", paraphrase | Ras: keep the paraphrase category and use the reworded question |
| Q137 | evidence | two quotes from clause 3 | one contiguous quote covering the expiry (December 31, 2023) and the extension option | Ras: one quote that covers every date in the answer |
| Q011 | question (delete) | "Compare when the main recurring payments fall due in C006 and C016." | deleted, not replaced | Deleted after three failed audits. C006 has three payment streams with different deadlines (Section 2.2 fees 45 days after each quarter, 6.1; Run Fees 30 days after each Run, 2.3(c); Minimum Payments 45 days after each period, 2.4), so "the payment deadline" is inherently ambiguous. |

Q095, Q098, Q102, Q103, Q104 and Q107 already used the reworded questions and stayed paraphrase. None was moved to exact; Q050 is the only question recategorised to exact.

**Portfolio scope check.** Portfolio questions name no contracts in the request, so `check_split_rule` now treats their evidence rows as their scope and errors on a portfolio question with no evidence. Unit tests cover both cases. Q112 to Q120 were deleted last round, so no dev portfolio question exists to audit. Q134, the one test portfolio question, cites only hold-out contracts.

**Numeric drafts, second pass.** Fixed as instructed, then re-audited blind:

| draft | fix | re-audit | outcome |
|-|-|-|-|
| Q951 (Q137) | quote extended to include the expiry sentence | PASS | already in gold |
| Q952 | quote extended through "... M&I's communications controller." | PASS (COSMETIC: "9.2(B)" is printed as "B." under 9.2) | added as Q142 |
| Q953 | 5.3.4 cap and the 5.3 exceptions added as evidence and to the answer | FAIL, INCOMPLETE: omits 5.3.7 (relief from the Due Date for a worldwide component shortage or single-source force majeure) and 5.3.6 (refund after two on-time Quarters) | not added |
| Q954 | quote extended to include the due dates; clause_number "Exhibit A 6.0" | PASS | added as Q143 |

**Re-audit of the second fixes** (blind, opaque IDs R01 to R07, together with the drafts above):
- **Q110:** PASS.
- **Q011:** FAIL (INCOMPLETE). Deleted, as recorded above.
- **Q070:** FAIL (INCOMPLETE and CATEGORY). The auditor argues that a redacted cap is an answer ("redacted, see 9.1"), not an abstention, and that the 9.1.1 and 9.1.2 carve-outs belong in it.
  - That argument applies to all 18 `requires=redaction` questions, which follow Ras's decision 4 (no_answer; the answer states the value is redacted and cites the clause).
  - Q070 was left unchanged under that convention. This is recorded as a **known disagreement** for Ras to settle before freeze.

**Parser warnings: 6.** Q143 adds a sixth known parser case: C014 Exhibit A prints "6.0 ANNUAL MAINTENANCE FEES" without a trailing period, and the parser files it under ExhibitA/4.2. The label is correct; see reports/parser_issues_from_gold.md.

## Counts after round 3 (superseded below)

133 questions: 81 dev / 52 test.
- `validate_gold.py`: 0 errors and 6 known parser warnings (Q004, Q032, Q041 on C010; Q012, Q090 on C024; Q143 on C014), with no split-rule breaks.
- `map_gold.py`: maps all 133 with parser 2.0.0.

| category | dev | test | total | target |
|-|-|-|-|-|
| exact | 16 | 5 | 21 | 20 |
| paraphrase | 14 | 6 | 20 | 20 |
| numeric | 12 | 15 | 27 | 15 |
| no_answer | 19 | 7 | 26 | 20 |
| multi_clause | 7 | 7 | 14 | 12 |
| clause_number | 5 | 5 | 10 | 8 |
| negation | 4 | 3 | 7 | 8 |
| comparison | 4 | 3 | 7 | 8 |
| portfolio | 0 | 1 | 1 | 9 |
| **total** | **81** | **52** | **133** | **120** |

Open before freeze:
- **Q070 and the redaction convention:** the known disagreement above.
- **Dev portfolio:** no questions remain.
- **Near-misses:** 11 of 26 no_answer questions, below half.
- **Negation and comparison:** each is one below target.

## Round 4: answer_type and freeze (15 Oct 2026)

**answer_type** (new required column, Ras's decision):
- **answered:** the value is stated and readable.
- **redacted:** the value is blacked out. The evidence is the clause containing the redaction, the answer says it is redacted and cites it, and `requires=redaction` is set.
- **absent:** the information is genuinely missing. The question is no_answer, with a null answer and no evidence.

answered and redacted questions count for retrieval recall and citation scoring. Only absent questions are used for abstention accuracy and threshold calibration. The schema, loader, `validate_gold.py` (counts per split), `map_gold.py` (answer_type on every clause_map row), the unit tests and CLAUDE.md are updated. Assignment:
- no_answer with `requires=redaction` is redacted (19).
- Other no_answer questions are absent (7).
- Everything else is answered (107). This includes Q136, whose fee ($45,000) is readable even though what it applies to is redacted.

| id | field | old | new | reason |
|-|-|-|-|-|
| Q070 | answer_type | - | redacted | Ras: the redaction convention replaces the abstention reading |
| Q070 | answer | "The Liability Cap is redacted ([***]) in clause 9.1." | "The Liability Cap amount is redacted ([***]) in clause 9.1; the cap does not apply to material confidentiality breaches under Section 5, indemnification obligations under Section 7.1, or intentional misconduct or gross negligence (9.1.1, 9.1.2)." | Ras: carve-outs restored |
| Q070 | evidence (add) | - | C003 p9 9.1.1 and 9.1.2 | supports the carve-outs |

**Q070 blind re-audit:** PASS, with no findings at any severity. All five quotes are on their stated pages, the cap really is redacted, the only readable dollar amounts are the two insurance limits the distractors cite, and the answer includes every carve-out.

Q143 is kept, and 6 known parser warnings are accepted; all six are listed in reports/parser_issues_from_gold.md. KICKOFF.md is deleted (intentional).

## Final counts (frozen)

133 questions: 81 dev / 52 test.
- `validate_gold.py`: 0 errors, the 6 accepted parser warnings, no split-rule breaks.
- `map_gold.py`: maps all 133 with parser 2.0.0.

| category | dev | test | total | target |
|-|-|-|-|-|
| exact | 16 | 5 | 21 | 20 |
| paraphrase | 14 | 6 | 20 | 20 |
| numeric | 12 | 15 | 27 | 15 |
| no_answer | 19 | 7 | 26 | 20 |
| multi_clause | 7 | 7 | 14 | 12 |
| clause_number | 5 | 5 | 10 | 8 |
| negation | 4 | 3 | 7 | 8 |
| comparison | 4 | 3 | 7 | 8 |
| portfolio | 0 | 1 | 1 | 9 |
| **total** | **81** | **52** | **133** | **120** |

| answer_type | dev | test | total |
|-|-|-|-|
| answered | 62 | 45 | 107 |
| redacted | 15 | 4 | 19 |
| absent | 4 | 3 | 7 |

Open gaps are recorded in docs/LIMITATIONS.md §9:
- 0 dev portfolio questions;
- near-misses 11 of 26;
- only 4 dev absent questions for abstention calibration;
- negation and comparison each one under target.

## Absent dev questions added (Ras, 17 Oct 2026)

**Drafting.** A fresh agent drafted the questions working only from the 20 dev-contract PDFs and their text, with no access to the codebase, the gold set or any results. Source: `evaluation/gold/drafts/agent_absent_drafts.json`. Every question is tagged `agent_drafted` with `answer_type=absent`.

**Dropped before audit:**
- Q971 duplicated Q132 (C009 governing law, arbitration distractor).
- Q976 duplicated Q130 (C001 liability cap, $5M insurance distractor).
- Q973 (C008): "no notice required" is a defensible reading, so the information is not unambiguously absent.

**Kept after a check:** Q974 (C023). C023 has an arbitration clause (19, U.S. Arbitration & Mediation rules) that names no seat or venue.

**Blind audit.** Run with opaque IDs, the auditor checked four things:
- absent versus redacted;
- true absence across synonyms, other headings and schedules;
- that "the contract does not say" is unambiguous;
- distractor validity.

All 9 passed. Results with draft IDs: `evaluation/gold/drafts/agent_absent_audit.json`. The auditor also recorded clauses that could tempt a wrong answer: C023 19 (court for confirming the award), C002 Article 5 2) (60-day cure period) and C004 Schedule B (quantities).

| new id | draft | contract | near-miss | distractor |
|-|-|-|-|-|
| Q144 | Q972 | C002 | yes | Article 5 1), p4: three calendar months' non-renewal notice |
| Q145 | Q974 | C023 | yes | 11, p8: governed by the laws of Arizona |
| Q146 | Q975 | C004 | yes | 14.10, p10: AUS $1.00 per book printing fee |
| Q147 | Q977 | C020 | no | |
| Q148 | Q978 | C016 | no | |
| Q149 | Q979 | C021 | no | |
| Q150 | Q980 | C014 | no | |
| Q151 | Q981 | C025 | no | |
| Q152 | Q982 | C010 | no | |

**After adding.**
- 142 questions: 90 dev / 52 test.
- answer_type: answered 107 (62 / 45), redacted 19 (15 / 4), absent 16 (**13 dev** / 3 test); near-misses 9 of 16 absent.
- `validate_gold.py` reports 0 errors and the 6 accepted parser warnings, `map_gold.py` maps all 142, and **the test-split hash is unchanged** (537b3547...fd53).
