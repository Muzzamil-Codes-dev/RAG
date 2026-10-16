# Retrieval failures: R1_dev

Dataset gold, split dev, git 970dec8, index parser-2.0.0-f0a5833d90c66a7ddc1...

A failure is a scored unit with within-contract Recall@5 < 1. 6 of 81 scored units failed.

| failure_category | count |
|-|-|
| parsing | 0 |
| chunking | 0 |
| metadata | 2 |
| lexical | 2 |
| embedding | 1 |
| ranking | 1 |
| context | 0 |
| generation | 0 |
| label | 0 |

| question category | failures |
|-|-|
| comparison | 1 |
| exact | 2 |
| negation | 1 |
| no_answer | 1 |
| paraphrase | 1 |

## Q015:C006 (comparison, answered)

**failure_category: lexical** - the 123-char '12.3 Governing Law' unit is an exact heading match, but among 89 units the representations and dispute-resolution clauses that mention 'laws' outrank it; beyond rank 10

- Question: Which governing law applies in C006 and C014?
- Gold answer: C006 is governed by New Jersey law; C014 is governed by California law.
- Recall@5 within 0.00; best gold rank within >10, corpus >10; 89 chunks in C006
- Hittable by any chunk: C006:12.3 True

Gold C006:12.3 (123 chars):

> 12.3. Governing Law. This Agreement shall be construed and enforced in accordance with the laws of the State of New Jersey.

Top 5 within the contract:

1. `C006:clause:0051` score 0.4998 (no hit): 7. REPRESENTATIONS AND WARRANTIES 7.1. Mutual Representations and Warranties. Each party represents and warrants as to itself the following: (a) Corporate Power. Such party is duly organized and validly existing under the laws of the state of its organization and has full corporate power and authority to enter into this Agreement and to carry out the provisions hereof. (b) Due Authorization. Such  [...]
2. `C006:clause:0082` score 0.4935 (no hit): 12.12. Assignment. This Agreement shall be binding upon and shall inure to the benefit of PcoMed and Integra, and their successors and assigns. Neither party shall assign their respective rights under this Agreement without the prior written consent of the other party. Notwithstanding the foregoing, no such consent shall be required for either party to assign this Agreement (i) to an Affiliate pro [...]
3. `C006:clause:0075` score 0.4874 (no hit): 12.4. Dispute Resolution. In the event of any controversy or claim relating to, arising out of or in any way connected to any provision of this Agreement (a “Dispute”), either Party may, by notice to the other Party, have such dispute referred to their respective senior officials designated below or their successors, for attempted resolution by good faith negotiations within 30 days after such not [...]
4. `C006:clause:0085` score 0.4848 (no hit): 12.15. Independent Contractors. Each party shall act solely as an independent contractor, and nothing in this Agreement shall be construed to give either party the power or authority to act for, bind or commit the other party in any way. Nothing herein shall be construed to create the relationship of partnership, principal and agent or joint venture between the parties.
5. `C006:clause:0077` score 0.4836 (no hit): 12.6. Severability. If any provision of this Agreement shall be found by a court of competent jurisdiction to be void, invalid or unenforceable, the provision shall be considered severed from this Agreement and shall not affect the validity or enforceability of the remainder of this Agreement. The parties shall make a good faith effort to replace any invalid or unenforceable provision with a valid [...]

## Q025 (exact, answered)

**failure_category: metadata** - 'the master supply agreement' still pulls the title and preamble unit to rank 1 (0.610); 12.1 ranks 6

- Question: Which state’s law governs the master supply agreement?
- Gold answer: Delaware law, without regard to conflicts of law principles.
- Recall@5 within 0.00; best gold rank within 6, corpus >10; 47 chunks in C003
- Hittable by any chunk: C003:12.1 True

Gold C003:12.1 (124 chars):

> 12.1 This Agreement will be governed by the laws of the State of Delaware without regard to its conflicts of law principles.

Top 5 within the contract:

