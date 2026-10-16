# Retrieval failures: R1b_dev

Dataset gold, split dev, git 07554cd, index parser-2.0.0-71420fefe70b36a41f2...

A failure is a scored unit with within-contract Recall@5 < 1. 16 of 81 scored units failed.

| failure_category | count |
|-|-|
| parsing | 0 |
| chunking | 0 |
| metadata | 4 |
| lexical | 5 |
| embedding | 2 |
| ranking | 5 |
| context | 0 |
| generation | 0 |
| label | 0 |

| question category | failures |
|-|-|
| clause_number | 1 |
| comparison | 3 |
| exact | 4 |
| negation | 1 |
| no_answer | 3 |
| numeric | 3 |
| paraphrase | 1 |

## Q002 (clause_number, answered)

**failure_category: lexical** - as R0: 'Certificate of Analysis' only in the 141-char clause 1.6, diluted in a ~490-token chunk; rank 7 of 19

- Question: Which clause requires a Certificate of Analysis with each shipment of Ingredients?
- Gold answer: Clause 1.6.
- Recall@5 within 0.00; best gold rank within 7, corpus >10; 19 chunks in C003
- Hittable by any chunk: C003:1.6 True

Gold C003:1.6 (141 chars):

> 1.6 Supplier will provide a Certificate of Analysis (“COA”) completed in accordance with the Specifications with any shipment of Ingredients.

Top 5 within the contract:

1. `C003:recursive:0003` score 0.6520 (no hit): Purchase Orders and other business transactions, as may be advised by PNC, for each Ingredient shipment. Supplier will provide, itself or through a third-party provider, the information via Electronic Data Interface (“EDI”) if and as requested by PNC. The technical specifications for all required EDI transactions will be provided by PNC. 2 2 Quality and Food Safety 2.1 For the purposes set forth i [...]
2. `C003:recursive:0005` score 0.6304 (no hit): 2.6 PNC or its contracted third-party auditors may enter and audit/inspect Supplier’s facilities where the Ingredients are produced, stored, packaged or otherwise processed [***] unless food safety is at issue or PNC has a good faith reason to believe the Ingredients are being stored, packaged, or processed 3 in a way that is inconsistent with the Specifications, in which case an audit may be perf [...]
3. `C003:recursive:0004` score 0.6125 (no hit): USC §301 et seq and shall submit a copy of such plan (and any changes thereto) to PNC upon PNC’s request. Supplier will conduct [***] third-party food safety/food defense audits (the “Audits”) in compliance with, and consistent with, relevant audit schemes approved by the Global Food Safety Initiatives, AIB International, Silliker, or GMA SAFE. Supplier will submit summaries of audit reports to PN [...]
4. `C003:recursive:0000` score 0.5882 (no hit): EXHIBIT 10.18 CERTAIN CONFIDENTIAL INFORMATION CONTAINED IN THIS DOCUMENT, MARKED WITH “[***]”, HAS BEEN EXCLUDED BECAUSE IT IS NOT MATERIAL AND WOULD BE COMPETITIVELY HARMFUL IF PUBLICLY DISCLOSED. MASTER SUPPLY AGREEMENT THIS MASTER SUPPLY AGREEMENT (“Agreement”) is made as of 31 October 2019 (“Effective Date”) by and between Premier Nutrition Company, LLC, a Delaware limited liability company w [...]
5. `C003:recursive:0013` score 0.5852 (no hit): constitute a breach of this Agreement. Supplier shall provide to PNC a certificate evidencing such insurance within thirty (30) days of a request for same from PNC. 7.7 Supplier shall, at its own expense, maintain throughout the term of this Agreement, all insurance required by law or regulation in all countries in which this Agreement will be performed. 8 Recall. If Ingredients provided by Suppli [...]

## Q009:C025 (comparison, answered)

**failure_category: embedding** - as R0: the query is mostly contract IDs; the renewal-notice sentence in clause 2 ranks beyond 10 of 26

- Question: Compare the notice to prevent renewal in C002 and C025. What does each require?
- Gold answer: C002 requires written notice of non-renewal at least three calendar months before the current Term expires. C025 requires written notice at least 60 days before the current or successive three-year term ends.
- Recall@5 within 0.00; best gold rank within >10, corpus >10; 26 chunks in C025
- Hittable by any chunk: C025:2 True

Gold C025:2 (674 chars):

> 2. Term of Agreement. Agent’s appointment hereunder shall commence on the next business day after the later of (i) the date hereof, or (ii) the date Agent has confirmed that Client’s records have been converted to Agent’s system (the “Effective Date”), and shall continue for three years thereafter (the “Initial Term”). Unless either party gives written notice of termination of this Agreement at least 60 days prior to the end of the Initial Term, or any successive three-year term, this Agreement shall automatically renew for successive additional three-year terms; provided, however, that this Agreement shall automatically terminate upon the dissolution of the client.

Top 5 within the contract:

1. `C025:recursive:0017` score 0.5133 (no hit): • Maintaining shareholder consents to electronic delivery of materials • Review and reporting of information required by the Office of Foreign Asset Control Security Issuance Functions • Qualifying under the rules of the NYSE and NASDAQ/AMEX to act in the dual capacity as transfer agent and registrar • Maintaining mail and window facilities for the receipt of transfer requests • Maintaining and se [...]
2. `C025:recursive:0011` score 0.5103 (no hit): changes, including, but not limited to, delays in delivering materials to Agent or changes in a mailing commencement date, may result in additional fees and/or expenses. 17. Notices. All notices, demands and other communications given pursuant to this Agreement shall be in writing, shall be deemed effective on the date of receipt, and may be sent by overnight delivery service, or by certified or r [...]
3. `C025:recursive:0022` score 0.5103 (no hit): to Client or any of its agents or representatives by or on behalf of Agent hereunder that are not set forth above will be based on Agent’s standard fees at the time such services are provided or, if no standard fees have been established, an appraisal of the work to be performed. Exhibit C DOCUMENTS AND NOTIFICATIONS TO BE DELIVERED TO AGENT Prior to the Effective Date, to the extent not previousl [...]
4. `C025:recursive:0013` score 0.5036 (no hit): executed and delivered, shall be deemed an original, and all such counterparts when taken together shall constitute one and the same original instrument. (h) Entire Agreement. This Agreement constitutes the entire understanding of the parties with respect to the subject matter hereof and supercedes all prior written or oral communications, understandings, and agreements with respect to the subject [...]
5. `C025:recursive:0023` score 0.4995 (no hit): c) no shares have been reserved for future issuance except as set forth on the attached list of existing agreements pursuant to which Shares have been reserved for future issuance, which list specifies the number of reserved Shares subject to each such existing agreement and the substantive provisions thereof. d) each shareholder list provided to Agent is true and complete; or no Shares are outsta [...]

