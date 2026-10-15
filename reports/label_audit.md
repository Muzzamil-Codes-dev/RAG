# Gold label audit

Independent audit of the gold labels, 15 Oct 2026. The gold file was not edited.

## Result

| group | audited | pass | fail | fail rate |
|-|-|-|-|-|
| agent_drafted | 17 | 11 | 6 | 35% |
| human-written (sample) | 15 | 10 | 5 | 33% |

**Both groups exceed the 15% failure threshold.** Agent-drafted fails: Q123, Q129, Q131, Q134, Q135, Q136. Human-written fails: Q040, Q096, Q101, Q106, Q112.

No failure was a missing quote: every evidence and distractor quote was found on its stated page. The failures are clause-number form (4), incomplete answers (3), category (3), and portfolio scope or evidence (2).

## Method

- **Auditor:** a fresh subagent that had not seen label_changes.md, the drafting work, the codebase or results. It worked in a scratchpad folder holding only the 17 contract PDFs the audit set cites, plus `audit_questions.json`.
- **Blinding:** the questions were shuffled (seed 20261016) with `notes` removed, so the auditor could not tell agent-drafted from human-written questions.
- **Checks per question:**
  - the quote is on the page and the clause number is right;
  - the evidence supports the answer;
  - the answer is complete;
  - the category is right;
  - for no_answer, absence is confirmed by searching the whole contract (terms recorded below);
  - for near-misses, the distractor invites the wrong answer;
  - for redactions, the value really is redacted.
- **Audit set:**
  - all 17 questions tagged agent_drafted, including Q013 (rewritten).
  - 15 human-written questions, sampled with `random.Random(20261015)`: 9 from the 76 human-written dev questions, then 6 from the 43 human-written test questions, each drawn from sorted IDs. Sample: Q002, Q004, Q009, Q035, Q036, Q040, Q049, Q080, Q082, Q086, Q091, Q096, Q101, Q106, Q112.
- **Isolation caveat:**
  - The system Python had no PyMuPDF, so the auditor ran `.venv\Scripts\python.exe -I` from the project folder. It reports reading no project files, but it did go outside its folder to find the interpreter.
  - The drafter for the new numeric questions used Anaconda's pypdf and stayed in its folder.

## Verification of the failures

I re-checked the factual claims against the parser's extracted text:
- **Q123:** 5.4 continues "provided, however, that this limitation shall not apply with respect to any claims arising out of or relating to clause 6 ..., indemnification obligations or damages arising from a party's gross negligence or willful misconduct". Confirmed.
- **Q136:** the full line is "a fee of $45,000 per month shall apply to [***]." Confirmed.
- **Q040:** C008 2(d) is "upon thirty days prior written notice, may cancel this Agreement at the end of the Initial Term and thereafter on each anniversary". Confirmed.
- **Q134:** C001 clause 27 and C003 12.1 are governed by Delaware law. Confirmed.
  - **Context:** the auditor did not see the notes, which scope Q134 to the hold-out register. Under that scope "two contracts" is correct.
  - **Remaining problem:** the question text says only "the register", which is ambiguous to anyone (or any system) without that scope. The clause-number failure (C011 "(a)", C015 "G") stands either way.
- **Bare sub-labels:** Q129, Q131, Q135 and Q134 use bare labels such as "(a)". `validate_gold.py` accepts these because it compares only the deepest label. They are the only 5 such rows in the gold file, and all are agent-drafted.

## Severity re-classification (sample failures)

Scheme:
- **BLOCKING:** wrong clause or page, the quote does not support the answer, the answer is wrong, or a no_answer question's answer exists.
- **INCOMPLETE:** the answer is right but misses a condition or exception.
- **CATEGORY:** the category is wrong.
- **COSMETIC:** would not change scoring.

The proving text below is from the PyMuPDF text of the cited page.