1. `C003:clause:0001` score 0.6102 (no hit): MASTER SUPPLY AGREEMENT THIS MASTER SUPPLY AGREEMENT (“Agreement”) is made as of 31 October 2019 (“Effective Date”) by and between Premier Nutrition Company, LLC, a Delaware limited liability company with its headquarters located at 1222 67th Street, Suite 210, Emeryville, CA 94608 (“Buyer” or “PNC”), and Fonterra (USA) Inc., a California corporation with its principal place of business located at [...]
2. `C003:clause:0004` score 0.5995 (no hit): 1.3 PNC and Supplier may enter certain Master Purchase Commitments from time to time during the Term of this Master Supply Agreement. Such Master Purchase Commitments and any Purchase Orders issued against such Commitments shall be subject exclusively to the terms and conditions of this Agreement. In the event the terms of any Master Purchase Commitment conflicts with the terms of this Agreement,  [...]
3. `C003:clause:0002` score 0.5797 (no hit): 1.1 Supplier will provide such materials to PNC or its Third Party Manufacturers (“TPMs”) as are specified in any Master Purchase Commitment or any other purchase orders that the Parties may execute from time to time during the term of this Agreement (“Ingredients”). Ingredients will be produced at Supplier’s facilities listed in a Master Purchase Commitment, or any other of Supplier’s facilities  [...]
4. `C003:clause:0006` score 0.5431 (no hit): 1.5 Supplier represents and warrants that at the time and date of delivery, the Ingredients will comply with all specifications (“Specifications”), a copy of which will be attached to the relevant Master Purchase Commitment or Purchase Order accordingly. A Specification may be updated from time to time by PNC in its sole discretion, provided PNC provides Supplier with reasonable prior notice on an [...]
5. `C003:clause:0041` score 0.5373 (no hit): 15 California Transparency Act. PNC does not accept or support the use of illegal, abusive, or forced labor in our own facilities. Within its supply chain, Supplier will comply with all laws of the country they are doing business in and are subject to.

## Q030 (exact, answered)

**failure_category: embedding** - new under R1: 'construction and enforcement' matches the '12.10 Construction' unit at rank 1; the 12.3 unit ('construed and enforced ... laws of the State of New Jersey') ranks beyond 10 of 89. In R0 it shared a hitting chunk

- Question: Which state’s law governs construction and enforcement of the agreement?
- Gold answer: New Jersey law.
- Recall@5 within 0.00; best gold rank within >10, corpus >10; 89 chunks in C006
- Hittable by any chunk: C006:12.3 True

Gold C006:12.3 (123 chars):

> 12.3. Governing Law. This Agreement shall be construed and enforced in accordance with the laws of the State of New Jersey.

Top 5 within the contract:

1. `C006:clause:0081` score 0.5913 (no hit): 12.10. Construction. This Agreement has been prepared, examined, negotiated and revised by each party and their respective attorneys, and no implication shall be drawn and no provision shall be construed against any party to this Agreement by virtue of the purported identity of the drafter of this Agreement or any portion thereof. 12.11. Counterparts. This Agreement may be executed simultaneously  [...]
2. `C006:clause:0075` score 0.5372 (no hit): 12.4. Dispute Resolution. In the event of any controversy or claim relating to, arising out of or in any way connected to any provision of this Agreement (a “Dispute”), either Party may, by notice to the other Party, have such dispute referred to their respective senior officials designated below or their successors, for attempted resolution by good faith negotiations within 30 days after such not [...]
3. `C006:clause:0085` score 0.5363 (no hit): 12.15. Independent Contractors. Each party shall act solely as an independent contractor, and nothing in this Agreement shall be construed to give either party the power or authority to act for, bind or commit the other party in any way. Nothing herein shall be construed to create the relationship of partnership, principal and agent or joint venture between the parties.
4. `C006:clause:0083` score 0.5245 (no hit): 12.13. Further Assurances. Each party shall do, execute, acknowledge and deliver, and cause to be done, executed, acknowledged or delivered, all such further acts, transfers, conveyances, assignments or assurances as may be reasonably required to consummate the transactions contemplated by this Agreement.
5. `C006:clause:0068` score 0.5228 (no hit): (i) Whichever party takes or controls an enforcement action under this Section 8.4 shall be entitled to reimburse itself first out of any sums recovered in such suit or in settlement thereof for all costs and expenses, including reasonable attorneys’ fees, involved in the prosecution of such action. Any amount remaining after this reimbursement shall be used to reimburse the other party for all co [...]

## Q053 (negation, answered)

**failure_category: metadata** - 'master supply agreement between PNC and Fonterra' pulls the title and preamble unit to rank 1 (0.764); 1.8 nonexclusive ranks beyond 10

