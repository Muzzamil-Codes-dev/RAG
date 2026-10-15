# Full gold label audit

Audit of every gold question not covered by the sample audit (reports/label_audit.md), plus the 8 agent-drafted numeric candidates. 15 Oct 2026. `questions.csv` was not edited; proposed fixes are in `evaluation/gold/questions.proposed.csv` and reports/label_changes.md.

## Coverage

- **Gold questions:** 96 audited here, plus the 32 sampled, makes 128 of 136.
- **Not audited:** Q113 to Q120. They are dev portfolio questions with no evidence rows, built exactly like Q112, which failed. Their answers count all 25 register contracts, hold-outs included, so they are BLOCKING by construction.
- **Numeric drafts:** Q951 to Q958, audited blind alongside the gold questions.

## Method

- **Auditors:** four fresh subagents ran the same checklist as the sample audit, with the severity scheme added and an exact proof quote required for every finding.
- **Isolation:**
  - Each auditor worked in a folder holding only the 25 contract PDFs, their PyMuPDF page text, and its own batch file.
  - No codebase, reports, notes or drafting history, and no Python. Every question ID was replaced with an opaque audit ID (A001 to A104), so drafts and gold were indistinguishable.
  - The batches were shuffled with seed 20261016.
- **Severity scheme:**
  - **BLOCKING:** wrong clause or page, the quote does not support the answer, the answer is wrong, or a no_answer question's answer exists.
  - **INCOMPLETE:** the answer is right but misses a condition or exception.
  - **CATEGORY:** the category is wrong.
  - **COSMETIC:** no scoring effect.
- **Proof check:** I re-checked every proof quote with a script against the PyMuPDF text of the stated page, after normalisation. All 28 findings' proof text was found on its page.
- **My review of the auditor calls:**
  - I agree with all BLOCKING, INCOMPLETE and CATEGORY calls.
  - Q070 and Q074 were flagged as INCOMPLETE partly for distractor quality (the listed trap did not invite a distinct wrong answer). I kept that severity because it changes what the near-miss measurement tests.

## Severity counts, all audited gold questions (sample + full + Q113 to Q120)

| severity (worst per question) | agent_drafted | human | total |
|-|-|-|-|
| BLOCKING | 0 | 10 | 10 |
| INCOMPLETE | 2 | 8 | 10 |
| CATEGORY | 0 | 11 | 11 |
| COSMETIC | 4 | 2 | 6 |
| clean | 11 | 88 | 99 |
| **questions** | **17** | **119** | **136** |

Non-cosmetic failures:
- **agent_drafted:** 2 of 17 (12%).
- **human:** 29 of 119 (24%).

**The human-written group is above the 15% threshold.** The agent-drafted group is just under it, excluding COSMETIC.

By type:
- **BLOCKING:** Q011, Q112 to Q120.
- **INCOMPLETE:** Q014, Q016, Q040, Q042, Q043, Q046, Q070, Q074, Q123, Q136.
- **CATEGORY:** Q050, Q095, Q096, Q098, Q101, Q102, Q103, Q104, Q106, Q107, Q110.

**The paraphrase category is the weakest: 10 of its 20 questions reuse the clause's distinctive terms.** Every evidence quote in the gold set was found on its stated page; no failure is a missing or misplaced quote.

## Numeric drafts

| draft | contract | worst finding | eligible |
|-|-|-|-|
| Q951 | C001 | COSMETIC | yes |
| Q952 | C017 | BLOCKING | no |
| Q953 | C018 | INCOMPLETE | no |
| Q954 | C014 | BLOCKING | no |
| Q955 | C009 | none | yes |
| Q956 | C004 | none | yes |
| Q957 | C025 | none | yes |
| Q958 | C013 | COSMETIC | yes |

Eligible to add: Q951, Q955, Q956, Q957, Q958. Q951 has a COSMETIC finding: its answer includes "December 31, 2023", which is outside the quote, so the numbers-in-quotes check would fail on the gold itself. Extend the quote to the preceding sentence of clause 3 when adding it.

## Per-question results: gold (full audit)