## Q010:C004 (comparison, answered)

**failure_category: ranking** - as R0: 7.3 'Rights to termination' ranks first; the notice under '1.3 Renewal' ranks 9 of 10

- Question: How do C004 and C020 differ in the notice required to terminate at a party's option?
- Gold answer: C004 requires six months' notice; C020 requires 90 days' advance written notice.
- Recall@5 within 0.00; best gold rank within 9, corpus >10; 10 chunks in C004
- Hittable by any chunk: C004:1.3 True

Gold C004:1.3 (316 chars):

> 1.3 Renewal This agreement will be automatically renewed at the end of every ten (10) year term, with each subsequent term of renewal being for a ten (10) year term. A six (6) months notice must be given by either party of their intention to terminate relations due to any reason other than breach of this agreement.

Top 5 within the contract:

1. `C004:recursive:0004` score 0.5825 (no hit): 7.3 Rights to termination Without prejudice to any right or remedy both parties may have against each other for breach or non-performance of this Agreement each party shall have the right to summarily terminate this Agreement: (a) On the committing of a material breach of this agreement providing that where the breach is capable of rectification the breaching party has been advised in writing of t [...]
2. `C004:recursive:0006` score 0.5532 (no hit): 14.2 Entire Agreement This agreement contains the entire understanding of the parties with respect to the subject matter hereof and supersedes all prior agreements relating thereto, written or oral, between the parties. Amendments to this agreement must be in writing, signed by the duly authorized officers of the parties. The terms of any purchase order are expressly excluded 14.3 Conflicting Term [...]
3. `C004:recursive:0007` score 0.5502 (no hit): of the events below: (i) The outbreak of hostilities (whether or not accompanied by any formal declaration of war), riot, civil disturbance, or acts of terrorism; or (ii) The act of any government or competent authority (including the cancellation or revocation of any approval, authority or permit); or (iii) Fire, explosion, flood, inclement weather, or natural disaster; or (iv) The declaration of [...]
4. `C004:recursive:0001` score 0.5444 (no hit): document. The party responsible for documentation fees and costs will be the Customer. 2.2 Provision by the Customer The Customer agrees to supply to the Manufacturer at its own expense, within a reasonable period of time, all documentation and information as is reasonably required by or would be beneficial to the Manufacturer in the performance of its obligations under this agreement. 3. COVENANT [...]
5. `C004:recursive:0003` score 0.5213 (no hit): Manufacturer return such rejected Product to the Manufacturer. Products not rejected within the foregoing time periods shall be deemed accepted by the Customer. In the event that the Manufacturer determines that the returned Product is defective and properly rejected by the Customer, the Manufacturer shall credit to the Customer the value of the defective product and the associated shipping costs. [...]

## Q015:C006 (comparison, answered)

**failure_category: lexical** - as R0: the 123-char '12.3 Governing Law' clause is a small part of a boilerplate chunk; beyond rank 10 of 37

- Question: Which governing law applies in C006 and C014?
- Gold answer: C006 is governed by New Jersey law; C014 is governed by California law.
- Recall@5 within 0.00; best gold rank within >10, corpus >10; 37 chunks in C006
- Hittable by any chunk: C006:12.3 True

Gold C006:12.3 (123 chars):

> 12.3. Governing Law. This Agreement shall be construed and enforced in accordance with the laws of the State of New Jersey.

Top 5 within the contract:

1. `C006:recursive:0033` score 0.5058 (no hit): right unless such party has signed an express written waiver as to a particular matter for a particular period of time. 12.6. Severability. If any provision of this Agreement shall be found by a court of competent jurisdiction to be void, invalid or unenforceable, the provision shall be considered severed from this Agreement and shall not affect the validity or enforceability of the remainder of t [...]
2. `C006:recursive:0008` score 0.4962 (no hit): responsibility, jurisdiction, and authority to approve the to importation, commercialization, transport, storage, marketing and sale of the Treated Integra Product or Partially Treated Integra Product in any country or jurisdiction outside of the United States. 1.26. “Sale” or “Sales” or “Sell” or “Sold” means the transfer or disposition by Integra or its Affiliates of a Treated Integra Product or [...]
3. `C006:recursive:0001` score 0.4888 (no hit): under common control with, a party to this Agreement. For purposes of this Section 1.1, the term “control” (with a correlative meaning for “controlled by”) means the possession, directly or indirectly, of the power to direct or cause the direction of the management and policies of the subject corporation, person or entity, whether through the ownership of voting securities, by contract or otherwis [...]
4. `C006:recursive:0034` score 0.4729 (no hit): assigns. Neither party shall assign their respective rights under this Agreement without the prior written consent of the other party. Notwithstanding the foregoing, no such consent shall be required for either party to assign this Agreement (i) to an Affiliate provided the party to this Agreement continues to be liable for all obligations hereunder, or (ii) in connection with a merger or sale of  [...]
5. `C006:recursive:0035` score 0.4678 (no hit): undertaking under the same or similar circumstances). 12.15. Independent Contractors. Each party shall act solely as an independent contractor, and nothing in this Agreement shall be construed to give either party the power or authority to act for, bind or commit the other party in any way. Nothing herein shall be construed to create the relationship of partnership, principal and agent or joint ve [...]

## Q024 (exact, answered)

**failure_category: lexical** - as R0: 'Certificate of Analysis' only in clause 1.6; rank 8 of 19

- Question: What certificate must Supplier provide with each shipment of Ingredients?
- Gold answer: A Certificate of Analysis completed in accordance with the Specifications.
- Recall@5 within 0.00; best gold rank within 8, corpus 10; 19 chunks in C003
- Hittable by any chunk: C003:1.6 True

