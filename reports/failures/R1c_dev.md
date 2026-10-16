# Retrieval failures: R1c_dev

Dataset gold, split dev, git 07554cd, index parser-2.0.0-7f246495cd0c5b7ed61...

A failure is a scored unit with within-contract Recall@5 < 1. 6 of 81 scored units failed.

| failure_category | count |
|-|-|
| parsing | 0 |
| chunking | 5 |
| metadata | 1 |
| lexical | 0 |
| embedding | 0 |
| ranking | 0 |
| context | 0 |
| generation | 0 |
| label | 0 |

| question category | failures |
|-|-|
| comparison | 2 |
| exact | 2 |
| multi_clause | 1 |
| numeric | 1 |

## Q009:C025 (comparison, answered)

**failure_category: chunking** - clause 2 sits in a 2,209-token chunk the model truncates at 512; C025 has only 11 chunks, and the gold chunk ranks 9

- Question: Compare the notice to prevent renewal in C002 and C025. What does each require?
- Gold answer: C002 requires written notice of non-renewal at least three calendar months before the current Term expires. C025 requires written notice at least 60 days before the current or successive three-year term ends.
- Recall@5 within 0.00; best gold rank within 9, corpus >10; 11 chunks in C025
- Hittable by any chunk: C025:2 True

Gold C025:2 (674 chars):

> 2. Term of Agreement. Agent’s appointment hereunder shall commence on the next business day after the later of (i) the date hereof, or (ii) the date Agent has confirmed that Client’s records have been converted to Agent’s system (the “Effective Date”), and shall continue for three years thereafter (the “Initial Term”). Unless either party gives written notice of termination of this Agreement at least 60 days prior to the end of the Initial Term, or any successive three-year term, this Agreement shall automatically renew for successive additional three-year terms; provided, however, that this Agreement shall automatically terminate upon the dissolution of the client.

Top 5 within the contract:

1. `C025:semantic:0008` score 0.5151 (no hit): hosting of Web site for street shareowner base in lieu of using Broadridge’s Web site) includes site setup, presentation, document conversion, maintenance of proxy materials on cookie-free Web site for 12 months; to be used in conjunction with the Web hosting for registered base. SERVICES TO BE PROVIDED Account Maintenance Functions • Opening new accounts • Posting debits and credits • Maintaining [...]
2. `C025:semantic:0002` score 0.5077 (no hit): 12. Lost Certificates. Agent shall not be obligated to issue a replacement share certificate for any share certificate reported to have been lost, destroyed or stolen unless Agent shall have received: (a) an affidavit of such loss, destruction or theft; (b) a bond of indemnity in form and substance satisfactory to Agent; and (c) payment of all applicable fees. Shareholders may obtain such a bond o [...]
3. `C025:semantic:0006` score 0.4961 (no hit): Miscellaneous. (a) Amendments. This Agreement may not be amended or modified in any manner except by a written agreement signed by both Client and Agent. (b) Governing Law. This Agreement shall be governed by, construed and interpreted in accordance with the laws of the State of New York, without regard to principles of conflicts of law. (c) Survival of Terms. Sections 7, 8, 13 and 16 hereof shall [...]
4. `C025:semantic:0003` score 0.4925 (no hit): Lost Stockholders; In-Depth Stockholder Search. (a) Agent shall conduct such database searches to locate lost stockholders as are required by Rule 17Ad-17 under the Exchange Act, without charge to the stockholder. If a new address is so obtained in a database search for a lost stockholder, Agent shall conduct a verification mailing and update its records for such stockholder accordingly. (b) Agent [...]
5. `C025:semantic:0004` score 0.4874 (no hit): Notices. All notices, demands and other communications given pursuant to this Agreement shall be in writing, shall be deemed effective on the date of receipt, and may be sent by overnight delivery service, or by certified or registered mail, return receipt requested to: If to Client: | with an additional copy to: Blackstone/ Long-Short Credit Income Fund | GSO/ Blackstone Debt Funds Management LLC [...]