| id | group | severity | proving text (contract, page) | why |
|-|-|-|-|-|
| Q112 | human | BLOCKING | Q112 cites no evidence. C024 p1: "by and between [ * * * ]" | "25 of 25" counts the five hold-out contracts, so it is the wrong answer for a dev question under the two-way rule (the dev register is the 20 non-hold-out contracts). No evidence is attached, so the count cannot be checked, and C024's counterparty name is redacted. |
| Q040 | human | INCOMPLETE | C008 p2, 2(d): "Customer, upon thirty days prior written notice, may cancel this Agreement at the end of the Initial Term and thereafter on each anniversary of the end of the Initial Term." | Drops the timing condition: cancellation only at the end of the Initial Term or an anniversary. |
| Q123 | agent | INCOMPLETE | C022 p3, 5.4: "provided, however, that this limitation shall not apply with respect to any claims arising out of or relating to clause 6 (Inventions and Proprietary Information), indemnification obligations or damages arising from a party's gross negligence or willful misconduct." | The answer describes the cap without its carve-outs. |
| Q136 | agent | INCOMPLETE | C005 p14, Schedule 1 item 4: "Production Standby Fee: a fee of $45,000 per month shall apply to [***]." | The answer omits that what the fee applies to is redacted; needs requires=redaction. |
| Q096 | human | CATEGORY | C022 p4, 8.3: "CRO will inform Client in writing immediately of any suspected fraud." Question: "How must CRO notify Client of suspected fraud?" | Reuses CRO, Client and suspected fraud; this is exact, not paraphrase. |
| Q101 | human | CATEGORY | C004 p6, 6.2: "maintain product liability insurance ... which policy shall name the Manufacturer as Additional Insured." Question: "Who must be named as Additional Insured on the Customer's product liability insurance?" | Reuses the distinctive terms; this is exact. |
| Q106 | human | CATEGORY | C010 p5, 17(b): "shall certify to Garman within thirty (30) calendar days of termination". Question: "After termination under Section 17(b), what must Sparkling certify to Garman, and by when?" | Reuses Section 17(b), certify and Garman; this is exact. |
| Q129 | agent | COSMETIC | C008 p3: "5. CHARGES (a) Charges will be invoiced and are payable within thirty (30) days" | Label "(a)" should be "5(a)". The clause ID comes from the quote location, so scoring is unaffected. |
| Q131 | agent | COSMETIC | C006 p8: "4.3. Termination for Cause. ... (a) Material Breach." | The distractor label "(a)" should be "4.3(a)". |
| Q135 | agent | COSMETIC | C006 p8: "(c) Transition. After early termination ... subject to payment of all amounts payable to Pco[Med]" | Label "(c)" should be "4.4(c)". The auditor's "subject to payment is outside the quote" is not a defect: the condition is in the same clause. |
| Q134 | agent | COSMETIC | C001 p4, 27: "governed by and construed in accordance with the laws of the state of Delaware"; C003 p10, 12.1: "governed by the laws of the State of Delaware" | Correct under its documented scope (the hold-out-only register, LIMITATIONS.md §8). The auditor saw no notes and read "the register" as all 25 contracts. Labels "(a)" and "G" should be "5.9(a)" and "16(G)". |

| severity | agent_drafted | human | total |
|-|-|-|-|
| BLOCKING | 0 | 1 | 1 |
| INCOMPLETE | 2 | 1 | 3 |
| CATEGORY | 0 | 3 | 3 |
| COSMETIC | 4 | 0 | 4 |

Excluding COSMETIC, the non-cosmetic failure rates are 2 of 17 (12%) agent-drafted and 5 of 15 (33%) human-written.

**BLOCKING is structurally more than 2.** Q113 to Q120 are built exactly like Q112: dev portfolio answers counted over all 25 contracts ("17 of 25", "24 of 25" ...) with no evidence. That makes 9 BLOCKING questions, so the full audit was run (reports/label_audit_full.md). Q113 to Q120 were not sent to the auditor because their defect is known and identical.

## Patterns across the gold set

1. **Bare sub-labels pass the clause-number check.** `check_clause_numbers` should require the full printed path (5(a), 4.3(a), 4.4(c), 5.9(a), 16(G)). Mapping is unaffected, because clause IDs come from the quote's location, not the label.
2. **The sampled paraphrase questions are lexical copies.** All three in the sample (Q096, Q101, Q106) reuse the clause's distinctive terms, so they test exact lookup, not paraphrase retrieval. The other paraphrase questions are probably similar and need checking.
3. **Dev portfolio questions aggregate the full 25-contract register.** That register includes the five hold-outs:
   - Q112 to Q120 have no evidence rows, so `check_split_rule` cannot see them.
   - Q112's "25 of 25" counts hold-out contracts, which breaks the two-way rule for dev.
   - The C024 counterparty is also redacted ("by and between [ * * * ]"), so "25 of 25 recorded" depends on how the register treats a redacted name.