Gold C003:1.6 (141 chars):

> 1.6 Supplier will provide a Certificate of Analysis (“COA”) completed in accordance with the Specifications with any shipment of Ingredients.

Top 5 within the contract:

1. `C003:recursive:0003` score 0.6907 (no hit): Purchase Orders and other business transactions, as may be advised by PNC, for each Ingredient shipment. Supplier will provide, itself or through a third-party provider, the information via Electronic Data Interface (“EDI”) if and as requested by PNC. The technical specifications for all required EDI transactions will be provided by PNC. 2 2 Quality and Food Safety 2.1 For the purposes set forth i [...]
2. `C003:recursive:0004` score 0.6463 (no hit): USC §301 et seq and shall submit a copy of such plan (and any changes thereto) to PNC upon PNC’s request. Supplier will conduct [***] third-party food safety/food defense audits (the “Audits”) in compliance with, and consistent with, relevant audit schemes approved by the Global Food Safety Initiatives, AIB International, Silliker, or GMA SAFE. Supplier will submit summaries of audit reports to PN [...]
3. `C003:recursive:0005` score 0.6392 (no hit): 2.6 PNC or its contracted third-party auditors may enter and audit/inspect Supplier’s facilities where the Ingredients are produced, stored, packaged or otherwise processed [***] unless food safety is at issue or PNC has a good faith reason to believe the Ingredients are being stored, packaged, or processed 3 in a way that is inconsistent with the Specifications, in which case an audit may be perf [...]
4. `C003:recursive:0013` score 0.6308 (no hit): constitute a breach of this Agreement. Supplier shall provide to PNC a certificate evidencing such insurance within thirty (30) days of a request for same from PNC. 7.7 Supplier shall, at its own expense, maintain throughout the term of this Agreement, all insurance required by law or regulation in all countries in which this Agreement will be performed. 8 Recall. If Ingredients provided by Suppli [...]
5. `C003:recursive:0000` score 0.6233 (no hit): EXHIBIT 10.18 CERTAIN CONFIDENTIAL INFORMATION CONTAINED IN THIS DOCUMENT, MARKED WITH “[***]”, HAS BEEN EXCLUDED BECAUSE IT IS NOT MATERIAL AND WOULD BE COMPETITIVELY HARMFUL IF PUBLICLY DISCLOSED. MASTER SUPPLY AGREEMENT THIS MASTER SUPPLY AGREEMENT (“Agreement”) is made as of 31 October 2019 (“Effective Date”) by and between Premier Nutrition Company, LLC, a Delaware limited liability company w [...]

## Q025 (exact, answered)

**failure_category: metadata** - 'master supply agreement' pulls the title and preamble chunk to rank 1; 12.1 ranks 10

- Question: Which state’s law governs the master supply agreement?
- Gold answer: Delaware law, without regard to conflicts of law principles.
- Recall@5 within 0.00; best gold rank within 10, corpus >10; 19 chunks in C003
- Hittable by any chunk: C003:12.1 True

Gold C003:12.1 (124 chars):

> 12.1 This Agreement will be governed by the laws of the State of Delaware without regard to its conflicts of law principles.

Top 5 within the contract:

1. `C003:recursive:0000` score 0.6219 (no hit): EXHIBIT 10.18 CERTAIN CONFIDENTIAL INFORMATION CONTAINED IN THIS DOCUMENT, MARKED WITH “[***]”, HAS BEEN EXCLUDED BECAUSE IT IS NOT MATERIAL AND WOULD BE COMPETITIVELY HARMFUL IF PUBLICLY DISCLOSED. MASTER SUPPLY AGREEMENT THIS MASTER SUPPLY AGREEMENT (“Agreement”) is made as of 31 October 2019 (“Effective Date”) by and between Premier Nutrition Company, LLC, a Delaware limited liability company w [...]
2. `C003:recursive:0001` score 0.5964 (no hit): the item, quantities, price, delivery dates, and delivery and payment terms (each a “Purchase Order”). 1.3 PNC and Supplier may enter certain Master Purchase Commitments from time to time during the Term of this Master Supply Agreement. Such Master Purchase Commitments and any Purchase Orders issued against such Commitments shall be subject exclusively to the terms and conditions of this Agreement [...]
3. `C003:recursive:0016` score 0.5477 (no hit): withheld or delayed. 14 Supplier Conduct. Supplier agrees to engage in responsible and ethical business practices and conduct itself in full compliance with all applicable laws, rules, and regulations in every country in which it does business. 15 California Transparency Act. PNC does not accept or support the use of illegal, abusive, or forced labor in our own facilities. Within its supply chain, [...]
4. `C003:recursive:0012` score 0.5317 (no hit): 7.4 Supplier shall maintain insurance with an insurance company with an equivalent of an A.M. Best rating of “A” or better, of the following kinds and in the following amounts during the term of this Agreement: 7.5 7.5.1 Comprehensive General Liability (CGL) Insurance with limits of not less than [***] each occurrence and [***] in the aggregate, including Contractual, Completed-Operations and 7 Pr [...]
5. `C003:recursive:0003` score 0.4989 (no hit): Purchase Orders and other business transactions, as may be advised by PNC, for each Ingredient shipment. Supplier will provide, itself or through a third-party provider, the information via Electronic Data Interface (“EDI”) if and as requested by PNC. The technical specifications for all required EDI transactions will be provided by PNC. 2 2 Quality and Food Safety 2.1 For the purposes set forth i [...]

## Q029 (exact, answered)

**failure_category: ranking** - as R0: the US-dollar sentence buried in the long clause 6.1; rank 8 of 37

- Question: In which currency must payments under the agreement be made?
- Gold answer: United States dollars.
- Recall@5 within 0.00; best gold rank within 8, corpus >10; 37 chunks in C006
- Hittable by any chunk: C006:6.1 True

Gold C006:6.1 (1510 chars):