| id | audit id | split | category | verdict | severity | finding and proof (contract, page, exact text) | suggested fix |
|-|-|-|-|-|-|-|-|
| Q001 | A021 | dev | clause_number | PASS | - | Quote on C001 p2 in item '(b)' under '6. Orders; Delivery.' (heading on p1). 6(b) correct. Section 13 lets FCC use alternate shipping methods to expedite, which does not change who arranges transportation. | - |
| Q003 | A029 | dev | clause_number | PASS | - | C004 p3, 2.1 Provision by the Manufacturer: "The party responsible for documentation fees and costs will be the Customer." Documentation is for registration of the Products, matching the question. | - |
| Q005 | A034 | dev | clause_number | PASS | - | C014 p6, 12.1 TERM AND TERMINATION, quote verbatim. | - |
| Q006 | A017 | test | clause_number | PASS | - | C015 p12, '15. TERM.' item 'B.'. 15(B) correct. Same evidence as A009; acceptable since the categories differ. | - |
| Q007 | A012 | test | clause_number | PASS | - | Quote on C022 p4, item '(b)' under '6.1' (6.1 lead-in on p3: 'CRO agrees that during the term of this Agreement and for a period of three years thereafter:'). 6.1(b) correct. Side note: 6.1(c) mis-cross-references 'paragraph 7.1(a) and (b)'; this does not affect the question. | - |
| Q008 | A013 | test | clause_number | PASS | - | Quote on C024 p3, '2.3 Invoice Disputes'. Correct. | - |
| Q010 | A048 | dev | comparison | PASS | - | C004 p2, 1.3 Renewal: six months notice for termination for any reason other than breach. C020 p6, 12(a): "at the option of any party, upon 90 days' advance written notice to the other parties hereto". | - |
| Q011 | A047 | dev | comparison | FAIL | BLOCKING | Question asks for the 'invoice-payment deadline and its trigger', but C006 has no invoice-based payment term (the only 'invoiced' hits are in the Net Sales definition). 6.1 covers only Section 2.2 Fees, payable without invoice; C006 has other deadlines (Run Fees 30 days after each Run, Minimum Payments 45 days after each Minimum Payment Period). A correct system could answer that C006 has no invoice deadline and be scored wrong, and the gold's 'C006 payments are due...' overgeneralises. **Proof** C006 p7: "(c) Payment. *** Run Fees shall be due and payable within thirty (30) days of each *** Run." | Reword to 'Compare the payment deadline for the main recurring fees in C006 and C016' and answer 'C006: Fees under Section 2.2 are payable quarterly within 45 days after each calendar quarter end (6.1); C016: quarterly invoices must be paid within 45 days of issue (7.2.1)'. |
| Q012 | A066 | test | comparison | PASS | - | C022 p2 2.4 and C024 p3 2.2(b)(ii) verified. Test split: holdout status not checkable here. | - |
| Q014 | A015 | dev | comparison | FAIL | INCOMPLETE | Both caps are one-sided: C014 caps only E.piphany's liability, measured by payments made by HSNS. The gold answer presents it as a general cap and drops whose liability and whose payments. **Proof** C014 p6: "IN NO EVENT SHALL E.PIPHANY'S LIABILITY HEREUNDER EXCEED THE SUM TOTAL OF PAYMENTS MADE BY HSNS UNDER THE INITIAL TERM OF THIS AGREEMENT." | C014: 'E.piphany's liability is capped at the total payments made by HSNS under the Initial Term (HSNS's liability is not capped by this sentence).' |
| Q014 | A015 | dev | comparison | FAIL | INCOMPLETE | C017 likewise caps only M&I's liability, measured by payments made to M&I by Customer. The gold answer omits both qualifiers. **Proof** C017 p13: "M&I's total liability under this Agreement shall not exceed payments made to M&I by Customer under this Agreement during the three (3) months prior to the event." | C017: 'M&I's total liability is capped at payments made to M&I by Customer in the three months before the event.' |
| Q015 | A011 | dev | comparison | PASS | - | C006 p18 '12.3. Governing Law' verified; C014 p6 governing law sentence verified under '13. GENERAL' (unheaded body text of section 13). Both sides correct. | - |
| Q016 | A060 | test | comparison | FAIL | INCOMPLETE | C011 fee structure is described only as a fixed $40,000/month for twelve months. The same clause adds an annual cost-based increase and bills Repairs and other non-scope work at actual cost plus 10%, so the answer's contrast (C011 fixed vs C024 cost-plus-10%) is misleading: C011 also has a cost-plus-10% component. **Proof** C011 p2: "Upon each anniversary of the commencement of this Agreement, the Service Fee shall be increased by a percentage that reflects the actual increases in the Provider’s cost of providing the Services, if any. All materials and labor required to provide any Repairs or any other services or other work not specified in Section 2.1(a) hereof requested by the Company shall be billed to the Company, in addition to the Service Fee as adjusted, at a rate equal to the Provider’s actual cost plus 10% service/overhead fee." | Add to C011 side: Service Fee increases each anniversary by the Provider's actual cost increase; Repairs and out-of-scope work billed at actual cost plus 10%. Extend the C011 quote to cover these sentences. |
| Q016 | A060 | test | comparison | FAIL | INCOMPLETE | C024 side omits reimbursement of Out-of-Pocket Costs on top of cost plus 10%. **Proof** C024 p3: "In addition to such amount, in the event that Provider incurs reasonable and documented out-of-pocket expenses in the provision of any Service, including, without limitation, license fees and payments to third-party service providers or subcontractors (such included expenses, collectively, “Out-of-Pocket Costs”), Recipient shall reimburse Provider for all such Out-of-Pocket Costs." | Add 'plus reimbursement of reasonable documented Out-of-Pocket Costs' to the C024 side and extend the 2.2(a) quote. |
| Q017 | A024 | test | exact | PASS | - | Quote on C007 p5 under 'V.' item 'D.'. Correct. Wire details are '{***}', which is irrelevant to the question. | - |
| Q018 | A083 | test | exact | PASS | - | C015 p13 '16. G. CHOICE OF LAW' verified. | - |
| Q019 | A068 | test | exact | PASS | - | C022 p2 2.5 verified (printed '2.5.'). | - |
| Q020 | A096 | test | exact | PASS | - | C022 p4 6.1(b) verified (6.1 lead-in on p3, (b) on p4). | - |
| Q021 | A040 | dev | exact | PASS | - | C001 p2, 6(b): "Transportation shall be arranged by Flotek." | - |
| Q022 | A104 | dev | exact | PASS | - | C001 p4 clause 27 verified. | - |
| Q023 | A089 | dev | exact | PASS | - | C002 p2 'Article 2 Orders and Delivery' item '2)' verified. | - |
| Q024 | A088 | dev | exact | PASS | - | C003 p2 clause 1.6 verified. | - |
| Q025 | A093 | dev | exact | PASS | - | C003 p10 12.1 verified; document title is 'MASTER SUPPLY AGREEMENT'. | - |
| Q026 | A022 | dev | exact | PASS | - | Quote on C004 p3 under '2.1 Provision by the Manufacturer'. Correct. | - |
| Q027 | A050 | dev | exact | PASS | - | C004 p5, 5.1 Shipping, quote verbatim. | - |
| Q028 | A003 | dev | exact | PASS | - | Quote on C005 p5 in 4.3 'Precursor and Reference Standards'. Answer correct and complete. | - |
| Q029 | A058 | dev | exact | PASS | - | C006 p11 6.1 verified (sentence sits mid-clause in 6.1 'Payment Terms and Reports'). | - |
| Q030 | A090 | dev | exact | PASS | - | C006 p18 '12.3. Governing Law.' verified. | - |
| Q031 | A032 | dev | exact | PASS | - | C009 p3, 6. CHARGES; quote verbatim including the source typo 'jurisdisctions'. | - |
| Q032 | A085 | dev | exact | PASS | - | C010 p5: sentence sits inside 16(a) after the '(collectively, the "Codes")' list and before 16(b). Verified. | - |
| Q033 | A064 | dev | exact | PASS | - | C012 p11 10.3 verified. | - |
| Q034 | A023 | dev | exact | PASS | - | Quote on C013 p7 under '10.3 Entire Agreement; Amendments'. The answer includes the 'except as otherwise expressly provided' qualifier. | - |
| Q037 | A038 | dev | multi_clause | PASS | - | C002 p2, Article 2 items 2) and 4), both quotes verbatim. | - |
| Q038 | A005 | test | multi_clause | PASS | - | VI.A quote on C007 p5, VI.C quote on C007 p6 (text uses non-breaking spaces; matches after normalisation). Both parts of the answer supported. Multi-clause fits. | - |
| Q039 | A016 | test | multi_clause | PASS | - | 2.2 and 2.3 both on C011 p2. Both parts answered. Two distinct clauses, so multi_clause holds. | - |
| Q041 | A091 | dev | multi_clause | PASS | - | C010 p5 17(b) and 16(a) verified. Two unrelated clauses stitched together, but it is a valid multi_clause question. | - |
| Q042 | A074 | dev | multi_clause | FAIL | INCOMPLETE | Question asks which infrastructure costs are excluded; answer lists only communication lines and local servers, omitting network infrastructure and micro computing material (PCs and printers). **Proof** C016 p8: "The costs of the communication lines, the network infrastructure, the local servers, the micro computing material (PC and printers) are the Customer’s responsibility and it is not included in the total annual amount defined in this Agreement." | Answer: 'EUR 200,000 excluding taxes; communication lines, network infrastructure, local servers and micro computing material (PCs and printers) are the Customer's responsibility and excluded.' |
| Q043 | A042 | dev | multi_clause | FAIL | INCOMPLETE | Answer states disputes must be brought 'exclusively' in Tel-Aviv-Jaffa courts but omits the carve-out in 17.9.4 preserving the right to seek injunctions before the competent Court. **Proof** C018 p25: "17.9.4. The foregoing shall not affect the right of the parties to seek injunctions before the competent Court." | Add: 'without affecting either party's right to seek injunctions (17.9.4)' and cite 17.9.4 as evidence. |
| Q044 | A059 | dev | multi_clause | PASS | - | C021 p4 6.1 and 6.3 verified. | - |
| Q045 | A102 | test | multi_clause | PASS | - | C022 p2 2.5 and 2.6 verified. | - |
| Q046 | A084 | test | multi_clause | FAIL | INCOMPLETE | Compensation under 2.2(a) is not only cost plus 10%: the same clause adds reimbursement of reasonable documented Out-of-Pocket Costs on top of that amount. The gold answer omits this second component. **Proof** C024 p3: "In addition to such amount, in the event that Provider incurs reasonable and documented out-of-pocket expenses in the provision of any Service, including, without limitation, license fees and payments to third-party service providers or subcontractors (such included expenses, collectively, “Out-of-Pocket Costs”), Recipient shall reimburse Provider for all such Out-of-Pocket Costs." | Answer: 'Provider's actual cost of providing the Services plus a 10% service fee, plus reimbursement of reasonable documented Out-of-Pocket Costs; Provider must continue performing pending resolution of any invoice dispute.' Extend the 2.2(a) quote to include the Out-of-Pocket Costs sentence (or narrow the question to 'the service fee'). |
| Q047 | A079 | dev | multi_clause | PASS | - | Both quotes verified on C020 p6 under '12. Termination. This Agreement shall terminate (a) ... (b) ...'. Answer matches. 12(a)/12(b) are separate clause nodes, so multi_clause is acceptable. | - |
| Q048 | A080 | test | multi_clause | PASS | - | C015 p12, '15. TERM.' A and B verified. No amendment to the term found (only 16(B) generic amendments clause). Answer correct. | - |
| Q050 | A036 | test | negation | FAIL | CATEGORY | Not a negation question. The clause grants a positive right and the gold answer is 'Yes' with a notice period; nothing turns on what is not permitted or on an exception. Fits exact (or numeric for the 30 days). **Proof** C022 p2: "Client may terminate this Agreement on thirty (30) days written notice without cause." | Recategorise as exact, or rewrite as a true negation, e.g. 'May CRO terminate the agreement without cause?' (answer: No; CRO can only terminate for material breach under 4.1 or insolvency under 4.4). |
| Q051 | A028 | test | negation | PASS | - | C024 p3, 2.3 Invoice Disputes: "Provider shall continue performing the Services in accordance with this Agreement pending resolution of any dispute." Negation fits. | - |
| Q052 | A004 | test | negation | PASS | - | Quote on C024 p4, '2.4 No Right of Setoff'. Only setoff/offset clause in the contract. Negation category fits. Minor: the bar also covers amounts owed under 'the Purchase Agreement or otherwise', which the answer's 'under the agreement' slightly understates, but the yes/no answer is unaffected. | - |
| Q053 | A018 | dev | negation | PASS | - | Quote on C003 p2 under 1.8. Negation fits. | - |
| Q054 | A046 | dev | negation | PASS | - | C001 p3, 17 Other Sales and Purchases, quote verbatim. | - |
| Q055 | A071 | dev | negation | PASS | - | C002 p1 Article 1 item 3) verified; no exception or alternative-supplier clause (searched exclusiv, alternative, second source, failure to supply). | - |
| Q056 | A081 | dev | negation | PASS | - | C003 p9 '9.1.2 The Liability Cap will not apply to intentional misconduct and/or gross negligence.' verified. Other exclusions in 9.1.1 are not asked about. | - |
| Q057 | A041 | test | no_answer | PASS | - | C007 p1 under I. DEFINITIONS: "“List Price” means ${***}/Product Unit." Value redacted; only other price definition (Transfer Price, p2) is also ${***}. No unredacted list price anywhere. | - |
| Q058 | A014 | test | no_answer | PASS | - | Quote on C007 p2 under 'I. DEFINITIONS'. Value is '${***}'. Searched 'Transfer Price', '$', 'price', 'dollar', 'per vial': no unredacted Transfer Price anywhere. 'List Price' (p1) is also redacted. | - |
| Q059 | A045 | test | no_answer | PASS | - | C022 p6: 'BANKING DETAILS' followed by '[***]'. No account number anywhere else. | - |
| Q060 | A006 | dev | no_answer | PASS | - | Quote on C002 p2, Article 2 item '3)'. Days value is '[***]'. 'Master Batch Record' appears nowhere else in C002. | - |
| Q061 | A051 | dev | no_answer | PASS | COSMETIC | Location label and scope: the hourly rate is in the Billing Rate Schedule for Non-Covered Services (Exhibit D-1) and applies to Non-Covered Services only; the escalation rate in item 4 is also redacted. **Proof** C013 p18: "Payment for Non-Covered Services shall be on a Time & Materials Basis per the following schedule:" | Answer: 'redacted ($[*] per hour) in item 1 of the Billing Rate Schedule for Non-Covered Services (Exhibit D)'. |
| Q062 | A044 | dev | no_answer | PASS | COSMETIC | Location label: the item sits under the 'Billing Rate Schedule for Non-Covered Services' (Exhibit D-1) on the Exhibit D page, and applies only to Non-Covered Services billed on time and materials. **Proof** C013 p18: "Billing Rate Schedule for Non-Covered Services Payment for Non-Covered Services shall be on a Time & Materials Basis per the following schedule: Exhibit D-1" | Answer: 'redacted ([*] percent) in item 2 of the Billing Rate Schedule for Non-Covered Services (Exhibit D)'. |
| Q063 | A063 | dev | no_answer | PASS | - | C019 p2 'Datec Contact Details' followed only by [*****] blocks. No Datec phone number anywhere unredacted (only blank form fields on p57 and 'one primary Help Desk contact phone number' on p19 with no number). Question presumes a phone number is among the redacted items, which cannot be confirmed;  | - |
| Q064 | A070 | test | no_answer | PASS | - | C024 p3 2.2(c) verified. | - |
| Q065 | A076 | dev | no_answer | PASS | - | C002 p2 Article 3 item 3) verified; period is [***] days. | - |
| Q066 | A092 | dev | no_answer | PASS | - | C003 p4 4.2 reads 'Ownership in the Intellectual Property Rights, if any, of any developments and/or modifications to the Ingredients during the Term shall be [***].' Redaction confirmed. No other clause allocates ownership of developments/modifications. Distractor 4.1 (each Party retains pre-existi | - |
| Q067 | A067 | dev | no_answer | PASS | - | C005 p10 11.2 verified; cap is [***]. | - |
| Q068 | A019 | dev | no_answer | PASS | - | Quote on C001 p1 in '1. Definitions'. Value is '$[***]'. No other Margin figure in the contract. The Terpene Cost overhead allocation '$[***] per pound' (p1) is a different redacted amount. | - |
| Q069 | A072 | dev | no_answer | PASS | - | C002 p1 Article 1 item 2) verified; Field is [***]. Distractors (preamble recitals, p1) both verified; the orphan-disease recital strongly invites a wrong Field answer, the AMG recital weaker but plausible. | - |
| Q070 | A007 | dev | no_answer | FAIL | INCOMPLETE | The gold quote ends at 'provided however that:'. The provisos on the next page carve the cap out entirely for confidentiality breaches, indemnities and intentional misconduct/gross negligence. The answer only says the cap is redacted and omits these exceptions. **Proof** C003 p9: "9.1.1 The Liability Cap will not apply to any (1) material confidentiality breach under Section 5, and/or (2) indemnification obligations under Section 7.1. 9.1.2 The Liability Cap will not apply to intentional misconduct and/or gross negligence." | Answer: 'The Liability Cap amount is redacted ([***]) in clause 9.1; it does not apply to material confidentiality breaches, Section 7.1 indemnities, or intentional misconduct/gross negligence (9.1.1, 9.1.2).' Add 9.1.1 and 9.1.2 (p9) as evidence. |
| Q070 | A007 | dev | no_answer | FAIL | INCOMPLETE | The listed distractor (7.5.1 CGL insurance) is itself redacted, so it cannot lead to a specific wrong cap figure; the wrong answer it invites is indistinguishable from the right one. The clauses that actually invite a wrong numeric cap are the unredacted insurance limits in 7.5.3 and 7.5.4 on p8. **Proof** C003 p8: "Employers Liability $500,000 each accident 7.5.4 Auto Liability $1,000,000 combined single limit." | Replace or supplement the distractor with 7.5.4 'Auto Liability $1,000,000 combined single limit.' (p8) and 7.5.3 'Employers Liability $500,000 each accident' (p8). |
| Q071 | A002 | dev | no_answer | PASS | - | Quote on C005 p4 under 3.5 'Pricing and Payment Terms'. Value is literally '[***]' in the text. 3.5 points to Schedule 1 for payment terms; Schedule 1 (p14) is itself '[***]' apart from the Production Standby Fee, so no unredacted payment period exists anywhere. Convention note: redacted-value quest | - |
| Q072 | A054 | dev | no_answer | PASS | - | C005 p7 6.1 'shall continue for a period of [***]' verified; no other statement of term length anywhere in contract (only 'one (1) year' renewal in 6.2, which is a valid distractor; 'expiry date' on p7 5.2 refers to product expiry). Quote omits the heading word 'Term.' that starts 6.1, which is fine | - |
| Q073 | A069 | dev | no_answer | PASS | - | C006 p5 2.1(a) verified; amount '$*** ( *** US dollars)'. | - |
| Q074 | A026 | dev | no_answer | FAIL | INCOMPLETE | The listed distractor (6.2) does not invite a wrong number of years: it contains no number and is the clause a correct abstention should point to. The clause that does invite a wrong numeric answer is the 20-year confidentiality term, which is not listed. **Proof** C006 p9: "each party agrees that, for the term of this Agreement and for 20 years thereafter, it shall keep confidential and shall not publish or otherwise disclose" | Add 5.1 (p9, '20 years thereafter') as the distractor. Either move 6.2 to evidence or set the answer to 'Not stated: the contract only requires retention for a period consistent with Integra's Records Retention Policy (6.2).' |
| Q075 | A061 | dev | no_answer | PASS | - | C008 p2 2(c) verified; rate shown as $[*]. The page-1 overage rate ('Support will be charged at [*] per hour') is also redacted, so no unredacted hourly rate exists. | - |
| Q076 | A049 | dev | no_answer | PASS | - | C008 p3 5(a): "MMMW reserves the right to apply [*] finance charges." Rate redacted. Distractor (CPI cap, same clause) plausibly invites a wrong 'rate' answer. No rate elsewhere. | - |
| Q077 | A035 | test | numeric | PASS | - | C007 p5, VI.A: "The Term will be 3 years from Effective Date with an automatic 2 year term extensions unless otherwise advised by one of the Parties." No amendment found. | - |
| Q078 | A057 | test | numeric | PASS | - | C007 p6 VI.D verified; applies to termination by either Party for any reason, which the question's framing covers. | - |
| Q079 | A025 | test | numeric | PASS | - | Quote on C007 p6 under 'VI.' item 'C.'. Correct. VI.B.3 insolvency termination is immediate and is a different trigger. | - |
| Q081 | A052 | test | numeric | PASS | - | C011 p1, 1.3 Termination of Term, quote verbatim. | - |
| Q083 | A020 | test | numeric | PASS | - | Quote on C011 p2 under 2.3. Correct. The anniversary increase applies only after the first twelve months, so it is outside the question's scope. | - |
| Q084 | A031 | test | numeric | PASS | - | C011 p3, 4.3 Maintenance of Insurance, quote verbatim. Answer's 'relevant' paraphrases 'related to the performance of the Services'. | - |
| Q085 | A030 | test | numeric | PASS | - | C015 p4, 5. PAYMENTS TO VIP, A.: "The minimum monthly fee shall not be less than five thousand dollars ($5,000) per month (as applicable, \"Minimum Fee\")." No amendment altering it found. | - |
| Q087 | A075 | test | numeric | PASS | - | C015 p12 15.A verified. | - |
| Q088 | A009 | test | numeric | PASS | - | Quote on C015 p12 under '15. TERM.' item 'B.'. Answer correct; numeric fits. | - |
| Q089 | A098 | test | numeric | PASS | - | C022 p2 clause printed as '2.4' (there is no printed 2.3) verified. | - |
| Q090 | A094 | test | numeric | PASS | - | C024 p3 2.2(b)(ii) verified. | - |
| Q092 | A053 | test | paraphrase | PASS | - | Quote verified C007 p5 under 'V. REPORTS AND PAYMENTS' / 'B.'. Question rewords 'considered sold' as 'count as a sale'; paraphrase acceptable. | - |
| Q093 | A099 | test | paraphrase | PASS | - | C011 p3 3.1 verified. Question shares generic words (access, equipment, service) but not the answer-bearing terms 'full and free' or '24/7'; paraphrase is acceptable, if weak. | - |
| Q094 | A073 | test | paraphrase | PASS | - | C015 p12 15.F verified. Answer drops 'if any', immaterial. | - |
| Q095 | A095 | test | paraphrase | FAIL | CATEGORY | Not a paraphrase. The question reuses the clause's distinctive terms 'conflict', 'Agreement', 'Project-specific Addend(a)' and 'prevail'. **Proof** C022 p2: "In the event of a conflict between the terms of this Agreement and the Project-specific Addenda the terms of this Agreement shall prevail unless specifically stated in the Project-specific Addenda." | Recategorise as exact, or reword (e.g. 'If the master terms and a study-specific add-on disagree, which one wins?'). |
| Q097 | A027 | test | paraphrase | PASS | - | Quote found C024 p3 under 2.2(a): "Provider's actual cost of providing the Services plus a 10% service fee". Question avoids the answer terms (actual cost, service fee); paraphrase acceptable. | - |
| Q098 | A103 | dev | paraphrase | FAIL | CATEGORY | Not a paraphrase. The question restates 'active Production Orders' and 'termination' from the clause; only the answer verb differs. **Proof** C005 p8: "Upon termination of this Agreement for any reason whatsoever: ... (b) all then active Production Orders shall be deemed to have been cancelled by FUSION as of the date of termination of this Agreement." | Recategorise as exact, or reword (e.g. 'What is the status of open manufacturing orders if the supply deal ends?'). |
| Q099 | A001 | dev | paraphrase | PASS | - | Quote found on C002 p2 under 'Article 2 Orders and Delivery', item '4)'. Answer complete. Paraphrase OK: question does not reuse 'certificate of analysis', 'batch records' or 'invoice'. Article 4(2) (p3) requires CoA and DMF 'Upon execution of this Agreement and any purchase order', which is per ord | - |
| Q100 | A065 | dev | paraphrase | PASS | - | C003 p1 1.3 verified; no competing precedence clause. | - |
| Q102 | A077 | dev | paraphrase | FAIL | CATEGORY | Labelled paraphrase but the question copies the clause's distinctive wording ('last day of a ... time period is not a business day') nearly verbatim. **Proof** C005 p11: "If the last day of a time period is not a business day, the time period shall end on the next business day." | Recategorise as exact, or reword, e.g. 'If a deadline falls on a weekend or holiday, when does it actually expire?' |
| Q103 | A043 | dev | paraphrase | FAIL | CATEGORY | Weak paraphrase: the question reuses the clause's distinctive phrases 'increase in charges' and 'forthcoming service', so lexical retrieval matches directly. **Proof** C008 p3: "If MMMW notifies the Customer of any increase in charges in accordance with paragraph (a) above, the Customer may cancel the forthcoming service by advising MMMW in writing within thirty (30) days after notification of the change." | Reword, e.g. 'If MMMW announces it is raising its prices, how can the Customer back out of the next service period?', or recategorise as exact. |
| Q104 | A100 | dev | paraphrase | FAIL | CATEGORY | Not a paraphrase. 'proprietary information' and 'ends or is cancelled' are a direct morphological restatement of the clause wording. **Proof** C008 p3: "On the ending or cancellation of this Agreement any proprietary information shall be destroyed or returned to MMMW." | Recategorise as exact, or reword (e.g. 'What must the customer do with MMMW's confidential materials once the contract is over?'). |
| Q105 | A101 | dev | paraphrase | PASS | - | C009 p3 clause 6 (CHARGES) verified. Question reuses the defined term 'Annual Maintenance Charge', which is hard to avoid; borderline paraphrase but not flagged. | - |
| Q107 | A082 | dev | paraphrase | FAIL | CATEGORY | Not a paraphrase. The question reuses the clause heading 'Software Update Service' verbatim and the answer is the clause's own four-item list near-verbatim; this is an exact question. **Proof** C010 p3: "(a) SOFTWARE UPDATE SERVICE As part of the Software Update Service, Garman shall provide to Sparkling as soon as reasonably available:" | Recategorise as exact, or reword the question away from the heading (e.g. 'What does Garman have to deliver to keep the licensed software current?'). |
| Q108 | A033 | dev | paraphrase | PASS | - | C010 p5, 17(a) quote verbatim. Good paraphrase (question avoids 'perpetually', 'Fee Schedule'). | - |
| Q109 | A078 | dev | paraphrase | PASS | - | C012 p10 9.1 verified; answer complete. Borderline paraphrase: question reuses 'Final Work Plan' (defined term, unavoidable) and 'would otherwise expire'; core predicate reworded ('remain unfinished'), so left as paraphrase. | - |
| Q110 | A039 | dev | paraphrase | FAIL | CATEGORY | Not a paraphrase: the question reuses the clause's distinctive terms 'assign', 'Affiliate' and 'prior written consent'. The answer turns on an exception to the consent requirement, which is a negation question. **Proof** C012 p11: "A party may assign this Agreement to any Affiliate. Otherwise, neither party may assign this Agreement without the other party's prior written consent (not to be unreasonably withheld)." | Recategorise as negation, or reword away from the clause terms (e.g. 'Does handing the contract to a group company need the other side's sign-off?') to keep it as paraphrase. |
| Q111 | A055 | dev | paraphrase | PASS | - | C014 p6 clause 11 verified. Note clause 2.x (p2, line 'E.piphany's entire liability') limits remedies for unsatisfactory services but is a separate remedy clause, not the cap. | - |

## Per-question results: numeric drafts

| id | audit id | split | category | verdict | severity | finding and proof (contract, page, exact text) | suggested fix |
|-|-|-|-|-|-|-|-|
| Q951 | A086 | dev | numeric | PASS | COSMETIC | The answer's parenthetical '(otherwise the Term expires December 31, 2023)' is not covered by the evidence quote; it comes from the preceding sentence of the same clause 3. Under the project's numbers-in-quotes check the gold answer itself would fail validation. **Proof** C001 p1: "3. Term. The “Term” shall begin on the date hereof and shall expire December 31, 2023, subject to early termination pursuant to the terms of Section 19." | Extend the quote to start at 'The “Term” shall begin on the date hereof and shall expire December 31, 2023' or drop the parenthetical. |
| Q952 | A097 | dev | numeric | FAIL | BLOCKING | The question has two parts and the evidence quote supports only the first. The quote stops at 'of the time', so the measurement period ('measured over a calendar month at the point of departure from M&I's communications controller') and 'as prescribed by Customer' in the gold answer are unsupported by the cited quote. **Proof** C017 p10: "at a minimum of ninety-seven point five percent (97.5%) of the time, as prescribed by Customer, measured over a calendar month at the point of departure from M&I's communications controller." | Extend the quote to: 'M&I will ensure that its on-line computing facilities are available for the processing of Customer's on-line transactions at a minimum of ninety-seven point five percent (97.5%) of the time, as prescribed by Customer, measured over a calendar month at the point of departure from M&I's communications controller.' |
| Q953 | A037 | dev | numeric | FAIL | INCOMPLETE | The gold answer asserts a 5% overall cap that the cited evidence (5.3.2) does not contain; it comes from 5.3.4, which is not cited. A grounded system citing only 5.3.2 cannot support that claim. 5.3.4 is also what resolves the overlap between 5.3.1 (3 to 5 Days) and 5.3.2 (up to 10 Days). **Proof** C018 p12: "In any event, the total liquidated damages as per this Section shall not exceed 5% of the Product Price." | Add evidence C018 p12 clause 5.3.4 with that quote (and consider category multi_clause), or drop the cap sentence from the answer. |
| Q953 | A037 | dev | numeric | FAIL | INCOMPLETE | Answer omits the condition that liquidated damages apply only if the delay is not due to a NICE written request, NICE breach or Force Majeure. **Proof** C018 p12: "Any delay from the Due Date of a certain Product in a certain Quarter, not due to a specific written request by NICE or otherwise deriving from a breach of NICE' undertakings hereunder and only to the extent deriving from such breach by NICE, or caused by an event of Force Majeure" | Append: 'provided the delay was not caused by a NICE written request, NICE breach or Force Majeure (5.3)'. |
| Q954 | A062 | dev | numeric | FAIL | BLOCKING | The answer gives four due dates, but the evidence quote stops before them, so the quote does not support the 'when are they due' half of the answer (and the gold would fail the project's own numbers/dates-in-quote check). **Proof** C014 p10: "YEAR 2 $50,710.00 due and payable in four (4) equal quarterly installments of $12,677.50 on: July 1, 2001, October 1, 2001 January 1, 2002 and April 1, 2002." | Extend quote to: 'YEAR 2 $50,710.00 due and payable in four (4) equal quarterly installments of $12,677.50 on: July 1, 2001, October 1, 2001 January 1, 2002 and April 1, 2002.' |
| Q954 | A062 | dev | numeric | FAIL | COSMETIC | Section 6.0 is in Exhibit A (heading 'EXHIBIT A' precedes it; Exhibit B starts later on p10), not the main agreement; clause label lacks the exhibit path. **Proof** C014 p10: "6.0 ANNUAL MAINTENANCE FEES" | clause_number 'Exhibit A 6.0'. |
| Q955 | A010 | dev | numeric | PASS | - | Quote on C009 p2 under '2. TERM OF AGREEMENT'. The added detail (one-year renewals at XIMAGE's then prevailing rates) is supported by the same clause. | - |
| Q956 | A056 | dev | numeric | PASS | - | C004 p9 14.8 verified. | - |
| Q957 | A087 | dev | numeric | PASS | - | C025 p5 clause 8(a) verified (the clause starts on p4, the cap sentence is on p5). Agent is 'Mellon Investor Services LLC (operating with the service name BNY Mellon Shareowner ...)'. Optional: Exhibit B (p14) lists 'Stock Transfer Administration (Annual Fee, payable monthly) $ 18,000.00', so the ca | - |
| Q958 | A008 | dev | numeric | PASS | COSMETIC | The text is unnumbered but sits under the heading 'EXHIBIT D SERVICES FEE SCHEDULE'. clause_number '' is allowed, but 'Exhibit D' would be more precise for mapping. **Proof** C013 p18: "EXHIBIT D SERVICES FEE SCHEDULE" | Set clause_number to 'Exhibit D' if the clause mapper supports exhibit headings. |

## Re-audit after fixes (15 Oct 2026)

The 27 changed or added questions were re-audited blind by a fresh subagent: 25 PASS, 2 FAIL (Q011 INCOMPLETE, Q070 CATEGORY). Both were fixed once more; see reports/label_changes.md, "Re-audit of changed and new questions".
