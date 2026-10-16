# Retrieval failures: R1q_dev

Dataset gold, split dev, git fc0430c, index parser-2.0.0-f0a5833d90c66a7ddc1...

A failure is a scored unit with within-contract Recall@5 < 1. 6 of 81 scored units failed.

| failure_category | count |
|-|-|
| parsing | 0 |
| chunking | 0 |
| metadata | 0 |
| lexical | 2 |
| embedding | 1 |
| ranking | 3 |
| context | 0 |
| generation | 0 |
| label | 0 |

| question category | failures |
|-|-|
| comparison | 1 |
| exact | 1 |
| no_answer | 1 |
| numeric | 1 |
| paraphrase | 2 |

## Q015:C006 (comparison, answered)

**failure_category: lexical** - as R1: the 123-char '12.3 Governing Law' unit is an exact heading match, but beyond rank 10 of 89 (a definitions unit now ranks first)

- Question: Which governing law applies in C006 and C014?
- Gold answer: C006 is governed by New Jersey law; C014 is governed by California law.
- Recall@5 within 0.00; best gold rank within >10, corpus >10; 89 chunks in C006
- Hittable by any chunk: C006:12.3 True

Gold C006:12.3 (123 chars):

> 12.3. Governing Law. This Agreement shall be construed and enforced in accordance with the laws of the State of New Jersey.

Top 5 within the contract:

1. `C006:clause:0021` score 0.5027 (no hit): 1.24. “Regulatory Approval” means, with respect to a country in the Territory, all approvals, licenses, registrations, or authorizations by an applicable Regulatory Authority necessary to import, commercialize, transport, store, market and sell Treated Integra Product and/or Partially Treated Integra Product in such country, including labeling, pricing, or reimbursement approvals.
2. `C006:clause:0051` score 0.4985 (no hit): 7. REPRESENTATIONS AND WARRANTIES 7.1. Mutual Representations and Warranties. Each party represents and warrants as to itself the following: (a) Corporate Power. Such party is duly organized and validly existing under the laws of the state of its organization and has full corporate power and authority to enter into this Agreement and to carry out the provisions hereof. (b) Due Authorization. Such  [...]
3. `C006:clause:0085` score 0.4963 (no hit): 12.15. Independent Contractors. Each party shall act solely as an independent contractor, and nothing in this Agreement shall be construed to give either party the power or authority to act for, bind or commit the other party in any way. Nothing herein shall be construed to create the relationship of partnership, principal and agent or joint venture between the parties.
4. `C006:clause:0082` score 0.4958 (no hit): 12.12. Assignment. This Agreement shall be binding upon and shall inure to the benefit of PcoMed and Integra, and their successors and assigns. Neither party shall assign their respective rights under this Agreement without the prior written consent of the other party. Notwithstanding the foregoing, no such consent shall be required for either party to assign this Agreement (i) to an Affiliate pro [...]
5. `C006:clause:0075` score 0.4952 (no hit): 12.4. Dispute Resolution. In the event of any controversy or claim relating to, arising out of or in any way connected to any provision of this Agreement (a “Dispute”), either Party may, by notice to the other Party, have such dispute referred to their respective senior officials designated below or their successors, for attempted resolution by good faith negotiations within 30 days after such not [...]

## Q030 (exact, answered)

**failure_category: embedding** - as R1: 'construction and enforcement' matches the '12.10 Construction' unit; 12.3 ranks beyond 10 of 89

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

## Q063 (no_answer, redacted)

**failure_category: lexical** - as R1: the 29-char 'Datec Contact Details [*****]' line in the cover page; 'Datec' is stripped from the query, and gold still ranks beyond 10 of 97

- Question: What phone number is listed in the Datec contact details?
- Gold answer: The Datec contact details are redacted ([*****]).
- Recall@5 within 0.00; best gold rank within >10, corpus >10; 97 chunks in C019
- Hittable by any chunk: C019:p0001 True

Gold C019:p0001 (573 chars):

> Exhibit 10.21 Confidential treatment has been requested for portions of this exhibit. The copy filed herewith omits the information subject to the confidentiality request. Omissions are designated as [*****]. A complete version of this exhibit has been filed separately with the Securities and Exchange Commission. Bank of South Pacific Ltd Network Management Outsourcing Agreement Datec Contact Details [*****] [*****] [*****] [*****] [*****] [*****] [*****] [*****] [*****] [*****] Bank Of South Pacific Ltd Document outline prepared by Des Kearse: Datec PNG Ltd May 2004

Top 5 within the contract:

1. `C019:clause:0023` score 0.5299 (no hit): 2.15 Help Desk Services Datec will 2.15.1 provide a single-point-of-contact (SPOC) Help Desk. The Help Desk will support and have access to, and maintain, sufficient information that will facilitate knowledge of the BSP’s business and technology environment; 2.15.2 provide one primary Help Desk contact phone number and enable contact fax, e-mail and browser for all technology requests. This includ [...]
2. `C019:clause:0089` score 0.5156 (no hit): A. Helpdesk / Service Calls 1(a) During Business Hours (Monday to Friday 7.30 to 18.00) Severity Level Time to Respond | Escalation Time | Comments 1 15 minutes | 1 hour 2 30 minutes | 2 hours 3 1 hour | 4 hours 4 8 hours | Next business day After hours assistance Monday through Friday will be available via the Datec Help Desk: 1(b). After Business Hours (Outside Business hours) Severity Level Tim [...]
3. `C019:clause:0032` score 0.4995 (no hit): 2.24 Designated Locations Datec will manage the BSP WAN operations from its Corporate Head Office located in Waigani Drive, Port Moresby. In order for this to occur certain routers/switches and associated network equipment will be located at Datec The Current Router and Switch Locations that will be covered by this agreement are: [*****] [*****] [*****] [*****] [*****] [*****] [*****] [*****] [*** [...]
4. `C019:clause:0094` score 0.4976 (no hit): Service Request Form F SR Number: -RFS- BSP: Service Request Form Compulsory section or fields are marked with: F | (Completed by BSP) F Date | F Request Type (Cross) F Region (Cross) | ¨ POM | ¨ Project Request ¨ Other (Specify) | ¨ Support Request ¨ Other: Please Specify F 1.0 Request Details Service Request Title Project Name BSP Project Code
5. `C019:clause:0090` score 0.4922 (no hit): 1.1.23 Details Start of Day Network Status Summary Report The report is to detail the status of all bank telecommunication circuits. For those circuits that are unavailable or service is impacted details of actions taken is to be included in the report. Open / Closed Incident Report A summary of all calls logged to the Network Helpdesk, status and action taken. Network Utilisation Report The repor [...]

## Q098 (paraphrase, answered)

**failure_category: ranking** - as R1, query unchanged: 7.6(b) ranks 9 of 61 behind the Survival and Production Order units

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

## Q107 (paraphrase, answered)

**failure_category: ranking** - new under R1q: stripping 'Garman' leaves 'what does have to deliver to keep the licensed software current'; the '4. Delivery, Installation' unit ranks 1 and 10(a) Software Update Service ranks 6 of 26

- Question: What does Garman have to deliver to keep the licensed software current?
- Gold answer: Corrections and bug fixes; modifications, refinements and enhancements; new releases; and supporting updated user manuals.
- Recall@5 within 0.00; best gold rank within 6, corpus 2; 26 chunks in C010
- Hittable by any chunk: C010:10(a) True

Gold C010:10(a) (388 chars):

> (a) SOFTWARE UPDATE SERVICE As part of the Software Update Service, Garman shall provide to Sparkling as soon as reasonably available: (1) corrections and bug fixes for the Software; (2) all modifications, refinements, and enhancements ("Improvements") of the Software; (3) new releases of the Software; and (4) updated user manuals to support all of the above in a reasonable time frame.

Top 5 within the contract:

1. `C010:clause:0004` score 0.6008 (no hit): 4. DELIVERY, INSTALLATION AND DATA CONVERSION (a) In accordance with Schedule "C," Garman has delivered the required number of copies of the executable object code of the Software to those Authorized Locations (together with copies of the Documentation as is reasonably required by Sparkling to operate the Software in the manner contemplated hereunder) and installed the Software on the applicable A [...]
2. `C010:clause:0000` score 0.5784 (no hit): Exhibit 10.13 SOFTWARE LICENSE AND MAINTENANCE AGREEMENT BETWEEN GARMAN ROUTING SYSTEMS, INC. ("GARMAN") AND SPARKLING SPRING WATER GROUP LIMITED ("SPARKLING") WHEREAS Garman has developed and is entitled to license to others certain software and supporting materials which Sparkling wishes to license, the parties agree as follows:
3. `C010:clause:0005` score 0.5556 (no hit): 5. TRAINING In conjunction with the installation of the Software at each existing or new Authorized Location, and prior to the commencement of acceptance testing at each Authorized Location, Garman shall provide as contracted a qualified personnel as specified in Schedule "E." Garman shall also provide copies of reference documentation and manuals for training and reference by Sparkling's personne [...]
4. `C010:clause:0001` score 0.5496 (no hit): 1. DEFINITIONS AND SCHEDULES In this Agreement the following definitions shall apply: (a) Authorized Locations means the locations listed in Schedule "C." (b) Confidential Information has the meaning specified in Section 14. (c) Documentation means the documentation related to use of the Software described in Schedule "B." (d) Maintenance Commencement Date means the date that acceptance testing is [...]
5. `C010:clause:0002` score 0.5476 (no hit): 2. GRANT OF LICENSE Garman hereby grants to Sparkling, for the use of Sparkling and affiliated companies of Sparkling operating at Authorized Locations, a non-transferable and non-exclusive licence to use: (i) the Software, safely in executable object code format, at each AS400 at each of the Authorized Locations; and (ii) the Documentation. Sparkling's right, if any, to use the Software and Docum [...]

## Q143 (numeric, answered)

**failure_category: ranking** - new under R1q: stripping 'HSNS' and 'E.piphany' leaves the instalment question; the '2. HSNS Obligations' unit ranks 1 and the Exhibit A fee unit ranks 8 of 62 (also a known parser case, 6.0 filed under 4.2)

- Question: How much is each quarterly annual-maintenance instalment HSNS pays E.piphany in Year 2, and when are they due?
- Gold answer: $12,677.50 per instalment: four equal quarterly instalments making up the $50,710.00 Year 2 maintenance fee, due July 1, 2001, October 1, 2001, January 1, 2002 and April 1, 2002.
- Recall@5 within 0.00; best gold rank within 8, corpus 3; 62 chunks in C014
- Hittable by any chunk: C014:ExhibitA/4.2 True

Gold C014:ExhibitA/4.2 (1654 chars):

> 4.2 LEAD SHARING FEES: HSNS agrees to pay E.piphany an additional $0.005 per email for any email distributed by HSNS as a result of any deal it closes that either results from a lead generated by E.piphany or in which E.piphany assisted prior to closing for the first year after the deal closes. Lead sharing activities include leads that HSNS obtains from participation at E.piphany vendor shows or participation in an E.piphany booth at E.piphany specified trade shows. HSNS agrees to pay lead sharing fees on a quarterly basis for the first year of any HSNS engagement resulting from an E.piphany lead. On the thirtieth (30th) day after the end of each quarter, HSNS shall submit a report to E.piphany (in a format provided by E.piphany, but reasonably acceptable to HSNS) listing (i) the total number of emails distributed for the quarter; along with payment for the quarterly lead sharing fees owed to E.piphany. All reporting and payment requirements under this Section 4.2 shall be subject to Section 3.4 of the HSNS Agreement. 5.0. TERM. This Agreement shall have an initial term of three (3) years. 6.0 ANNUAL MAINTENANCE FEES YEAR 1 $50,710.00 due and payable in four (4) equal installments [...]

Top 5 within the contract:

1. `C014:clause:0005` score 0.5561 (no hit): 2. HSNS OBLIGATIONS. 2.1 ANNUAL REPORTS. On the thirtieth (30th) day after the end of each of the first two years of this Agreement, HSNS shall submit to E.piphany a report (in a form provided by E.piphany and reasonably acceptable to HSNS) listing&bbsp;(i) the total number of emails distributed for Years 1 and 2 and (ii) the Application with which the Outsourcing Services are rendered. Year 2 and [...]
2. `C014:clause:0053` score 0.5265 (no hit): -------------------------------------- | ---------------------------------------- | ---------------------------------------- Minimum Quarterly | Minimum Quarterly | Minimum Quarterly Payment Due Date | Payment | Payment Due Date | Payment | Payment Due Date | Payment -------------------------------------- | ---------------------------------------- | ---------------------------------------- October [...]
3. `C014:clause:0010` score 0.5232 (no hit): 2.6. FORECASTING. HSNS shall meet with E.piphany on a quarterly basis at a mutually agreed to date and time to discuss non-binding forecasts. HSNS shall provide E.piphany with a non-binding, rolling six-month forecast report in advance of the quarterly meeting. 2 2.7. UPDATES. HSNS agrees to provide E.piphany with notice of any changes in the Outsourcing Applications and Outsourcing Service.
4. `C014:clause:0055` score 0.5189 (no hit): 4.0. ADDITIONAL FEES 4.1 INCREASES TO THE MINIMUM SELL THROUGH COMMITMENT. The Minimum Sell Through Commitment will increase in Years 2 and 3 of this Agreement as follows: YEAR 2 - Annual minimum payment ($250,000.00), plus a percentage increase in the annual minimum payment equal to 50% of the difference between the number of emails sent by HSNS on behalf of Outsourcing Customers in the first six [...]
5. `C014:clause:0052` score 0.5056 (no hit): b. MINIMUM SELL THROUGH REVENUE COMMITMENT: HSNS will pay to E.piphany a minimum sell through revenue commitment of $750,000.00 ("MINIMUM SELL-THROUGH COMMITMENT") during the initial three year term of this Agreement on the dates and in the minimum amounts ("Minimum Quarterly Payments") as follows. 9