> 6.1. Payment Terms and Reports. Payments due under Section 2.2 shall be payable to PcoMed by Integra on a quarterly basis within 45 days following the end of each calendar quarter. Each such payment shall be accompanied by a statement setting forth in reasonable detail (i) the number and type of Treated Integra Product and Partially Treated Integra Product sold and the Net Sales applicable thereto, (ii) a breakdown of all the components of Net Sales for the determination of payments due under Sections 2.2 (the numbers may be and type of products may be stated in the aggregate and not by customer and are not required to be detailed by geographic area unless Fee rates are different in different geographic areas). Treated Integra Product and/or Partially Treated Integra Product shall be considered as being sold for the purpose of the calculation of payments due under Sections 2.2 when the payments for the Treated Integra Product and/or Partially Treated Integra Product are received by Integra or its Affiliates from a Third Party. All payments to be made under this Agreement shall be paid in United States dollars. Net Sales of Treated Integra Product and/or Partially Treated Integra Pr [...]

Top 5 within the contract:

1. `C006:recursive:0010` score 0.5950 (no hit): The Fee rate payable shall be determined based on whether this Agreement is exclusive or non-exclusive at the time of Integra’s Sale of Partially Treated Integra Product, not at the time of PcoMed’s production of the Partially Treated Integra Product. (c) Fee Adjustment. The Fees may be subject to reduction according to the provisions of Sections 8.5 and 10.1. If it becomes necessary for Integra t [...]
2. `C006:recursive:0021` score 0.5891 (no hit): Partially Treated Integra Product (other than taxes imposed on the income or revenues of PcoMed). All amounts due hereunder shall be without deduction of exchange, collection or other charges, provided that if Integra is required to withhold and pay on behalf of PcoMed any income or other similar tax with respect to the amounts payable under this Agreement, Integra shall deduct such tax payments f [...]
3. `C006:recursive:0013` score 0.5795 (no hit): Payments due under Section 2.4 for any Minimum Payment Period or (ii) fails to make the payments described in Sections 2.1, 2.2, or 2.3 when due, or otherwise defaults under any provision of this Agreement, the exclusive Rights granted to Integra under Section 3.1 shall, at the option of PcoMed, to be exercised in PcoMed’s sole and absolute discretion at any time, convert to a non-exclusive arrang [...]
4. `C006:recursive:0005` score 0.5744 (no hit): without limitation, functional specifications, object libraries, design documentation, technical documentation, statements of principles of operations, schematics, programmers’ guides, and other documentation, data, programs and information and works of authorship, whether or not patentable, copyrightable or susceptible to any other form of legal protection. 1.15. “Minimum Payment” means the amoun [...]
5. `C006:recursive:0008` score 0.5613 (no hit): responsibility, jurisdiction, and authority to approve the to importation, commercialization, transport, storage, marketing and sale of the Treated Integra Product or Partially Treated Integra Product in any country or jurisdiction outside of the United States. 1.26. “Sale” or “Sales” or “Sell” or “Sold” means the transfer or disposition by Integra or its Affiliates of a Treated Integra Product or [...]

## Q034 (exact, answered)

**failure_category: ranking** - the R0 boundary split is gone (no top-5 chunk holds part of the quote), but the 10.3 amendment chunk ranks 7 of 27 behind confidentiality text

- Question: What form must an amendment or modification take to be valid?
- Gold answer: Unless otherwise expressly provided, it must be in writing and executed by both parties.
- Recall@5 within 0.00; best gold rank within 7, corpus >10; 27 chunks in C013
- Hittable by any chunk: C013:10.3 True

Gold C013:10.3 (470 chars):

> 10.3 Entire Agreement; Amendments. This Agreement (including the exhibits, any written schedules, supplements or amendments) constitutes the entire agreement between the Parties, and shall supersede any prior oral or written agreements between the Parties, relating to the subject matter hereof. Except as otherwise expressly provided in this Agreement, any amendment, modification or change to this Agreement will be void unless in writing and executed by both Parties.

Top 5 within the contract:

1. `C013:recursive:0012` score 0.5488 (no hit): subsequently becomes part of the public domain by publication or otherwise, except by the receiving party’s wrongful act; (2) information that the receiving Party can demonstrate was in its possession prior to receipt thereof from the disclosing Party and not otherwise subject to an obligation of confidentiality; or (3) information received by a Party from a third party having no obligation of sec [...]
2. `C013:recursive:0016` score 0.5449 (no hit): No waiver by either Party of a breach of any term or provision contained herein shall be effective unless signed and in writing and signed by the waiving party. No consent by either Party to, or waiver of, a breach by either Party, whether express or implied, shall be construed, operate as, or constitute a consent to, waiver of, or excuse of any other or subsequent or succeeding breach by either P [...]
3. `C013:recursive:0011` score 0.5197 (no hit): have, whether at law or in equity. EACH OF THE PARTIES HEREBY WAIVES ANY RIGHT TO TRIAL BY JURY WITH RESPECT TO ANY DISPUTE ARISING OUT OF OR RELATING TO THIS CONTRACT. During the course of the dispute resolution procedures provided in this Article 6 (Dispute Resolution), Service Provider shall continue to perform its obligations hereunder in good faith until the final resolution of the dispute, c [...]
4. `C013:recursive:0010` score 0.5183 (no hit): Party shall be made without such Party’s prior written consent. (c) Any dispute as to whether or not the Indemnified Party’s right to indemnification applies, and the amount of the Indemnity Claim (as it may have been compromised or settled by the Indemnified Party, or determined in a proceeding, pending resolution of such dispute) shall be resolved in accordance with the dispute resolution proced [...]
5. `C013:recursive:0005` score 0.5064 (no hit): copy and electronic formats. (b) Service Provider shall prepare reports and data related to the maintenance of hazardous materials introduced on-site by the Service Provider at the SEF in a manner complying with all applicable laws. 1.9 Performance of Operational Services Service Provider shall perform the operational portion of the Services in a professional manner consistent with standards for t [...]

## Q054 (negation, answered)

**failure_category: ranking** - new under R1b: the exclusivity clause 17 ranks 7 of 10; a confidentiality chunk ranks first

- Question: Is Flotek prohibited from buying terpene-based products from suppliers other than FCC?
- Gold answer: No. Flotek may purchase terpene-based products, including Terpene Product, from other sources.
- Recall@5 within 0.00; best gold rank within 7, corpus 7; 10 chunks in C001
- Hittable by any chunk: C001:17 True