4. **Incomplete answers drop carve-outs and conditions** (Q040, Q123, Q136). The completeness check should become part of review.
5. **Q136 should be tagged `requires=redaction`.** The fee is $45,000 per month, but what it applies to is redacted.
6. **Q125's second distractor** (the cost-increase sentence in 2.3) explains why the figure is unknown rather than inviting a wrong answer. It passed, with a note.

## Per-question results: agent_drafted

| id | split | category | verdict | failed checks | reasons |
|-|-|-|-|-|-|
| Q013 | test | comparison | PASS | - | C007 VI.C (p6): 30 days after written notice. C022 4.1 (p2): 'cure such breach within thirty (30) days after receipt of written notice of the other party's intention to terminate'. Both sides are correct. |
| Q121 | test | multi_clause | PASS | - | The preamble (unnumbered, p1), 3.1 and 3.2 (p4) all match. The answer is complete for what is asked. Minor: the printed 3.1 text is garbled ('This Agreement be deemed effective as of the Effective Date, Agreement and shall terminate on December 31, 2020'), but the quote matches it. |
| Q122 | test | clause_number | PASS | - | The quote is on C015 p14 at '16. MISCELLANEOUS' para M ('LIMIT A TIONS OF ACTIONS'), so 16(M) is right. Two years from accrual is correct. |
| Q123 | test | clause_number | FAIL | complete | The quote is on C022 p3 at 5.4, and the clause number is right. Completeness fails: the answer describes the cap but drops the proviso in 5.4 that the limitation 'shall not apply with respect to any claims arising out of or relating to clause 6 (Inventions and Proprietary Information), indemnification obligations or damages arising from a party's gross negligence or willful misconduct.' That makes the cap look absolute. **Suggested fix:** Either cut the answer to 'Clause 5.4.' or add the carve-outs (clause 6 claims, indemnification obligations, gross negligence or wilful misconduct), and extend the quote to cover them. |
| Q124 | test | no_answer | PASS | - | C007 VI.A (p5) says only 'automatic 2 year term extensions unless otherwise advised by one of the Parties' and gives no notice period. No other clause sets one. The VI.C 30-day cure period (p6) invites '30 days'. Both distractors were found, with the right clause numbers. **Searched:** renew, extension, extend, days, months prior, prior to the end, prior to the expir, non-renewal, otherwise advised, notice |
| Q125 | test | no_answer | PASS | - | No second-year fee figure exists. C011 2.3 sets $40,000/month for the first twelve months, then an increase 'by a percentage that reflects the actual increases in the Provider's cost ... if any', with no amount. Distractor 1 ($40,000) invites the wrong answer. Minor: distractor 2 does not invite a wrong answer; it is the clause that explains why the answer is unknowable. The ideal response is insufficient_evidence that cites 2.3 and explains the cost-based escalator. Check that the scorer does not penalise citing it. **Searched:** Service Fee, per month, $, second year, anniversary, increase, fee, twelve months, Schedule |
| Q126 | test | no_answer | PASS | - | C015 has no non-solicitation or no-hire clause. 'employees' appears only in indemnity and confidentiality text, and 16(O) 'SERVICES FOR OTHERS' is about VIP reusing its own personnel. near_miss=false is reasonable. **Searched:** solicit, hire, hiring, employ, recruit, personnel, staff, induce, non-compet |
| Q127 | dev | numeric | PASS | - | The quote is on C003 p6 at 6.1. 'No less than 12 months prior to the expiration of the then-current term' matches. |
| Q128 | dev | numeric | PASS | - | The quote is on C004 p10 at 14.10. 'AUS $1.00 per book prior to printing' matches. |
| Q129 | dev | numeric | FAIL | clause_number_ok | The quote is on C008 p3 and supports the answer. Clause number fails: the text is printed under '5. CHARGES' as '(a)', so the correct path is 5(a). Q040 cites the next subclause of the same contract as '5(b)', so '(a)' is inconsistent, and C008 has (a) subclauses under sections 1-10. **Suggested fix:** Change clause_number to 5(a). |
| Q130 | dev | no_answer | PASS | - | C001 has no liability cap or limitation-of-liability clause. 14 and 15 are uncapped indemnities, 15 says 'REGARDLESS OF THE NEGLIGENCE', and 16 is an environmental indemnity. The $5,000,000 insurance in 15 is on p3 and does invite '$5,000,000' as a wrong answer. **Searched:** liab, limit, cap, exceed, aggregate, consequential, insurance, indemn, in no event |
| Q131 | dev | no_answer | FAIL | clause_number_ok | Absence confirmed. C006 has no termination-for-convenience right. Section 4 gives only 4.3(a) material breach (60 days' notice) and 4.3(b) bankruptcy (immediate). 4.2 renewal is by mutual agreement. The distractor is on p8 and does invite a '60 days' answer. Clause number fails: the distractor is printed '4.3. Termination for Cause ... (a) Material Breach', and other gold rows use full paths (5(b), 16(a), 16(M)). A bare '(a)' is ambiguous because C006 has many (a) subclauses. **Suggested fix:** Change the distractor clause_number to 4.3(a). **Searched:** convenien, without cause, for any reason, terminat, right to terminate, may terminate, notice, cancel, discontinu |
| Q132 | dev | no_answer | PASS | - | C009 has no governing-law clause. The only law references are 4 (taxes under US law) and 16 (AAA arbitration 'sited in Washington State'). The p5 clause 16 distractor does invite 'Washington State'. **Searched:** law, govern, jurisdic, constru, venue, court, Washington, arbitrat, state of |
| Q133 | test | multi_clause | PASS | - | All three quotes are on C007 p6 under VI.D and VI.E. The answer matches, including 'for any reason whatsoever' (VI.D) and the merchantable-quality buy-back at the price SCIEN paid (VI.E). |
| Q134 | test | portfolio | FAIL | clause_number_ok, supports, complete | All five quotes are on their pages. The question asks about 'the contracts in the register', and Q112 says the register has 25 entries. The answer covers only five contracts, and 'Two contracts are governed by Delaware law' is false for the register: C001 p4 clause 27 ('governed by and construed in accordance with the laws of the state of Delaware') and C003 p10 clause 12.1 ('governed by the laws of the State of Delaware') are also Delaware. The other audit contracts also have governing law: C004 England, C006 New Jersey, C008 Indiana, C010 Nova Scotia, C014 California, C016 Spain, C025 New York. Clause numbers also fail: C011 '(a)' is printed under '5.9. Governing Law; Submission To Jurisdiction; Venue' and should be 5.9(a). C015 'G' is printed under '16. MISCELLANEOUS', and should be 16(G), as Q122 uses 16(M). **Suggested fix:** Scope the question explicitly to the five holdout contracts (e.g. 'Among the holdout contracts C007, C011, C015, C022 and C024, which are governed by Delaware law...'), or answer over the whole register. Change clause numbers to 5.9(a) for C011 and 16(G) for C015. |
| Q135 | dev | numeric | FAIL | clause_number_ok | The quote is on C006 p8 and supports the 18 months and the 5/8 carve-out. Clause number fails: it is printed under '4.4. Effects of Termination' as '(c) Transition', and the contract itself calls it 'Section 4.4(c)' in 4.4(b) and 4.4(d). Minor: 'subject to payment of all amounts payable to PcoMed' is in 4.4(c) but outside the quoted span. Extend the quote so every claim in the answer is inside it. The clause also covers Partially Treated Integra Product. **Suggested fix:** Change clause_number to 4.4(c) and extend the quote to '... subject to payment of all amounts payable to PcoMed for such Sales under this Agreement.' |
| Q136 | dev | numeric | FAIL | clause_number_ok, complete | The quote is on C005 p14, but the full printed line is 'Production Standby Fee: a fee of $45,000 per month shall apply to [***].' The answer drops the fact that what the fee applies to is redacted. The fee is conditional, and the condition is unknown, so '$45,000 per month' alone overstates what is known. requires should be 'redaction'. The clause number '4' is item 4 of 'SCHEDULE 1: SUPPLY PRICING', which collides with body Section 4 of the agreement. **Suggested fix:** Answer: '$45,000 per month; the circumstances it applies to are redacted ([***]).' Set requires=redaction, extend the quote to the end of the line including '[***]', and set clause_number to 'Schedule 1, 4'. |

## Per-question results: human-written sample

| id | split | category | verdict | failed checks | reasons |
|-|-|-|-|-|-|
| Q002 | dev | clause_number | PASS | - | The quote is on C003 p2, printed as 1.6. |
| Q004 | dev | clause_number | PASS | - | The quote is on C010 p5. It is the paragraph after the (1)-(5) list in Section 16(a), before 16(b), so 16(a) is correct. Minor: PyMuPDF puts the 16. SOURCE CODE ESCROW heading at the end of p4, but the quoted text is on p5. |
| Q009 | dev | comparison | PASS | - | C002 p4, Article 5 1): 'at least three calendar months before the expiration of the then current Term'. C025 p2, clause 2: 'at least 60 days prior to the end of the Initial Term, or any successive three-year term'. Both sides are correct. |
| Q035 | dev | exact | PASS | - | The quote is on C014 p6 under '13. GENERAL'. 'California law.' matches. |
| Q036 | dev | exact | PASS | - | The quote is on C016 p15 at 17.1. Minor: 16.3.3 on p14 ('It will be governed by the laws of Spain') covers the arbitration, but it agrees with 17.1. |
| Q040 | dev | multi_clause | FAIL | complete | Both quotes are on the stated pages, and 2(d) and 5(b) are correct. Completeness fails. 2(d) says the Customer may cancel 'at the end of the Initial Term and thereafter on each anniversary of the end of the Initial Term'. The answer gives only the 30-day notice, which implies cancellation is allowed at any time. **Suggested fix:** Answer: 'Customer may cancel on thirty days' prior written notice, effective only at the end of the Initial Term or on any later anniversary of it (2(d)). If MMMW gives notice of a charge increase under 5(a), Customer may cancel the forthcoming service by advising MMMW in writing within 30 days of that notice; otherwise the change is deemed accepted (5(b)).' |
| Q049 | test | negation | PASS | - | The quote is on C007 p7, a bullet under X 'B. WARRANTIES', so X.B is right. Negation category fits. |
| Q080 | test | numeric | PASS | - | The quote is on C011 p1 at 1.2. The answer matches. Minor: the 1.3 180-day termination right is a natural distractor for this question. |
| Q082 | test | numeric | PASS | - | The quote is on C011 p2 at 2.2. '24 hours per day, seven days per week' matches. |
| Q086 | test | numeric | PASS | - | The quote is on C015 p5 under '5. PAYMENTS TO VIP' para D, so 5(D) is right. Minor: the answer drops 'for which a time for payment is not otherwise specified', but the question already contains that condition. |
| Q091 | test | numeric | PASS | - | The quote is on C024 p4 at 3.2. Both parts are supported: at least 90 days' prior written notice, and Recipient remains liable for services rendered and authorised expenses. Minor: the category is half numeric. The clause also allows termination 'in whole or in part' by either party. |
| Q096 | test | paraphrase | FAIL | category_ok | The quote is on C022 p4 at 8.3, and the answer is right. Category fails: the question ('How must CRO notify Client of suspected fraud?') reuses 'CRO', 'Client' and 'suspected fraud' from the clause and swaps only inform to notify. It is an exact-match question, so it does not test paraphrase retrieval. **Suggested fix:** Change category to exact, or reword it away from the clause, e.g. 'What does the research organisation have to do if it thinks someone may be falsifying or cheating on the work?' |
| Q101 | dev | paraphrase | FAIL | category_ok | The quote is on C004 p6 at 6.2, and the answer is right. Category fails: the question reuses 'Customer', 'product liability insurance' and 'Additional Insured' verbatim from the clause, so it is not a paraphrase. **Suggested fix:** Change category to exact, or reword, e.g. 'Whose name has to appear on the distributor's insurance policy covering claims from the goods it buys?' |
| Q106 | dev | paraphrase | FAIL | category_ok | The quote is on C010 p5 at 17(b), and the answer is right. Category fails: the question copies 'Section 17(b)', 'certify to Garman' and 'Sparkling' from the clause. That is exact or lexical, not paraphrase. **Suggested fix:** Change category to exact, or reword, e.g. 'If the water company walks away on 90 days' notice, what written confirmation does it owe the software vendor, and how soon?' |
| Q112 | dev | portfolio | FAIL | supports, complete | No evidence is given, so the 25/25 claim cannot be checked against any document. Q134, the other portfolio question, does cite evidence, so this is inconsistent. It is also doubtful on the merits: in C024 p1 the Provider is redacted ('by and between [ * * * ] (the "Provider"), and TELCOSTAR PTE, LTD. ... and Ability Computer & Software Industries Ltd ... (each and both of them "Recipient")'). Whether C024 counts as having a counterparty depends on which side the register records. Only 17 of the 25 contracts were in the audit folder. **Suggested fix:** Add per-contract evidence (the party-identification clause) or state the register snapshot the count comes from. Decide how a redacted counterparty is recorded (C024 Provider = [***]), then recount. If any counterparty is redacted or unknown, '25 of 25' is wrong. |
