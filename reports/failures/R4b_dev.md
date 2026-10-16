# Retrieval failures: R4b_dev

Dataset gold, split dev, git 68e2345, index parser-2.0.0-6092d3734ce890c4a9d...

A failure is a scored unit with within-contract Recall@5 < 1. 4 of 81 scored units failed.

| failure_category | count |
|-|-|
| parsing | 0 |
| chunking | 0 |
| metadata | 2 |
| lexical | 1 |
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
| no_answer | 1 |

## Q009:C025 (comparison, answered)

**failure_category: embedding** - the query is mostly contract IDs; scoring every unit, the reranker puts clause 2 at rank 31 of 58 ('12. Lost Certificates' ranks 1)

- Question: Compare the notice to prevent renewal in C002 and C025. What does each require?
- Gold answer: C002 requires written notice of non-renewal at least three calendar months before the current Term expires. C025 requires written notice at least 60 days before the current or successive three-year term ends.
- Recall@5 within 0.00; best gold rank within 31, corpus 27; 58 chunks in C025
- Hittable by any chunk: C025:2 True

Gold C025:2 (674 chars):

> 2. Term of Agreement. Agent’s appointment hereunder shall commence on the next business day after the later of (i) the date hereof, or (ii) the date Agent has confirmed that Client’s records have been converted to Agent’s system (the “Effective Date”), and shall continue for three years thereafter (the “Initial Term”). Unless either party gives written notice of termination of this Agreement at least 60 days prior to the end of the Initial Term, or any successive three-year term, this Agreement shall automatically renew for successive additional three-year terms; provided, however, that this Agreement shall automatically terminate upon the dissolution of the client.

Top 5 within the contract:

1. `C025:clause:0018` score -6.5595 (no hit): 12. Lost Certificates. Agent shall not be obligated to issue a replacement share certificate for any share certificate reported to have been lost, destroyed or stolen unless Agent shall have received: (a) an affidavit of such loss, destruction or theft; (b) a bond of indemnity in form and substance satisfactory to Agent; and (c) payment of all applicable fees. Shareholders may obtain such a bond o [...]
2. `C025:clause:0031` score -6.6666 (no hit): (j) Customer Identification Program. Client acknowledges that Agent is subject to the customer identification program (“Customer Identification Program”) requirements under the USA PATRIOT Act and its implementing regulations, and that Agent must obtain, verify and record information that allows Agent to identify Client. Accordingly, prior to accepting an appointment hereunder, Agent may request i [...]
3. `C025:clause:0055` score -7.6282 (no hit): 6. A shareholder list, preferably in machine readable format, certified as true and complete by the person preparing the list, for the issued and outstanding Shares, setting forth as to each holder, his/her name and address, tax identification number certified by the shareholder pursuant to requirements of the Internal Revenue Code and applicable regulations, the number of Shares held, the Share c [...]
4. `C025:clause:0012` score -7.7323 (no hit): 9. Force Majeure. Agent shall not be liable for any failures, delays or losses, arising directly or indirectly out of conditions beyond its reasonable control, including, but not limited to, acts of government, exchange or market ruling, suspension of trading, work stoppages or labor disputes, civil disobedience, riots, rebellions, electrical or mechanical failure, computer hardware or software fa [...]
5. `C025:clause:0016` score -7.8182 (no hit): (c) Upon termination of this Agreement, all fees earned and expenses incurred by Agent up to and including the date of such termination shall be immediately due and payable to Agent on or before the effective date of such termination. In addition to the payments required in this section, if this Agreement is terminated by Client for any reason other than pursuant to Section 2 or Section 11(a) abov [...]

## Q025 (exact, answered)

**failure_category: metadata** - as R4: the reranker prefers 1.3, which repeats 'Master Supply Agreement'; 12.1 ranks 6

- Question: Which state’s law governs the master supply agreement?
- Gold answer: Delaware law, without regard to conflicts of law principles.
- Recall@5 within 0.00; best gold rank within 6, corpus 8; 47 chunks in C003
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

**failure_category: metadata** - as R4: the title and preamble unit ranks 1; with every unit scored, 1.8 falls to rank 30

- Question: Does the master supply agreement establish an exclusive supply relationship between PNC and Fonterra?
- Gold answer: No. The agreement expressly states that it is nonexclusive.
- Recall@5 within 0.00; best gold rank within 30, corpus 15; 47 chunks in C003
- Hittable by any chunk: C003:1.8 True

Gold C003:1.8 (349 chars):

> 1.8 This Agreement is nonexclusive and sets forth the terms and conditions under which the Parties will supply and purchase Ingredients from the other Party. Nothing herein is intended to, nor does, guarantee that either Party will supply or purchase any specific, item, in any specific quantity, or conclude any business transaction with the other.

Top 5 within the contract:

1. `C003:clause:0001` score 6.1545 (no hit): MASTER SUPPLY AGREEMENT THIS MASTER SUPPLY AGREEMENT (“Agreement”) is made as of 31 October 2019 (“Effective Date”) by and between Premier Nutrition Company, LLC, a Delaware limited liability company with its headquarters located at 1222 67th Street, Suite 210, Emeryville, CA 94608 (“Buyer” or “PNC”), and Fonterra (USA) Inc., a California corporation with its principal place of business located at [...]
2. `C003:clause:0004` score 1.1564 (no hit): 1.3 PNC and Supplier may enter certain Master Purchase Commitments from time to time during the Term of this Master Supply Agreement. Such Master Purchase Commitments and any Purchase Orders issued against such Commitments shall be subject exclusively to the terms and conditions of this Agreement. In the event the terms of any Master Purchase Commitment conflicts with the terms of this Agreement,  [...]
3. `C003:clause:0037` score 0.4755 (no hit): 10 Force Majeure. 10.1 Neither Party will be liable for any breach of its obligations under this Agreement resulting from causes beyond its reasonable control, including, but not limited to, an act of nature, drought, outbreak of foot and mouth disease, port and other transport strikes, war, fires, quarantine restrictions, insurrections or riots, energy shortages, embargo or the inability to obtai [...]
4. `C003:clause:0046` score 0.0089 (no hit): 21 Miscellaneous. 21.1 If any provision of this Agreement is determined to be illegal or unenforceable, all other provisions will continue in full force and effect. 21.2 This Agreement may be executed concurrently by original or facsimile signature in counterparts, each of which will be deemed an original, but all of which together will constitute one and the same instrument. 21.3 Each right and r [...]
5. `C003:clause:0008` score -0.7655 (no hit): 1.9 Supplier Performance metrics will be identified and tracked periodically through Supplier Performance Review meetings no more frequently than each calendar quarter during the Term. [***] Metric targets will be established by PNC and agreed by Fonterra and updated as needed. The ultimate goal is zero defects for quality and administrative compliance issues.

## Q063 (no_answer, redacted)

**failure_category: lexical** - new vs R3b: scoring all 97 units, the reranker prefers Datec service clauses over the 29-char 'Datec Contact Details [*****]' line in the cover page, which drops from R3b's top 5 to rank 8

- Question: What phone number is listed in the Datec contact details?
- Gold answer: The Datec contact details are redacted ([*****]).
- Recall@5 within 0.00; best gold rank within 8, corpus 4; 97 chunks in C019
- Hittable by any chunk: C019:p0001 True

Gold C019:p0001 (573 chars):

> Exhibit 10.21 Confidential treatment has been requested for portions of this exhibit. The copy filed herewith omits the information subject to the confidentiality request. Omissions are designated as [*****]. A complete version of this exhibit has been filed separately with the Securities and Exchange Commission. Bank of South Pacific Ltd Network Management Outsourcing Agreement Datec Contact Details [*****] [*****] [*****] [*****] [*****] [*****] [*****] [*****] [*****] [*****] Bank Of South Pacific Ltd Document outline prepared by Des Kearse: Datec PNG Ltd May 2004

Top 5 within the contract:

1. `C019:clause:0026` score -2.0819 (no hit): 2.18 Project Services Datec will provide project services as agreed with the BSP that fall outside the scope of this document. 2.18.1Datec will execute Projects according to the following guidelines: All new projects, new Requests for Service (RFS), and work considered out-of-scope of day-to-day operations will be treated as competitive 2.18.2BSP will ask Datec for a quote based on a Scope of Work [...]
2. `C019:clause:0003` score -2.1416 (no hit): 1.1 Introduction | 10 1.2 Document Structure | 10 1.3 Agreement Assumptions | 10 1.4 Contract Term | 10 1.5 Hours of Support | 10 The Datec (PNG) LTD Deliverables 2.1 General Statements | 11 2.2 Physical Boundaries And Demarcation Points | 11 2.3 Network Operations Management | 12 2.4 Systems And Technical Support | 13 2.5 Network Virus Management | 14 2.6 Internet Services | 14 2.7 Management Too [...]
3. `C019:clause:0023` score -2.2785 (no hit): 2.15 Help Desk Services Datec will 2.15.1 provide a single-point-of-contact (SPOC) Help Desk. The Help Desk will support and have access to, and maintain, sufficient information that will facilitate knowledge of the BSP’s business and technology environment; 2.15.2 provide one primary Help Desk contact phone number and enable contact fax, e-mail and browser for all technology requests. This includ [...]
4. `C019:clause:0066` score -3.5254 (no hit): 15.1 Indemnity By Datec PNG LTD Datec must indemnify, defend and hold harmless the BSP, their employees, agents, successors and assigns, from any and all Damages arising from, in connection with, or based on allegations of, any of the following: (a) Datec’s breach of; (i) any representation and warranty specified in this agreement or (ii) its obligations with respect to BSP Confidential Informatio [...]
5. `C019:clause:0004` score -3.5788 (no hit): 9.1 CPI Adjustments | 31 9.2 Pass – Through Expenses | 32 9.3 Service Level Reviews | 32 Extraordinary Events 10.1 Extraordinary Events | 32 Confidentiality 11.1 Confidentiality | 32 Returning Material, Data, Hardware, Software And Information 12.1 Datec’s Obligations | 33 12.2 BSP’s Obligations | 33 Compliance With Laws 13.1 Compliance | 33 Termination 14.1 Termination By BSP for Cause | 33 14.2  [...]