Gold C001:17 (378 chars):

> 17. Other Sales and Purchases. FCC will be permitted during the Term to sell terpene to other parties who will utilize or resale such terpene for oilfield solvent applications. Notwithstanding any of the terms of this Agreement, Flotek shall not be restricted from purchasing any terpene-based product, including but not limited to, Terpene Product, from sources other than FCC.

Top 5 within the contract:

1. `C001:recursive:0004` score 0.7490 (no hit): to the other party hereto pursuant to this Agreement are considered by the disclosing party as being highly confidential in nature. The recipient party agrees to take all reasonable precaution to prevent disclosure of such information to third parties. The recipient party shall hold in confidence any technical or business information the recipient party may learn, observe or otherwise obtain conce [...]
2. `C001:recursive:0007` score 0.7486 (no hit): The rights and obligations of the parties hereto pursuant to Sections 12, 13, 15, 16, 18, and 19 shall survive the Term. 19. Warranties. FCC warrants to Flotek that: (a) all of the Terpene Product supplied by FCC to Flotek shall: (i) conform to the specifications set forth in Section 1; (ii) comply with all relevant laws and regulations including, without limitation, laws and regulations of each o [...]
3. `C001:recursive:0000` score 0.7473 (no hit): Exhibit 10.1 Information identified with “[***]” has been excluded from this exhibit because it is both not material and would likely cause competitive harm to the registrant if publicly disclosed. SUPPLY AGREEMENT This Supply Agreement (the “Agreement”) is entered into as of February 28, 2019 by and between Florida Chemical Company, LLC, a Delaware limited liability company (“FCC”) and Flotek Che [...]
4. `C001:recursive:0002` score 0.7253 (no hit): endeavors to satisfy such order as soon as practicable, and Flotek shall inform FCC within ten (10) days of such communication whether it will order such Terpene Product pursuant to the revised delivery terms. (b) Shipments of Terpene Product to Flotek must be made by FCC from FCC’s facility within three (3) days of the date of the applicable purchase order. Delivery terms shall be FOB Winter Have [...]
5. `C001:recursive:0001` score 0.7192 (no hit): Exhibit A to this Agreement. “Year” means a calendar year. 2. Purchase and Sale. Flotek will from time to time during the Term purchase from FCC, and FCC will sell to Flotek, Terpene Product. 3. Term. The “Term” shall begin on the date hereof and shall expire December 31, 2023, subject to early termination pursuant to the terms of Section 19. Flotek, may, by written notice given to FCC on or befor [...]

## Q063 (no_answer, redacted)

**failure_category: lexical** - as R0: the 29-char 'Datec Contact Details [*****]' line in the cover page; beyond rank 10 of 42

- Question: What phone number is listed in the Datec contact details?
- Gold answer: The Datec contact details are redacted ([*****]).
- Recall@5 within 0.00; best gold rank within >10, corpus >10; 42 chunks in C019
- Hittable by any chunk: C019:p0001 True

Gold C019:p0001 (573 chars):

> Exhibit 10.21 Confidential treatment has been requested for portions of this exhibit. The copy filed herewith omits the information subject to the confidentiality request. Omissions are designated as [*****]. A complete version of this exhibit has been filed separately with the Securities and Exchange Commission. Bank of South Pacific Ltd Network Management Outsourcing Agreement Datec Contact Details [*****] [*****] [*****] [*****] [*****] [*****] [*****] [*****] [*****] [*****] Bank Of South Pacific Ltd Document outline prepared by Des Kearse: Datec PNG Ltd May 2004

Top 5 within the contract:

1. `C019:recursive:0005` score 0.6096 (no hit): Twenty-Four Hour (24Hour) Help Desk will be provided Monday to Friday outside of normal business hours. The Datec (PNG) LTD Deliverables 2.1 General Statements Datec will: (a) provide operational support services for designated Equipment and Networks; (b) perform moves, adds and changes (MACs) for data services; (c) provide pricing and perform MACs for data services; (d) take over where agreed and [...]
2. `C019:recursive:0041` score 0.5664 (no hit): List of Attachments supporting this Service Request Attachment / Filename (Content) 2.0 Contract Reference The terms and conditions will be applied as per the Network Management Outsourcing Agreement dated May 2004 between the Bank of South Pacific Limited and Datec PNG LTD. F 3.0 Requestor Information Initiator of Request | Name | ( | Mobile Position | e-mail | Fax Prime Contact | Name | ( | Mobi [...]
3. `C019:recursive:0010` score 0.5563 (no hit): affected software. 2.9.9 de-install software, as directed by the BSP, and remove it and any associated documentation to an area designated by the BSP; and 2.9.10provide verification of each completed software distribution, installation or de-installation, and update the asset management and software license management system(s) for that Software Supplier. 2.10 Technology (Equipment) Refresh Planni [...]
4. `C019:recursive:0009` score 0.5537 (no hit): Datec’s customer ISP services policy. 2.7 Management Tools Datec will: 2.7.1 Install, configure and test the selected management tools used to support problem management (e.g. to generate automatic alerts for critical outages) 2.7.2 Install, configure and test the selected management tools used to support performance and capacity management (e.g defining alert thresholds and performing notificatio [...]
5. `C019:recursive:0020` score 0.5533 (no hit): weekly, monthly and ad hoc basis as requested by BSP. Datec will undertake the following functions: 4.1.1 respond to user report enquiries 4.1.2 follow up errors with areas providing the source data 4.1.3 manage reporting platform 4.2 Types Of Reports Datec will make available to the BSP 4.2.1 the reports identified in this document and the Service Level Agreement 4.2.2 the reports and documents w [...]

## Q067 (no_answer, redacted)

**failure_category: lexical** - as R0: the short all-caps 'CPDC MAXIMUM LIABILITY' clause is diluted in its chunk; beyond rank 10 of 21

- Question: What is the maximum liability cap for CPDC to FUSION under the supply agreement?
- Gold answer: The liability cap is redacted ([***]) in clause 11.2.
- Recall@5 within 0.00; best gold rank within >10, corpus >10; 21 chunks in C005
- Hittable by any chunk: C005:11.2 True

Gold C005:11.2 (237 chars):

> 11.2 CPDC MAXIMUM LIABILITY. NOTWITHSTANDING ANY OTHER TERM HEREIN, OR ANY TERM OF THE MASTER SERVICES AGREEMENT. CPDC’S MAXIMUM LIABILITY TO FUSION UNDER THIS SUPPLY AGREEMENT FOR ANY REASON WHATSOEVER, INCLUDING, WILL NOT EXCEED [***].

Top 5 within the contract:

1. `C005:recursive:0014` score 0.7016 (no hit): 8. Survival. Any provision of this Supply Agreement, which, by its terms, is intended to survive the termination or expiration of this Supply Agreement, shall survive such termination or expiration of this Agreement. 9. Assignment. This Agreement shall inure to the benefit of and be binding upon the successors and assigns of the Parties hereto; provided, however, that neither Party shall transfer  [...]
2. `C005:recursive:0013` score 0.6982 (no hit): (d) CPDC fails to maintain a Drug Establishment License with Health Canada 7.3 Without limiting Section 11, in the event of for cause termination of this Agreement by FUSION pursuant to Section 7.2, CPDC’s maximum liability shall be no greater than that set forth in Section 11.2. 7.4 Termination by CPDC, For Cause. CPDC may terminate this Agreement immediately on written notice to FUSION if: (a) F [...]
3. `C005:recursive:0007` score 0.6957 (no hit): any regulatory approvals necessary to manufacture, handle, store, label, package and prepare under cGMP conditions Products for shipment, and the packaging, supply and export of Product to FUSION or its designees in accordance with the terms and conditions of this Agreement for the Clinical Phase. This includes, but is not limited to, the use and handling of radioactive materials. For greater cert [...]
4. `C005:recursive:0012` score 0.6830 (no hit): are not limited to, [***]. [***] Import Alert [***], the Parties shall amend this Supply Agreement to revise the [***] Territories. Negotiating in good faith, the Parties shall agree to a reasonable minimum percentages of Product supply to the each territory, including but not limited to [***] and such amendment shall be closed within [***] of CPDC notifying Fusion [***] Import Alert. 6.2 Term, Re [...]
5. `C005:recursive:0015` score 0.6830 (no hit): forth in this Agreement; or (c) the gross negligence or intentional misconduct of CPDC or any of its Affiliates, or any of their respective directors, officers, employees, provided CPDC will not have an indemnification obligation with respect to any Claim to the extent that FUSION has an indemnification obligation under Section 10.2. 10.2 By FUSION. FUSION shall defend, indemnify and hold CPDC and [...]

## Q073 (no_answer, redacted)

**failure_category: embedding** - the chunk holding 2.1(a) First Payment ranks beyond 10 of 37; the Minimum Payment Period definitions chunk ranks first

- Question: What dollar amount must Integra pay PcoMed as the first milestone payment upon full execution of the agreement?
- Gold answer: The first payment amount is redacted ($***) in clause 2.1(a).
- Recall@5 within 0.00; best gold rank within >10, corpus >10; 37 chunks in C006
- Hittable by any chunk: C006:2.1(a) True

Gold C006:2.1(a) (105 chars):

> (a) First Payment. Integra shall pay PcoMed $*** ( *** US dollars) upon full execution of this Agreement.

Top 5 within the contract:

1. `C006:recursive:0036` score 0.6809 (no hit): “Minimum Payment Period 6” means the one-year period commencing on the first day after Minimum Payment Period 5. “Minimum Payment Period 7” means the one-year period commencing on the first day after Minimum Payment Period 6. ATTACHMENT C NOTICE OF INITIAL ACCEPTANCE OF FIRST PRODUCT ORDER This Notice references the Agreement executed effective as of , 2013, by and between Integra LifeSciences Cor [...]
2. `C006:recursive:0010` score 0.6679 (no hit): The Fee rate payable shall be determined based on whether this Agreement is exclusive or non-exclusive at the time of Integra’s Sale of Partially Treated Integra Product, not at the time of PcoMed’s production of the Partially Treated Integra Product. (c) Fee Adjustment. The Fees may be subject to reduction according to the provisions of Sections 8.5 and 10.1. If it becomes necessary for Integra t [...]
3. `C006:recursive:0013` score 0.6676 (no hit): Payments due under Section 2.4 for any Minimum Payment Period or (ii) fails to make the payments described in Sections 2.1, 2.2, or 2.3 when due, or otherwise defaults under any provision of this Agreement, the exclusive Rights granted to Integra under Section 3.1 shall, at the option of PcoMed, to be exercised in PcoMed’s sole and absolute discretion at any time, convert to a non-exclusive arrang [...]
4. `C006:recursive:0012` score 0.6614 (no hit): PcoMed’s sole and exclusive remedy for Integra’s failure to satisfy the Minimum Payment for any Minimum Payment Period. Integra shall have no liability at any time to PcoMed for Integra’s failure to pay the Minimum Payment. 3. GRANT OF EXCLUSIVITY COMMERCIALIZATION 3.1. Grant of Exclusive Rights. Subject to the terms and conditions of this Agreement, PcoMed hereby grants to Integra and its Affilia [...]
5. `C006:recursive:0011` score 0.6584 (no hit): hundred (100) Non-Treated Integra Product are converted by PcoMed to Treated Integra Product or Partially Treated Integra Product. PcoMed and Integra will make commercially reasonable efforts to increase the *** Run capacity. Changes to the *** Run Fee based on increased capacity will be determined upon completion of the appropriate process validations. (b) For Regulatory Purposes. PcoMed will not [...]

## Q098 (paraphrase, answered)

**failure_category: ranking** - as R0: the paraphrase loses to the Production Orders chunk; 7.6(b) ranks 10 of 21

- Question: What becomes of open manufacturing orders if the supply deal ends?
- Gold answer: They are deemed cancelled by FUSION as of the termination date.
- Recall@5 within 0.00; best gold rank within 10, corpus >10; 21 chunks in C005
- Hittable by any chunk: C005:7.6(b) True

Gold C005:7.6(b) (135 chars):

> (b) all then active Production Orders shall be deemed to have been cancelled by FUSION as of the date of termination of this Agreement.

Top 5 within the contract:

1. `C005:recursive:0003` score 0.6138 (no hit): 3.2 Production Orders. From time to time during the Term set forth in Section 6 of this Supply Agreement, FUSION and CPDC will agree to binding Production Orders for Products, as follows: (a) Based on a template order form for such Production Orders provided by CPDC to FUSION, FUSION shall complete the Production Order in such form [***] no later than (a) the order cut-off period for the third-par [...]
2. `C005:recursive:0000` score 0.6097 (no hit): Exhibit 10.17 CERTAIN CONFIDENTIAL PORTIONS OF THIS EXHIBIT HAVE BEEN OMITTED AND REPLACED WITH “[***]”. SUCH IDENTIFIED INFORMATION HAS BEEN EXCLUDED FROM THIS EXHIBIT BECAUSE IT IS (I) NOT MATERIAL AND (II) WOULD LIKELY CAUSE COMPETITIVE HARM TO THE COMPANY IF DISCLOSED. SUPPLY AGREEMENT (“Supply Agreement”) effective as of the date of last signing (“Effective Date”) between Centre for Probe Dev [...]
3. `C005:recursive:0012` score 0.6045 (no hit): are not limited to, [***]. [***] Import Alert [***], the Parties shall amend this Supply Agreement to revise the [***] Territories. Negotiating in good faith, the Parties shall agree to a reasonable minimum percentages of Product supply to the each territory, including but not limited to [***] and such amendment shall be closed within [***] of CPDC notifying Fusion [***] Import Alert. 6.2 Term, Re [...]
4. `C005:recursive:0014` score 0.5987 (no hit): 8. Survival. Any provision of this Supply Agreement, which, by its terms, is intended to survive the termination or expiration of this Supply Agreement, shall survive such termination or expiration of this Agreement. 9. Assignment. This Agreement shall inure to the benefit of and be binding upon the successors and assigns of the Parties hereto; provided, however, that neither Party shall transfer  [...]
5. `C005:recursive:0020` score 0.5857 (no hit): (remainder of page intentionally left blank; signature page follows) IN WITNESS WHEREOF, the Parties hereto have each caused this Supply Agreement to be duly executed as of the Effective Date. Centre for Probe Development and | Fusion Pharmaceuticals Inc. Commercialization | 270 Longwood Road South McMaster University | Hamilton, Ontario Nuclear Research Building, A316 | Canada, L8P 0A6 1280 Main  [...]

## Q129 (numeric, answered)

**failure_category: metadata** - as R0: the contract name pulls the letterhead chunk to rank 1; 5(a) ranks 6 of 8

- Question: Within how many days of the invoice date are charges payable under the Medical Manager Midwest and MTS technical infrastructure maintenance agreement?
- Gold answer: Thirty (30) days after the date of the invoice.
- Recall@5 within 0.00; best gold rank within 6, corpus >10; 8 chunks in C008
- Hittable by any chunk: C008:5(a) True

Gold C008:5(a) (281 chars):

> (a) Charges will be invoiced and are payable within thirty (30) days after the date of the invoice. All charges are subject to change by MMMW for the forthcoming period capped at the CPI annually, on thirty days written notice. MMMW reserves the right to apply [*] finance charges.

Top 5 within the contract:

1. `C008:recursive:0000` score 0.7764 (no hit): EXHIBIT 10.17 [MEDICAL MANAGER LETTERHEAD] TECHNICAL INFRASTRUCTURE MAINTENANCE AGREEMENT Date: | March 1, 1998 Contract No.: | pr-4544 Between Client Name: | MEDICAL MANAGER MIDWEST, INC. 53702 Generations Drive South Bend, IN 46635 Principle Contact: | Tom Liddell And Customer Name: | MTS, INC. 9931 Corporate Service Drive Louisville, KY 40223 Principle Contact: | Gail Knopf ANNUAL FEE. | [ ] Te [...]
2. `C008:recursive:0001` score 0.6915 (no hit): actual date of receival of the renewal technical infrastructure maintenance agreement. Services provided between these two dates are billable. [*] Confidential portions omitted and filed separately with the Securities and Exchange Commission. 2 2. TERM (a) MMMW provided Customer with an all inclusive warranty for a period of 12 months commencing on the date of installation to include system purcha [...]
3. `C008:recursive:0007` score 0.6387 (no hit): interest or encumbrances upon the hardware exist, or will exist when the hardware is submitted to MMMW for services, or if any encumbrance does exist, that the holder thereof has consented to this agreement and the service. (g) This Agreement may not be changed, released or discharged except by a written agreement entered into by duly authorized representatives of the parties. MMMW and Customer ac [...]
4. `C008:recursive:0002` score 0.6368 (no hit): printer $[*], personal computer $[*]. Cluiterports $[*], muxes $[*], multiport boards $[*], power supplies $[*], and [*] printers $[*] are subject to availability. All other equipment is subject to availability. Phone calls to the MMMW Support Department or Technical Department related to Technical Issues are also charged against your Technical Support Retainer in 15 minute increments. Example: If [...]
5. `C008:recursive:0003` score 0.6032 (no hit): Warranty will be provided to Customer. Where applicable, Customer is to incur the cost for labor, travel time/expenses of MMMW personnel, swap equipment rental fees, and Phone Support from the MMMW Support Desk. 3. SERVICE (a) MMMW will provide on-call service for the Technical Infrastructure during the term of this Agreement from 7:00am to 5:00pm CST, with a guaranteed response time of 3 hours wi [...]

## Q139 (numeric, answered)

**failure_category: metadata** - as R0: the party names pull the parties-and-title chunk to rank 1; 14.8 ranks 6 of 10

- Question: How many new products per year must Organic Preparations supply to Agape under the ODM agreement?
- Gold answer: A minimum of four (4) new products per year, delivered as one new product each quarter.
- Recall@5 within 0.00; best gold rank within 6, corpus >10; 10 chunks in C004
- Hittable by any chunk: C004:14.8 True

Gold C004:14.8 (457 chars):

> 14.8 New Products Designed, Formulated and Supplied by the Manufacturer The Manufacturer agrees to maintain its focus on the design and formulation of new products and agrees to provide the Customer with one new product each quarter for a minimum of four (4) new products per year. The Manufacturer agrees to give the Customer exclusive rights to the marketing, promotion and sales of the new products should the Customer decide to take on the new products.

Top 5 within the contract:

1. `C004:recursive:0000` score 0.7321 (no hit): ODM - SUPPLY AGREEMENT BETWEEN: ORGANIC PREPARATIONS INC. 2nd Floor, Transpacific Haus Lini Highway, Port Vila. Vanuatu “the Manufacturer” -- AND -- AGAPE ATP INTERNATIONAL HOLDING LIMITED Unit 05, 4F, Energy Plaza No. 92, Granville Road Tsim Sha Tsui East Kowloon, Hong Kong “the Customer” ODM SUPPLY AGREEMENT THIS AGREEMENT is made on the 15th day of January 2018. BETWEEN: ORGANIC PREPARATIONS IN [...]
2. `C004:recursive:0008` score 0.5918 (no hit): The Manufacturer has appointed the Customer the copyright holder of both the English and the Chinese version of the book How to achieve Super Health beyond 2000 – Advanced Edition, authored by Frank D.P. Ellis and Dr. Michael Tait M.D. This appointment shall be deemed valid provided the Customer fulfils and maintains the criteria of this agreement. The Customer will provide the Manufacturer with p [...]
3. `C004:recursive:0001` score 0.5686 (no hit): document. The party responsible for documentation fees and costs will be the Customer. 2.2 Provision by the Customer The Customer agrees to supply to the Manufacturer at its own expense, within a reasonable period of time, all documentation and information as is reasonably required by or would be beneficial to the Manufacturer in the performance of its obligations under this agreement. 3. COVENANT [...]
4. `C004:recursive:0009` score 0.5425 (no hit): Witness Name Ku Suat Hong Address 17-1, 17-2, 17-3, 17-4, Wisma Laxton, Jalan Desa,Taman Desa, Off Jalan Klang Lama, 58100 Kuala Lumpur. SCHEDULE A – The Products at Commencement Product names: ATP 1S Survivor Select ATP 2 Energized Mineral Concentrate ATP 3 Ionized Cal-Mag ATP 4 Omega Blend ATP 5 BetaMaxx AGP 1 Iron YFA Young Formula ORYC Organic Soap SCHEDULE B – Minimum Annual Product Performan [...]
5. `C004:recursive:0006` score 0.5219 (no hit): 14.2 Entire Agreement This agreement contains the entire understanding of the parties with respect to the subject matter hereof and supersedes all prior agreements relating thereto, written or oral, between the parties. Amendments to this agreement must be in writing, signed by the duly authorized officers of the parties. The terms of any purchase order are expressly excluded 14.3 Conflicting Term [...]

## Q140 (numeric, answered)

**failure_category: metadata** - as R0: 'BNY Mellon agreement' pulls the title chunk to rank 1; 8(a) ranks beyond 10 of 26

- Question: What is the aggregate cap on the transfer agent's liability under the BNY Mellon agreement?
- Gold answer: An amount equal to twenty four (24) times the monthly administrative fee payable by Client as set forth in Exhibit B.
- Recall@5 within 0.00; best gold rank within >10, corpus >10; 26 chunks in C025
- Hittable by any chunk: C025:8(a) True

Gold C025:8(a) (734 chars):

> (a) In the absence of gross negligence, bad faith or willful misconduct on its part, Agent shall not be liable for any action taken, suffered or omitted by it or for any error of judgment made by it in the performance of its duties under this Agreement. In no event will Agent be liable for special, indirect, incidental, consequential or punitive losses or damages of any kind whatsoever (including but not limited to lost profits), even if Agent has been advised of the possibility of such losses or damages and regardless of the form of action. Any liability of Agent will be limited in the aggregate to an amount equal to twenty four (24) times the monthly administrative fee to be paid by Client as set forth in Exhibit B hereto.

Top 5 within the contract:

1. `C025:recursive:0000` score 0.7018 (no hit): Exhibit (k)(1) SERVICE AGREEMENT FOR TRANSFER AGENT SERVICES TO BLACKSTONE / GSO LONG-SHORT CREDIT INCOME FUND Rev. December 2009 THIS SERVICE AGREEMENT FOR TRANSFER AGENT SERVICES (this “Agreement”) between Blackstone / GSO Long-Short Credit Income Fund, a Delaware statutory trust (“Client”) and Mellon Investor Services LLC (operating with the service name BNY Mellon Shareowner Services), a New J [...]
2. `C025:recursive:0014` score 0.6177 (no hit): commercially reasonable steps to minimize service interruptions. [The remainder of this page has been intentionally left blank. Signature page follows.] IN WITNESS WHEREOF, the parties hereto have executed this Agreement by their duly authorized officers as of the day and year above written. BLACKSTONE/ GSO LONG-SHORT CREDIT INCOME FUND By: /s/ Marisa J. Beeney Name: Marisa J. Beeney Title: Author [...]
3. `C025:recursive:0002` score 0.6044 (no hit): bound, except where such contravention does or would not have a material adverse effect on the Fund’s ability to carry out its obligations hereunder. This Agreement has been duly authorized, executed and delivered by Client and is enforceable against Client in accordance with its terms, except as may be limited by bankruptcy, insolvency, moratorium, reorganization and other similar laws affecting  [...]
4. `C025:recursive:0011` score 0.5965 (no hit): changes, including, but not limited to, delays in delivering materials to Agent or changes in a mailing commencement date, may result in additional fees and/or expenses. 17. Notices. All notices, demands and other communications given pursuant to this Agreement shall be in writing, shall be deemed effective on the date of receipt, and may be sent by overnight delivery service, or by certified or r [...]
5. `C025:recursive:0003` score 0.5929 (no hit): similar laws affecting the enforcement of creditors’ rights generally. 6. Scope of Agency. (a) Agent shall act solely as agent for Client under this Agreement and owes no duties hereunder to any other person. Agent undertakes to perform the duties and only the duties that are specifically set forth in this Agreement, and no implied covenants or obligations shall be read into this Agreement against [...]