## Q014:C017 (comparison, answered)

**failure_category: chunking** - new under R1c: the 13.4 cap sits in a 643-token chunk over the model limit; ranks 7 of 40

- Question: How is the liability limit measured in C014 versus C017?
- Gold answer: C014 caps only E.piphany's liability, at the total payments made by HSNS under the Initial Term; C017 caps only M&I's total liability, at payments made to M&I by Customer in the three months before the event.
- Recall@5 within 0.00; best gold rank within 7, corpus >10; 40 chunks in C017
- Hittable by any chunk: C017:13.4 True

Gold C017:13.4 (592 chars):

> 13.4 Limitation of Liability. Notwithstanding any provision in this Agreement, M&I's total liability under this Agreement shall not exceed payments made to M&I by Customer under this Agreement during the three (3) months prior to the event. No lawsuit or other action may be brought by either party hereto, or on any claim or controversy based upon or arising in any way out of this Agreement be brought, after one (1) year from the date on which the cause of action arose; provided, however, the foregoing limitation shall not apply to the collection of any amounts due under this Agreement.

Top 5 within the contract:

1. `C017:semantic:0026` score 0.5681 (no hit): INSURANCE AND INDEMNITY 14.1 Insurance. A. Throughout the Term of this Agreement, M&I shall maintain at all times at its own cost and expense: 1. Commercial General Liability Insurance covering its premises, including bodily injury, property damage, broad form contractual liability and independent contractors, with primary limits of not less than two million dollars ($2,000,000). 2. Fidelity Insur [...]
2. `C017:semantic:0011` score 0.5664 (no hit): Limitation On Liability. 1. M&I is acting solely in its capacity as agent for Customer in connection with the initiation, transmission and receipt of ACH Entries on behalf of Customer. As agent, M&I shall be under no obligation to provide funds to any party to settle for any ACH Entry received or initiated by M&I. Upon notification from Customer of the occurrence of an error or omission with respe [...]
3. `C017:semantic:0009` score 0.5419 (no hit): Compliance With Applicable Law. 1. Each party shall be bound by, and comply with, Applicable Law. Neither party shall have any responsibility for the other's compliance with Applicable Law, nor any liability to any person for the other's failure to comply with Applicable Law. Each party shall indemnify the other and hold it harmless from any and all liabilities, claims, costs, expenses and damages [...]
4. `C017:semantic:0038` score 0.5307 (no hit): Mezera Vice President Sales & Marketing 22.7 Headings. Headings in this Agreement are for reference purposes only and shall not effect the interpretation or meaning of this Agreement. 22.8 Counterparts. This Agreement may be executed simultaneously in any number of counterparts, each of which shall be deemed an original but all of which together constitute one and the same agreement. 22.9 Waiver.  [...]
5. `C017:semantic:0024` score 0.5196 (no hit): A. If M&I terminates this Agreement following an Event of Default on the part of Customer, or if Customer terminates this Agreement in accordance with Section 11.1 above without complying with the notification requirements set forth in Section 11.1, then Customer shall pay M&I a termination fee ("Termination for Cause Fee") in an amount equal to REDACTED of the Estimated Remaining Value, payable a [...]

## Q025 (exact, answered)

**failure_category: metadata** - 'master supply agreement' pulls the title and preamble chunk to rank 1; the 155-token chunk holding 12.1 ranks 9

- Question: Which state’s law governs the master supply agreement?
- Gold answer: Delaware law, without regard to conflicts of law principles.
- Recall@5 within 0.00; best gold rank within 9, corpus >10; 11 chunks in C003
- Hittable by any chunk: C003:12.1 True

Gold C003:12.1 (124 chars):

> 12.1 This Agreement will be governed by the laws of the State of Delaware without regard to its conflicts of law principles.

Top 5 within the contract:

1. `C003:semantic:0000` score 0.6216 (no hit): EXHIBIT 10.18 CERTAIN CONFIDENTIAL INFORMATION CONTAINED IN THIS DOCUMENT, MARKED WITH “[***]”, HAS BEEN EXCLUDED BECAUSE IT IS NOT MATERIAL AND WOULD BE COMPETITIVELY HARMFUL IF PUBLICLY DISCLOSED. MASTER SUPPLY AGREEMENT THIS MASTER SUPPLY AGREEMENT (“Agreement”) is made as of 31 October 2019 (“Effective Date”) by and between Premier Nutrition Company, LLC, a Delaware limited liability company w [...]
2. `C003:semantic:0005` score 0.5395 (no hit): Neither Party may transfer or assign any of its rights or obligations under this Agreement without the prior written consent of the other Party, except that either Party may assign this Agreement to any entity controlled by it, its parents, subsidiaries, or affiliates, or to any purchaser of the business to which this Agreement relates subject to the other Parties consent which will not be unreaso [...]
3. `C003:semantic:0007` score 0.5368 (no hit): Government Affirmative Action Regulations. During the performance of this contract or any purchase order issued hereunder, the Supplier agrees to comply with all applicable Federal, state and local laws respecting discrimination in employment and non-segregation of facilities including, but not limited to, requirements set out at 41 CFR §60-1.4, 41 CFR §61-300.10, 29 CFR Part 471 Appendix A to Sub [...]
4. `C003:semantic:0001` score 0.5201 (no hit): Orders not rejected in writing within such time will be deemed confirmed and accepted by Supplier. Each Purchase Order issued by PNC or its TPMs and accepted by Supplier shall be governed by the terms and conditions of this Agreement. Additional terms included in acknowledgments, standard terms and conditions, or any other documents or communications exchanged by the Parties in connection with the [...]
5. `C003:semantic:0008` score 0.5080 (no hit): Supplier will comply with all applicable environmental laws and reporting obligations, maintain all required permits, and strive to responsibly manage the impacts of their operations on the environment. 20 Anticorruption. Suppliers will not, directly or indirectly, offer improper gifts to government employees, engage in bribery or fraud, or take any other action that would cause a violation of the [...]

## Q034 (exact, answered)

**failure_category: chunking** - 10.3 sits in a 1,537-token chunk truncated at 512; a 3-token 'ARTICLE 8.' chunk ranks 1 and gold ranks 10

- Question: What form must an amendment or modification take to be valid?
- Gold answer: Unless otherwise expressly provided, it must be in writing and executed by both parties.
- Recall@5 within 0.00; best gold rank within 10, corpus >10; 13 chunks in C013
- Hittable by any chunk: C013:10.3 True

Gold C013:10.3 (470 chars):

> 10.3 Entire Agreement; Amendments. This Agreement (including the exhibits, any written schedules, supplements or amendments) constitutes the entire agreement between the Parties, and shall supersede any prior oral or written agreements between the Parties, relating to the subject matter hereof. Except as otherwise expressly provided in this Agreement, any amendment, modification or change to this Agreement will be void unless in writing and executed by both Parties.

Top 5 within the contract:

1. `C013:semantic:0005` score 0.5456 (no hit): ARTICLE 8.
2. `C013:semantic:0003` score 0.5346 (no hit): INDEMNIFICATION 5.1 Indemnification. Each party (“Indemnifying Party”) shall indemnify the other party, its officers, directors, agents, employees, and assigns (each, an “Indemnified Party”), and undertake to defend and hold the Indemnified Party harmless from and against any claim, demand, suits, cause of action, losses, penalties, obligations, liabilities, damages, and expenses (including court  [...]
3. `C013:semantic:0009` score 0.5345 (no hit): 10.14 Public Announcements. Notwithstanding anything to the contrary set forth herein, each Party acknowledges that the other Party (the “Public Party”) is or may become a publicly-held company, and in conjunction with its duties as a publicly-held company, such Public Party may from time to time be required to report to the public by filing appropriate disclosure statements with the Securities an [...]
4. `C013:semantic:0008` score 0.5143 (no hit): The headings of the Sections of this Agreement are inserted for convenience of reference only and do not form a part or affect the meaning hereof.
5. `C013:semantic:0006` score 0.4926 (no hit): NOTICES 8.1 Notices. All notices, requests, statements or payments will be made to the addresses and persons specified on the signature page below. All notices, requests, statements or payments will be made in writing. Notices required to be in writing will be delivered by hand delivery, overnight delivery or U.S. mail. Notice by hand delivery or overnight delivery will be deemed to have been rece [...]

## Q043 (multi_clause, answered)

**failure_category: chunking** - new under R1c: 17.9.2 to 17.9.4 sit in a 567-token chunk over the model limit; ranks 9 of 40

- Question: After an unresolved dispute under Section 17.9.1, where must the dispute be brought, and may NICE stop payments while it is pending?
- Gold answer: The dispute must be brought exclusively before the competent courts in the Tel-Aviv-Jaffa District in Israel, without affecting either party's right to seek injunctions before the competent Court; NICE may not stop or delay payment or other performance because of the dispute.
- Recall@5 within 0.00; best gold rank within 9, corpus 9; 40 chunks in C018
- Hittable by any chunk: C018:17.9.2 True, C018:17.9.3 True, C018:17.9.4 True

Gold C018:17.9.2 (198 chars):

> 17.9.2. Any dispute that the parties are unable to resolve pursuant to Section 17.9.1. within 30 Days, will be submitted exclusively to the competent courts in the Tel-Aviv-Jaffa District in Israel.

Gold C018:17.9.3 (555 chars):

> 17.9.3. Without derogating from rights of termination as detailed in this Agreement, it is clarified that Contractor will continue to provide the Manufacturing Outsourcing Services and NICE shall continue to perform its obligations hereunder during any litigation, mediation or legal proceedings commenced pursuant to this Section 17.9. above and the existence of a Dispute shall not enable Contractor to stop work or services or otherwise not timely perform its obligations or enable NICE to stop payments or otherwise not timely perform its obligations.

Gold C018:17.9.4 (111 chars):

> 17.9.4. The foregoing shall not affect the right of the parties to seek injunctions before the competent Court.

Top 5 within the contract:

1. `C018:semantic:0028` score 0.6228 (no hit): 16.2. Notwithstanding the aforesaid in Section 16.1. and any possible implication to the contrary herein or as a result of the course of conduct of the parties, NICEshall be entitled, at its sole discretion, to terminate this Agreement, in whole or in part, at any time during the Initial Term or the Extended Term, with or without cause, upon a prior written notice of termination to Contractor of n [...]
2. `C018:semantic:0031` score 0.6088 (no hit): MISCELLANEOUS. 17.1. ENTIRE AGREEMENT. This Agreement, Schedules, Exhibits and Appendices constitute the entire agreement between the parties in connection with its subject matter and supersede all prior communications and agreements between the parties relating to its subject matter. Notwithstanding anything to the contrary, no documents, procedures, methods or policies shall bind the Parties unl [...]
3. `C018:semantic:0025` score 0.6078 (no hit): [Deleted] 15. FUNDAMENTAL BREACH AND REMEDIES 15.1. Except as provided in Sections 15.2 and 15.3, any breach by any Party of this Agreement which was not remedied within forty-five (45) Days from the date of notice, shall be regarded as a fundamental breach. 15.2. Notwithstanding the aforementioned in Section 15.1, any delay in the Due Date and/or Shipment Date, which was not remedied within thirt [...]
4. `C018:semantic:0026` score 0.6039 (no hit): 15.4. Notwithstanding anything to the contrary contained herein or otherwise, Contractor's liability to NICE for any indirect, special, incidental, exemplary or consequential damages as a result of any claim arising under this Agreement or in connection therewith, regardless of whether Contractor has been advised of the possibility of such damages, shall not exceed five million US dollars ($5,000, [...]
5. `C018:semantic:0039` score 0.5931 (no hit): SET-OFF. NICE shall only be entitled to setoff any amount due to Contractor against any amount due from Contractor to NICE, if the setoff amount is: (i) due according to this Agreement and is subject to an invoice lawfully issued hereunder; or (ii) liquidated damages according to this Agreement. In the event of setoff, Contractor shall receive, at the same time, a written notice signed by vice pre [...]

## Q141 (numeric, answered)

**failure_category: chunking** - new under R1c: the Exhibit D escalation sentence sits in a 1,705-token chunk truncated at 512; ranks 9 of 13

- Question: By how much does the annual O&M Services Fee increase each year, and from when?
- Gold answer: It escalates at three percent (3%) per year, beginning at the first anniversary of the Services Commencement Date.
- Recall@5 within 0.00; best gold rank within 9, corpus >10; 13 chunks in C013
- Hittable by any chunk: C013:p0013 True

Gold C013:p0013 (246 chars):

> PAYMENT FREQUENCY INITIAL ANNUAL SERVICES FEE (AS MARKED) o QUARTERLY $41,000 þ SEMI-ANNUALLY o ANNUALLY The Services Fee will escalate at a rate of three percent (3%) per year beginning at the first anniversary of the Services Commencement Date.

Top 5 within the contract:

1. `C013:semantic:0002` score 0.4542 (no hit): TERM; TERMINATION 3.1 Term. (a) The term of this Agreement shall commence on the Services Commencement Date and remain effective for ten (10) years (the “Initial Term”) unless terminated in accordance with its terms. This Agreement shall be subject to an automatic extension for consecutive one (1) year periods thereafter (each, an “Extension Term” and together with the Initial Term, the “Term”), u [...]
2. `C013:semantic:0012` score 0.4243 (no hit): Billing Rate Schedule for Non-Covered Services Payment for Non-Covered Services shall be on a Time & Materials Basis per the following schedule: 1. Service Provider Employees billed at $[*] per hour. 2. Subcontractor charges will be billed at cost plus [*] percent ([*]%). 3. Materials, travel, lodging and other expenses will be billed at direct cost plus [*] percent ([*]%). 4. Hourly Rates listed  [...]
3. `C013:semantic:0001` score 0.4227 (no hit): COMPENSATION AND PAYMENT 2.1 Services Fee. (a) As full compensation to Service Provider for the performance of Services hereunder, Owner shall pay Service Provider the Services Fee (“Services Fee”) set forth on Exhibit D hereto. (b) Unless agreed otherwise in writing by Owner or pursuant to Section 1.4, the payment of Services Fee shall be full consideration for all time and materials used by Serv [...]
4. `C013:semantic:0010` score 0.3795 (no hit): CHECKED): o | SERVICE DESCRIPTION: RECALIBRATION OR REPLACEMENT OF DAS SENSORS AND METERS (PER | SERVICE FREQUENCY: EVERY 3 YEARS MANUFACTURER’S INSTRUCTIONS) CHECKED): þ | SERVICE DESCRIPTION: INVERTER PREVENTIVE MAINTENANCE PER MANUFACTURER’S OPERATING | SERVICE FREQUENCY: ANNUALLY GUIDELINES. CHECKED): þ | SERVICE DESCRIPTION: CLEANING OF INVERTER CABINET AIR VENTS | SERVICE FREQUENCY: BI-ANNUA [...]
5. `C013:semantic:0000` score 0.3735 (no hit): Exhibit 99.5 [*] Designates portions of this document that have been omitted pursuant to a request for confidential treatment filed separately with the Commission. OPERATIONS AND MAINTENANCE AGREEMENT Service Provider: Solar Power, Inc. SEF Host Customer: Aerojet — Phase 1 SEF Site Location: Rancho Cordova, CA THIS OPERATIONS AND MAINTENANCE AGREEMENT (this “Agreement”) is made and entered into as [...]
