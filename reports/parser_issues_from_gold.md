# Parser issues found from the gold set

**Accepted known parser warnings: 6** (Ras, 15 Oct 2026). `validate_gold.py` reports exactly these as clause-number warnings. Any other warning is new and must be investigated.

| # | Question | Contract | Page | Labelled (PDF) | Parser node | Failure class |
|-|-|-|-|-|-|-|
| 1 | Q004 | C010 | 5 | 16(a) | C010:16(a)(4) | trailing paragraph after a list attached to the last item |
| 2 | Q032 | C010 | 5 | 16(a) | C010:16(a)(4) | same |
| 3 | Q041 | C010 | 5 | 16(a) | C010:16(a)(4) | same |
| 4 | Q012 | C024 (hold-out) | 3 | 2.2(b)(ii) | C024:2.2(b) | inline (i)/(ii) enumeration not split |
| 5 | Q090 | C024 (hold-out) | 3 | 2.2(b)(ii) | C024:2.2(b) | same |
| 6 | Q143 | C014 | 10 | Exhibit A 6.0 | C014:ExhibitA/4.2 (parser 2.0.0) | "N.0" section numbers dropped by the numbering chain; **fixed in parser 2.1.0** (now C014:ExhibitA/6.0) |
| 7 | Q153 | C012 | 11 | 10.6 | C012:10.5 | an "&sbsp;" text artefact before "10.6" hides the number, so 10.6 is merged into 10.5 Headings |

Details follow.

Each case: Ras's label matches the PDF (checked on the rendered page), but the parsed clause tree puts the text in the wrong clause. Parser version at check time: see `contract_intel.ingestion.version.PARSER_VERSION`. Hold-out contracts are marked; per CLAUDE.md they are reported, not used to tune the parser.

| Contract | Hold-out | Page | Questions | Expected (PDF) | Parser produced | Failure class |
|-|-|-|-|-|-|-|
| C010 | no | 5 | Q004, Q032, Q041 | "This Source Code shall remain the property of Garman unless Sparkling exercises its option to purchase as specified in the Source Code Agreement." is an unindented continuation of 16(a), after the (1)-(5) list and "(collectively, the "Codes")", before (b). Clause 16(a). | Text sits in C010:16(a)(4), the last list item. | Trailing paragraph after a list is attached to the last item instead of the parent. |
| C024 | **yes** | 3 | Q012, Q090 | "(b) (i) Provider shall provide Recipient with monthly invoices ... and (ii) payments pursuant to this Agreement shall be made within fifteen (15) days ..." The quote is item (ii) of 2.2(b). Clause 2.2(b)(ii). | Whole paragraph is C024:2.2(b); no (i)/(ii) children. | Inline enumerations inside a paragraph are not split (markers are only read at line start). |

Not a parser problem: Q107 (C010, 10(a)) quotes across items (1)-(4). The clause tree is correct; the first version of the clause-number check compared only a node's own text, and now uses the subtree span, so this no longer flags.

Impact: for these questions (and Q143 below) the clause ID mapped from the quote location will cite the wrong unit (16(a)(4) instead of 16(a); 2.2(b) instead of 2.2(b)(ii)). Retrieval recall is unaffected when scored by text span, but clause-level citation precision will count them wrong until the mapping or parser is fixed.

## C014 page 10: Exhibit A "N.0" headings (Q143), fixed in parser 2.1.0

**Correction (17 Oct 2026).** The original diagnosis below (a missing trailing period) was wrong. Exhibit A numbers its sections 1.0, 2.0, 3.0, "4.0.", "5.0." and 6.0. Parser 2.0.0 read each as a two-level number (n, 0), and an (n, 0) can never follow another (m, 0) in the numbering chain, so every one except 3.0 was dropped. Parser 2.1.0 reads a trailing ".0" as the top-level number and keeps the written label in the ID (golden test tests/unit/test_golden_c014.py). Q143 now maps to `C014:ExhibitA/6.0`. scripts/validate_gold.py still prints a warning for Q143 only because the label is written "Exhibit A 6.0" and the parser number is "6.0"; the clause is the same.

Original entry (parser 2.0.0):

C014 Exhibit A prints "5.0.     TERM." and then "6.0      ANNUAL MAINTENANCE FEES". The second heading has no trailing period after "6.0", so the parser does not open a new clause, and the maintenance-fee text is attached to `C014:ExhibitA/4.2`. Q143 (labelled "Exhibit A 6.0") maps to that node. The label is correct; this is a parser issue in a non-hold-out contract.

## C012 page 11: "&sbsp;" artefact hides clause 10.6 (Q153)

Found 18 Oct 2026 when the dev portfolio question Q153 (governing law) was added. The PDF prints "10.6 Choice of Law; Waiver of Jury Trial; Limitation of Action. This Agreement and performance under this Agreement shall be governed by the laws of the United States of America and of the Commonwealth of Pennsylvania ...". In the extracted text the line before it carries a literal "&sbsp;" (a broken HTML entity in the source), and the "10.6" marker is not read as a clause start, so the choice-of-law text is attached to `C012:10.5` (Headings). The label "10.6" is correct. This is a one-off source artefact in a non-hold-out contract; it is documented rather than special-cased in the parser. Impact: clause-level citation for C012 governing law cites 10.5 until the parser handles it. The register cites `C012:10.5` for the same reason; its quote is the correct choice-of-law text.
