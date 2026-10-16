# Retrieval failures: R4_dev

Dataset gold, split dev, git 68e2345, index parser-2.0.0-215590b5ac80b416e9b...

A failure is a scored unit with within-contract Recall@5 < 1. 3 of 81 scored units failed.

| failure_category | count |
|-|-|
| parsing | 0 |
| chunking | 0 |
| metadata | 2 |
| lexical | 0 |
| embedding | 1 |
| ranking | 0 |
| context | 0 |
| generation | 0 |
| label | 0 |

| question category | failures |
|-|-|
| comparison | 1 |
| exact | 1 |
| negation | 1 |

## Q009:C025 (comparison, answered)

**failure_category: embedding** - the query is mostly contract IDs; the reranker demotes clause 2 from R3b's rank 8 to 13 of 58 ('12. Lost Certificates' ranks 1)

- Question: Compare the notice to prevent renewal in C002 and C025. What does each require?
- Gold answer: C002 requires written notice of non-renewal at least three calendar months before the current Term expires. C025 requires written notice at least 60 days before the current or successive three-year term ends.
- Recall@5 within 0.00; best gold rank within 13, corpus 27; 58 chunks in C025
- Hittable by any chunk: C025:2 True

Gold C025:2 (674 chars):

> 2. Term of Agreement. Agent’s appointment hereunder shall commence on the next business day after the later of (i) the date hereof, or (ii) the date Agent has confirmed that Client’s records have been converted to Agent’s system (the “Effective Date”), and shall continue for three years thereafter (the “Initial Term”). Unless either party gives written notice of termination of this Agreement at least 60 days prior to the end of the Initial Term, or any successive three-year term, this Agreement shall automatically renew for successive additional three-year terms; provided, however, that this Agreement shall automatically terminate upon the dissolution of the client.

Top 5 within the contract:

1. `C025:clause:0018` score -6.5595 (no hit): 12. Lost Certificates. Agent shall not be obligated to issue a replacement share certificate for any share certificate reported to have been lost, destroyed or stolen unless Agent shall have received: (a) an affidavit of such loss, destruction or theft; (b) a bond of indemnity in form and substance satisfactory to Agent; and (c) payment of all applicable fees. Shareholders may obtain such a bond o [...]
2. `C025:clause:0055` score -7.6282 (no hit): 6. A shareholder list, preferably in machine readable format, certified as true and complete by the person preparing the list, for the issued and outstanding Shares, setting forth as to each holder, his/her name and address, tax identification number certified by the shareholder pursuant to requirements of the Internal Revenue Code and applicable regulations, the number of Shares held, the Share c [...]
3. `C025:clause:0016` score -7.8182 (no hit): (c) Upon termination of this Agreement, all fees earned and expenses incurred by Agent up to and including the date of such termination shall be immediately due and payable to Agent on or before the effective date of such termination. In addition to the payments required in this section, if this Agreement is terminated by Client for any reason other than pursuant to Section 2 or Section 11(a) abov [...]
4. `C025:clause:0048` score -8.4412 (no hit): In the event any federal, state or local laws, rules or regulations are enacted that require Agent to (i) make any adjustments and/or modifications to its current system, or (ii) provide additional services to Client for which Agent is not being compensated hereunder, then Client shall compensate Agent (a) on a pro rata basis proportionate to the Client’s registered shareholder base, for the costs [...]
5. `C025:clause:0015` score -8.5426 (no hit): (b) Agent may suspend providing services hereunder or terminate this Agreement if (i) Client fails to pay amounts due hereunder or defaults on any of its material obligations hereunder and such failure or default remains uncured thirty (30) days after Client’s receipt of notice of such failure or default from Agent; (ii) any proceeding in bankruptcy, reorganization, receivership or insolvency is c [...]

## Q025 (exact, answered)

**failure_category: metadata** - new vs R3b: 'the master supply agreement' makes the reranker prefer 1.3, which repeats 'Master Supply Agreement'; 12.1 governing law drops from R3b's top 5 to rank 6

- Question: Which state’s law governs the master supply agreement?
- Gold answer: Delaware law, without regard to conflicts of law principles.
- Recall@5 within 0.00; best gold rank within 6, corpus 10; 47 chunks in C003
- Hittable by any chunk: C003:12.1 True

Gold C003:12.1 (124 chars):

> 12.1 This Agreement will be governed by the laws of the State of Delaware without regard to its conflicts of law principles.

Top 5 within the contract:

1. `C003:clause:0004` score -0.6120 (no hit): 1.3 PNC and Supplier may enter certain Master Purchase Commitments from time to time during the Term of this Master Supply Agreement. Such Master Purchase Commitments and any Purchase Orders issued against such Commitments shall be subject exclusively to the terms and conditions of this Agreement. In the event the terms of any Master Purchase Commitment conflicts with the terms of this Agreement,  [...]
2. `C003:clause:0001` score -1.9656 (no hit): MASTER SUPPLY AGREEMENT THIS MASTER SUPPLY AGREEMENT (“Agreement”) is made as of 31 October 2019 (“Effective Date”) by and between Premier Nutrition Company, LLC, a Delaware limited liability company with its headquarters located at 1222 67th Street, Suite 210, Emeryville, CA 94608 (“Buyer” or “PNC”), and Fonterra (USA) Inc., a California corporation with its principal place of business located at [...]
3. `C003:clause:0005` score -3.2666 (no hit): 1.4 Supplier will receive Purchase Orders by telephone, USPS, overnight courier, email, and fax transmission, Monday through Friday except on state or nationally recognized bank holidays. Purchase Orders not received by 3:00 p.m. Eastern Time are considered to be received on the following business day. Supplier will confirm or reject Purchase Orders within [***] of receipt of the Purchase Order. O [...]
4. `C003:clause:0002` score -3.2771 (no hit): 1.1 Supplier will provide such materials to PNC or its Third Party Manufacturers (“TPMs”) as are specified in any Master Purchase Commitment or any other purchase orders that the Parties may execute from time to time during the term of this Agreement (“Ingredients”). Ingredients will be produced at Supplier’s facilities listed in a Master Purchase Commitment, or any other of Supplier’s facilities  [...]
5. `C003:clause:0037` score -4.1546 (no hit): 10 Force Majeure. 10.1 Neither Party will be liable for any breach of its obligations under this Agreement resulting from causes beyond its reasonable control, including, but not limited to, an act of nature, drought, outbreak of foot and mouth disease, port and other transport strikes, war, fires, quarantine restrictions, insurrections or riots, energy shortages, embargo or the inability to obtai [...]

## Q053 (negation, answered)

**failure_category: metadata** - as R3b: 'master supply agreement between PNC and Fonterra' keeps the title and preamble unit at rank 1; the reranker pushes 1.8 to rank 20

- Question: Does the master supply agreement establish an exclusive supply relationship between PNC and Fonterra?
- Gold answer: No. The agreement expressly states that it is nonexclusive.
- Recall@5 within 0.00; best gold rank within 20, corpus 18; 47 chunks in C003
- Hittable by any chunk: C003:1.8 True

Gold C003:1.8 (349 chars):

> 1.8 This Agreement is nonexclusive and sets forth the terms and conditions under which the Parties will supply and purchase Ingredients from the other Party. Nothing herein is intended to, nor does, guarantee that either Party will supply or purchase any specific, item, in any specific quantity, or conclude any business transaction with the other.

Top 5 within the contract:

1. `C003:clause:0001` score 6.1545 (no hit): MASTER SUPPLY AGREEMENT THIS MASTER SUPPLY AGREEMENT (“Agreement”) is made as of 31 October 2019 (“Effective Date”) by and between Premier Nutrition Company, LLC, a Delaware limited liability company with its headquarters located at 1222 67th Street, Suite 210, Emeryville, CA 94608 (“Buyer” or “PNC”), and Fonterra (USA) Inc., a California corporation with its principal place of business located at [...]
2. `C003:clause:0004` score 1.1564 (no hit): 1.3 PNC and Supplier may enter certain Master Purchase Commitments from time to time during the Term of this Master Supply Agreement. Such Master Purchase Commitments and any Purchase Orders issued against such Commitments shall be subject exclusively to the terms and conditions of this Agreement. In the event the terms of any Master Purchase Commitment conflicts with the terms of this Agreement,  [...]
3. `C003:clause:0037` score 0.4755 (no hit): 10 Force Majeure. 10.1 Neither Party will be liable for any breach of its obligations under this Agreement resulting from causes beyond its reasonable control, including, but not limited to, an act of nature, drought, outbreak of foot and mouth disease, port and other transport strikes, war, fires, quarantine restrictions, insurrections or riots, energy shortages, embargo or the inability to obtai [...]
4. `C003:clause:0046` score 0.0089 (no hit): 21 Miscellaneous. 21.1 If any provision of this Agreement is determined to be illegal or unenforceable, all other provisions will continue in full force and effect. 21.2 This Agreement may be executed concurrently by original or facsimile signature in counterparts, each of which will be deemed an original, but all of which together will constitute one and the same instrument. 21.3 Each right and r [...]
5. `C003:clause:0008` score -0.7655 (no hit): 1.9 Supplier Performance metrics will be identified and tracked periodically through Supplier Performance Review meetings no more frequently than each calendar quarter during the Term. [***] Metric targets will be established by PNC and agreed by Fonterra and updated as needed. The ultimate goal is zero defects for quality and administrative compliance issues.