- Question: Does the master supply agreement establish an exclusive supply relationship between PNC and Fonterra?
- Gold answer: No. The agreement expressly states that it is nonexclusive.
- Recall@5 within 0.00; best gold rank within >10, corpus >10; 47 chunks in C003
- Hittable by any chunk: C003:1.8 True

Gold C003:1.8 (349 chars):

> 1.8 This Agreement is nonexclusive and sets forth the terms and conditions under which the Parties will supply and purchase Ingredients from the other Party. Nothing herein is intended to, nor does, guarantee that either Party will supply or purchase any specific, item, in any specific quantity, or conclude any business transaction with the other.

Top 5 within the contract:

1. `C003:clause:0001` score 0.7640 (no hit): MASTER SUPPLY AGREEMENT THIS MASTER SUPPLY AGREEMENT (“Agreement”) is made as of 31 October 2019 (“Effective Date”) by and between Premier Nutrition Company, LLC, a Delaware limited liability company with its headquarters located at 1222 67th Street, Suite 210, Emeryville, CA 94608 (“Buyer” or “PNC”), and Fonterra (USA) Inc., a California corporation with its principal place of business located at [...]
2. `C003:clause:0004` score 0.6611 (no hit): 1.3 PNC and Supplier may enter certain Master Purchase Commitments from time to time during the Term of this Master Supply Agreement. Such Master Purchase Commitments and any Purchase Orders issued against such Commitments shall be subject exclusively to the terms and conditions of this Agreement. In the event the terms of any Master Purchase Commitment conflicts with the terms of this Agreement,  [...]
3. `C003:clause:0002` score 0.6582 (no hit): 1.1 Supplier will provide such materials to PNC or its Third Party Manufacturers (“TPMs”) as are specified in any Master Purchase Commitment or any other purchase orders that the Parties may execute from time to time during the term of this Agreement (“Ingredients”). Ingredients will be produced at Supplier’s facilities listed in a Master Purchase Commitment, or any other of Supplier’s facilities  [...]
4. `C003:clause:0006` score 0.6210 (no hit): 1.5 Supplier represents and warrants that at the time and date of delivery, the Ingredients will comply with all specifications (“Specifications”), a copy of which will be attached to the relevant Master Purchase Commitment or Purchase Order accordingly. A Specification may be updated from time to time by PNC in its sole discretion, provided PNC provides Supplier with reasonable prior notice on an [...]
5. `C003:clause:0003` score 0.6034 (no hit): 1.2 PNC or its TPMs will place specific orders for Ingredients from Supplier by issuing a purchase order that specifies, at minimum, the item, quantities, price, delivery dates, and delivery and payment terms (each a “Purchase Order”).

## Q063 (no_answer, redacted)

**failure_category: lexical** - 'Datec Contact Details [*****]' is a 29-char line inside the 573-char cover-page paragraph; 'Datec' appears in most of the 97 units; gold ranks beyond 10

- Question: What phone number is listed in the Datec contact details?
- Gold answer: The Datec contact details are redacted ([*****]).
- Recall@5 within 0.00; best gold rank within >10, corpus >10; 97 chunks in C019
- Hittable by any chunk: C019:p0001 True

Gold C019:p0001 (573 chars):

> Exhibit 10.21 Confidential treatment has been requested for portions of this exhibit. The copy filed herewith omits the information subject to the confidentiality request. Omissions are designated as [*****]. A complete version of this exhibit has been filed separately with the Securities and Exchange Commission. Bank of South Pacific Ltd Network Management Outsourcing Agreement Datec Contact Details [*****] [*****] [*****] [*****] [*****] [*****] [*****] [*****] [*****] [*****] Bank Of South Pacific Ltd Document outline prepared by Des Kearse: Datec PNG Ltd May 2004

Top 5 within the contract:

1. `C019:clause:0032` score 0.6281 (no hit): 2.24 Designated Locations Datec will manage the BSP WAN operations from its Corporate Head Office located in Waigani Drive, Port Moresby. In order for this to occur certain routers/switches and associated network equipment will be located at Datec The Current Router and Switch Locations that will be covered by this agreement are: [*****] [*****] [*****] [*****] [*****] [*****] [*****] [*****] [*** [...]
2. `C019:clause:0036` score 0.6178 (no hit): 4.1 Reporting Datec is to provide a range of reports and/or data required to develop such reports in an agreed format to the BSP or its nominee on daily, weekly, monthly and ad hoc basis as requested by BSP. Datec will undertake the following functions: 4.1.1 respond to user report enquiries 4.1.2 follow up errors with areas providing the source data 4.1.3 manage reporting platform
3. `C019:clause:0003` score 0.5921 (no hit): 1.1 Introduction | 10 1.2 Document Structure | 10 1.3 Agreement Assumptions | 10 1.4 Contract Term | 10 1.5 Hours of Support | 10 The Datec (PNG) LTD Deliverables 2.1 General Statements | 11 2.2 Physical Boundaries And Demarcation Points | 11 2.3 Network Operations Management | 12 2.4 Systems And Technical Support | 13 2.5 Network Virus Management | 14 2.6 Internet Services | 14 2.7 Management Too [...]
4. `C019:clause:0023` score 0.5884 (no hit): 2.15 Help Desk Services Datec will 2.15.1 provide a single-point-of-contact (SPOC) Help Desk. The Help Desk will support and have access to, and maintain, sufficient information that will facilitate knowledge of the BSP’s business and technology environment; 2.15.2 provide one primary Help Desk contact phone number and enable contact fax, e-mail and browser for all technology requests. This includ [...]
5. `C019:clause:0009` score 0.5768 (no hit): 1.5 Hours of Support The normal business hours for services under this agreement will be Monday – Friday 07.30 hours to 1800 hours. Twenty-Four Hour (24Hour) Help Desk will be provided Monday to Friday outside of normal business hours. The Datec (PNG) LTD Deliverables

## Q098 (paraphrase, answered)

**failure_category: ranking** - the paraphrase ('open manufacturing orders', 'deal ends') loses to the Survival and Production Order units; the 135-char 7.6(b) unit ranks 9 of 61

- Question: What becomes of open manufacturing orders if the supply deal ends?
- Gold answer: They are deemed cancelled by FUSION as of the termination date.
- Recall@5 within 0.00; best gold rank within 9, corpus >10; 61 chunks in C005
- Hittable by any chunk: C005:7.6(b) True

Gold C005:7.6(b) (135 chars):

> (b) all then active Production Orders shall be deemed to have been cancelled by FUSION as of the date of termination of this Agreement.

Top 5 within the contract:

1. `C005:clause:0040` score 0.6287 (no hit): 8. Survival. Any provision of this Supply Agreement, which, by its terms, is intended to survive the termination or expiration of this Supply Agreement, shall survive such termination or expiration of this Agreement.
2. `C005:clause:0000` score 0.6112 (no hit): Exhibit 10.17 CERTAIN CONFIDENTIAL PORTIONS OF THIS EXHIBIT HAVE BEEN OMITTED AND REPLACED WITH “[***]”. SUCH IDENTIFIED INFORMATION HAS BEEN EXCLUDED FROM THIS EXHIBIT BECAUSE IT IS (I) NOT MATERIAL AND (II) WOULD LIKELY CAUSE COMPETITIVE HARM TO THE COMPANY IF DISCLOSED. SUPPLY AGREEMENT (“Supply Agreement”) effective as of the date of last signing (“Effective Date”) between Centre for Probe Dev [...]
3. `C005:clause:0012` score 0.6021 (no hit): (b) CPDC will respond, by email, the acceptance or rejection of each duly completed Production Order within [***] of receipt of such Production Order (an ‘Accepted Production Order” or “Rejected Production Order,” respectively). If there is no response to a Production Order within such timeline, it shall be considered an Accepted Production Order. In the case of a Rejected Production Order, [***].
4. `C005:clause:0014` score 0.5991 (no hit): (d) Cancelation of a Production Orders: (i) [***] (ii) All cancellations of Production Orders shall be provided to CPDC by FUSION in writing [***]. (e) [***].
5. `C005:clause:0010` score 0.5918 (no hit): 3. Manufacture and Supply of Products 3.1 Scope and Object; Engagement. This Supply Agreement governs Clinical Phase supply for the Products in connection with Clinical Trials sponsored by FUSION, and in accordance with the responsibilities and obligations attributed to each of the Parties as set out in this Supply Agreement. Accordingly, FUSION hereby engages CPDC, and CPDC hereby accepts such en [...]
