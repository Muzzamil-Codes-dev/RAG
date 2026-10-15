# Parser issues found from the gold set

**Accepted known parser warnings: 6** (Ras, 15 Oct 2026). `validate_gold.py` reports exactly these as clause-number warnings. Any other warning is new and must be investigated.

| # | Question | Contract | Page | Labelled (PDF) | Parser node | Failure class |
|-|-|-|-|-|-|-|
| 1 | Q004 | C010 | 5 | 16(a) | C010:16(a)(4) | trailing paragraph after a list attached to the last item |
| 2 | Q032 | C010 | 5 | 16(a) | C010:16(a)(4) | same |
| 3 | Q041 | C010 | 5 | 16(a) | C010:16(a)(4) | same |
| 4 | Q012 | C024 (hold-out) | 3 | 2.2(b)(ii) | C024:2.2(b) | inline (i)/(ii) enumeration not split |
| 5 | Q090 | C024 (hold-out) | 3 | 2.2(b)(ii) | C024:2.2(b) | same |
| 6 | Q143 | C014 | 10 | Exhibit A 6.0 | C014:ExhibitA/4.2 | heading "6.0" without a trailing period not recognised |

Details follow.

Each case: Ras's label matches the PDF (checked on the rendered page), but the parsed clause tree puts the text in the wrong clause. Parser version at check time: see `contract_intel.ingestion.version.PARSER_VERSION`. Hold-out contracts are marked; per CLAUDE.md they are reported, not used to tune the parser.

| Contract | Hold-out | Page | Questions | Expected (PDF) | Parser produced | Failure class |
|-|-|-|-|-|-|-|
| C010 | no | 5 | Q004, Q032, Q041 | "This Source Code shall remain the property of Garman unless Sparkling exercises its option to purchase as specified in the Source Code Agreement." is an unindented continuation of 16(a), after the (1)-(5) list and "(collectively, the "Codes")", before (b). Clause 16(a). | Text sits in C010:16(a)(4), the last list item. | Trailing paragraph after a list is attached to the last item instead of the parent. |
| C024 | **yes** | 3 | Q012, Q090 | "(b) (i) Provider shall provide Recipient with monthly invoices ... and (ii) payments pursuant to this Agreement shall be made within fifteen (15) days ..." The quote is item (ii) of 2.2(b). Clause 2.2(b)(ii). | Whole paragraph is C024:2.2(b); no (i)/(ii) children. | Inline enumerations inside a paragraph are not split (markers are only read at line start). |

Not a parser problem: Q107 (C010, 10(a)) quotes across items (1)-(4). The clause tree is correct; the first version of the clause-number check compared only a node's own text, and now uses the subtree span, so this no longer flags.

Impact: for these questions (and Q143 below) the clause ID mapped from the quote location will cite the wrong unit (16(a)(4) instead of 16(a); 2.2(b) instead of 2.2(b)(ii)). Retrieval recall is unaffected when scored by text span, but clause-level citation precision will count them wrong until the mapping or parser is fixed.

## C014 page 10: Exhibit A "6.0" heading without a trailing period (Q143)

C014 Exhibit A prints "5.0.     TERM." and then "6.0      ANNUAL MAINTENANCE FEES". The second heading has no trailing period after "6.0", so the parser does not open a new clause, and the maintenance-fee text is attached to `C014:ExhibitA/4.2`. Q143 (labelled "Exhibit A 6.0") maps to that node. The label is correct; this is a parser issue in a non-hold-out contract.
