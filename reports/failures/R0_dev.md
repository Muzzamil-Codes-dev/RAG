# Retrieval failures: R0_dev

Dataset gold, split dev, git 4216f1e, index parser-2.0.0-53e0822eb79d30d663b...

A failure is a scored unit with within-contract Recall@5 < 1. 21 of 81 scored units failed.

| failure_category | count |
|-|-|
| parsing | 0 |
| chunking | 4 |
| metadata | 6 |
| lexical | 5 |
| embedding | 2 |
| ranking | 4 |
| context | 0 |
| generation | 0 |
| label | 0 |

| question category | failures |
|-|-|
| clause_number | 2 |
| comparison | 4 |
| exact | 5 |
| multi_clause | 1 |
| negation | 1 |
| no_answer | 3 |
| numeric | 4 |
| paraphrase | 1 |

## Q002 (clause_number, answered)

**failure_category: lexical** - 'Certificate of Analysis' occurs only in the 141-char clause 1.6, which is a small part of its chunk; gold ranks 11 of 19

- Question: Which clause requires a Certificate of Analysis with each shipment of Ingredients?
- Gold answer: Clause 1.6.
- Recall@5 within 0.00; best gold rank within >10, corpus >10; 19 chunks in C003
- Hittable by any chunk: C003:1.6 True

Gold C003:1.6 (141 chars):

> 1.6 Supplier will provide a Certificate of Analysis (“COA”) completed in accordance with the Specifications with any shipment of Ingredients.

Top 5 within the contract:

1. `C003:fixed:0003` score 0.6519 (no hit): -coded pallet labels; Invoices, Purchase Orders and other business transactions, as may be advised by PNC, for each Ingredient shipment. Supplier will provide, itself or through a third-party provider, the information via Electronic Data Interface (“EDI”) if and as requested by PNC. The technical specifications for all required EDI transactions will be provided by PNC. 2 2 Quality and Food Safety  [...]
2. `C003:fixed:0004` score 0.6351 (no hit): required under the Food Safety Modernization Act 21 USC §301 et seq and shall submit a copy of such plan (and any changes thereto) to PNC upon PNC’s request. Supplier will conduct [***] third-party food safety/food defense audits (the “Audits”) in compliance with, and consistent with, relevant audit schemes approved by the Global Food Safety Initiatives, AIB International, Silliker, or GMA SAFE. S [...]
3. `C003:fixed:0005` score 0.6333 (no hit): Supplier’s facilities where the Ingredients are produced, stored, packaged or otherwise processed [***] unless food safety is at issue or PNC has a good faith reason to believe the Ingredients are being stored, packaged, or processed 3 in a way that is inconsistent with the Specifications, in which case an audit may be performed at any time during the Term. For routine visits and audits, PNC will  [...]
4. `C003:fixed:0000` score 0.5880 (no hit): EXHIBIT 10.18 CERTAIN CONFIDENTIAL INFORMATION CONTAINED IN THIS DOCUMENT, MARKED WITH “[***]”, HAS BEEN EXCLUDED BECAUSE IT IS NOT MATERIAL AND WOULD BE COMPETITIVELY HARMFUL IF PUBLICLY DISCLOSED. MASTER SUPPLY AGREEMENT THIS MASTER SUPPLY AGREEMENT (“Agreement”) is made as of 31 October 2019 (“Effective Date”) by and between Premier Nutrition Company, LLC, a Delaware limited liability company w [...]
5. `C003:fixed:0007` score 0.5863 (no hit): includes, without limitation, trade secrets, ideas, 4 processes, formulae (including formula and specifications for Ingredients and Finished Products), computer software (including source code), algorithms, data, data structures, know-how, copyrightable material, improvements, inventions (whether or not patentable), techniques, strategies, business and product development plans, timetables, foreca [...]

## Q003 (clause_number, answered)

**failure_category: chunking** - the 2.1 sentence on documentation fees straddles a chunk boundary; the rank-1 chunk holds 71% of the quote, and the chunk with all of 2.1 ranks 6

- Question: Which clause allocates product-registration documentation fees and costs to the Customer?
- Gold answer: Clause 2.1.
- Recall@5 within 0.00; best gold rank within 6, corpus >10; 10 chunks in C004
- Hittable by any chunk: C004:2.1 True

Gold C004:2.1 (391 chars):

> 2.1 Provision by the Manufacturer The Manufacturer agrees to supply to the Customer, within a reasonable period of time, all documentation and information relating to the Products and their Manufacture as is required for the registration of the Products in the Territories as listed in Schedule C of this document. The party responsible for documentation fees and costs will be the Customer.

Top 5 within the contract:

1. `C004:fixed:0001` score 0.6523 (no hit): for documentation fees and costs will be the Customer. 2.2 Provision by the Customer The Customer agrees to supply to the Manufacturer at its own expense, within a reasonable period of time, all documentation and information as is reasonably required by or would be beneficial to the Manufacturer in the performance of its obligations under this agreement. 3. COVENANTS BY THE MANUFACTURER 3.1 Compli [...]
2. `C004:fixed:0008` score 0.5749 (no hit): those products listed in schedule A of this agreement. 14.10 HOW TO ACHIEVE SUPER HEALTH BEYOND 2000 – ADVANCED EDITION BOOK The Manufacturer has appointed the Customer the copyright holder of both the English and the Chinese version of the book How to achieve Super Health beyond 2000 – Advanced Edition, authored by Frank D.P. Ellis and Dr. Michael Tait M.D. This appointment shall be deemed valid  [...]
3. `C004:fixed:0002` score 0.5642 (no hit): ums to this agreement. 3.6 Sale of Product The Manufacturer covenants not to sell any product listed in this agreement, or product name (as listed in schedule A of this agreement) to any other party without prior written consent of the Customer. 4. COVENANTS BY THE CUSTOMER 4.1 Compliance with Local Laws and Regulations The Customer covenants that it is and will remain for the term of this agreeme [...]
4. `C004:fixed:0005` score 0.5569 (no hit): to shall be settled by mutual consultation between the parties in good faith as promptly as possible but failing such amicable settlement, shall be decided by Arbitration by the Arbitration Committee of the International Chamber of Commerce located in Switzerland. 8.2 The language to be used in the Arbitration proceedings shall be English. 8.3 The award/decision of the Arbitration Committee shall  [...]
5. `C004:fixed:0003` score 0.5376 (no hit): ), or (ii) request a Return Material Authorization (“RMA”) number and within seven (7) days of receipt of the RMA number from the Manufacturer return such rejected Product to the Manufacturer. Products not rejected within the foregoing time periods shall be deemed accepted by the Customer. In the event that the Manufacturer determines that the returned Product is defective and properly rejected by [...]

## Q009:C025 (comparison, answered)

**failure_category: embedding** - the query is mostly contract IDs plus 'notice to prevent renewal'; the renewal-notice sentence in clause 2 ranks 19 of 26

- Question: Compare the notice to prevent renewal in C002 and C025. What does each require?
- Gold answer: C002 requires written notice of non-renewal at least three calendar months before the current Term expires. C025 requires written notice at least 60 days before the current or successive three-year term ends.
- Recall@5 within 0.00; best gold rank within >10, corpus >10; 26 chunks in C025
- Hittable by any chunk: C025:2 True

Gold C025:2 (674 chars):

> 2. Term of Agreement. Agent’s appointment hereunder shall commence on the next business day after the later of (i) the date hereof, or (ii) the date Agent has confirmed that Client’s records have been converted to Agent’s system (the “Effective Date”), and shall continue for three years thereafter (the “Initial Term”). Unless either party gives written notice of termination of this Agreement at least 60 days prior to the end of the Initial Term, or any successive three-year term, this Agreement shall automatically renew for successive additional three-year terms; provided, however, that this Agreement shall automatically terminate upon the dissolution of the client.

Top 5 within the contract:

1. `C025:fixed:0013` score 0.5365 (no hit): interpreted in such a manner as to be effective and valid under applicable law, but if any provision of this Agreement is found to violate a law, it will be severed from the rest of the Agreement and ignored. (g) Counterparts. This Agreement may be executed manually in any number of counterparts, each of which such counterparts, when so executed and delivered, shall be deemed an original, and all  [...]
2. `C025:fixed:0024` score 0.5081 (no hit): validly elected to, and is the Secretary or an Assistant Secretary of Client and that his signature on the certificate is genuine. 6. A shareholder list, preferably in machine readable format, certified as true and complete by the person preparing the list, for the issued and outstanding Shares, setting forth as to each holder, his/her name and address, tax identification number certified by the s [...]
3. `C025:fixed:0007` score 0.5036 (no hit): and (iii) if the termination occurs on or after the second anniversary of the Commencement Date, then the termination fee shall equal six (6) times the average monthly invoice charged to Client by Agent hereunder. For purposes of this paragraph, fees for non-recurring events shall be excluded when calculating the average monthly invoice charged to Client by Agent (d) Prior to termination of this A [...]
4. `C025:fixed:0009` score 0.5021 (no hit): of publicity concerning the existence of this Agreement or the Services to be provided hereunder without obtaining the prior written approval of the other party, which may be withheld in the other party’s sole discretion; provided that Agent may use Client’s name in its customer lists with the prior written approval of Client. 15. Lost Stockholders; In-Depth Stockholder Search. (a) Agent shall con [...]
5. `C025:fixed:0006` score 0.5019 (no hit): cy is commenced by or against Agent, Agent shall become insolvent or shall cease paying its obligations as they become due or makes any assignment for the benefit of its creditors. (b) Agent may suspend providing services hereunder or terminate this Agreement if (i) Client fails to pay amounts due hereunder or defaults on any of its material obligations hereunder and such failure or default remain [...]

## Q010:C004 (comparison, answered)

**failure_category: ranking** - the six-month termination notice sits under heading '1.3 Renewal'; 7.3 'Rights to termination' ranks first and gold ranks 9 of 10

- Question: How do C004 and C020 differ in the notice required to terminate at a party's option?
- Gold answer: C004 requires six months' notice; C020 requires 90 days' advance written notice.
- Recall@5 within 0.00; best gold rank within 9, corpus >10; 10 chunks in C004
- Hittable by any chunk: C004:1.3 True

Gold C004:1.3 (316 chars):

> 1.3 Renewal This agreement will be automatically renewed at the end of every ten (10) year term, with each subsequent term of renewal being for a ten (10) year term. A six (6) months notice must be given by either party of their intention to terminate relations due to any reason other than breach of this agreement.

Top 5 within the contract:

1. `C004:fixed:0004` score 0.5911 (no hit): ry of this period, the non-breaching party may execute any rights it may have both in law and under this agreement. 7.3 Rights to termination Without prejudice to any right or remedy both parties may have against each other for breach or non-performance of this Agreement each party shall have the right to summarily terminate this Agreement: (a) On the committing of a material breach of this agreem [...]
2. `C004:fixed:0006` score 0.5609 (no hit): one (1) day after the date of posting, and in all other cases deemed to occur on the same day. 14.2 Entire Agreement This agreement contains the entire understanding of the parties with respect to the subject matter hereof and supersedes all prior agreements relating thereto, written or oral, between the parties. Amendments to this agreement must be in writing, signed by the duly authorized office [...]
3. `C004:fixed:0007` score 0.5196 (no hit): 7 Force Majeure Neither party to this agreement is liable to the other for a breach of this agreement when the breach is as a result of the occurrence of one of the events below: (i) The outbreak of hostilities (whether or not accompanied by any formal declaration of war), riot, civil disturbance, or acts of terrorism; or (ii) The act of any government or competent authority (including the cancell [...]
4. `C004:fixed:0003` score 0.5157 (no hit): ), or (ii) request a Return Material Authorization (“RMA”) number and within seven (7) days of receipt of the RMA number from the Manufacturer return such rejected Product to the Manufacturer. Products not rejected within the foregoing time periods shall be deemed accepted by the Customer. In the event that the Manufacturer determines that the returned Product is defective and properly rejected by [...]
5. `C004:fixed:0001` score 0.5106 (no hit): for documentation fees and costs will be the Customer. 2.2 Provision by the Customer The Customer agrees to supply to the Manufacturer at its own expense, within a reasonable period of time, all documentation and information as is reasonably required by or would be beneficial to the Manufacturer in the performance of its obligations under this agreement. 3. COVENANTS BY THE MANUFACTURER 3.1 Compli [...]

## Q015:C006 (comparison, answered)

**failure_category: lexical** - the 123-char '12.3 Governing Law' clause is an exact heading match but a small part of a boilerplate chunk; gold ranks 12 of 37

- Question: Which governing law applies in C006 and C014?
- Gold answer: C006 is governed by New Jersey law; C014 is governed by California law.
- Recall@5 within 0.00; best gold rank within >10, corpus >10; 37 chunks in C006
- Hittable by any chunk: C006:12.3 True

Gold C006:12.3 (123 chars):

> 12.3. Governing Law. This Agreement shall be construed and enforced in accordance with the laws of the State of New Jersey.

Top 5 within the contract:

1. `C006:fixed:0033` score 0.5330 (no hit): for a particular period of time. 12.6. Severability. If any provision of this Agreement shall be found by a court of competent jurisdiction to be void, invalid or unenforceable, the provision shall be considered severed from this Agreement and shall not affect the validity or enforceability of the remainder of this Agreement. The parties shall make a good faith effort to replace any invalid or une [...]
2. `C006:fixed:0035` score 0.4749 (no hit): same or similar circumstances). 12.15. Independent Contractors. Each party shall act solely as an independent contractor, and nothing in this Agreement shall be construed to give either party the power or authority to act for, bind or commit the other party in any way. Nothing herein shall be construed to create the relationship of partnership, principal and agent or joint venture between the part [...]
3. `C006:fixed:0001` score 0.4736 (no hit): . For purposes of this Section 1.1, the term “control” (with a correlative meaning for “controlled by”) means the possession, directly or indirectly, of the power to direct or cause the direction of the management and policies of the subject corporation, person or entity, whether through the ownership of voting securities, by contract or otherwise. 1.2. “*** Run” means a single production run of P [...]
4. `C006:fixed:0034` score 0.4729 (no hit): rights under this Agreement without the prior written consent of the other party. Notwithstanding the foregoing, no such consent shall be required for either party to assign this Agreement (i) to an Affiliate provided the party to this Agreement continues to be liable for all obligations hereunder, or (ii) in connection with a merger or sale of all or substantially all of the assets of such party  [...]
5. `C006:fixed:0008` score 0.4716 (no hit): authority to approve the to importation, commercialization, transport, storage, marketing and sale of the Treated Integra Product or Partially Treated Integra Product in any country or jurisdiction outside of the United States. 1.26. “Sale” or “Sales” or “Sell” or “Sold” means the transfer or disposition by Integra or its Affiliates of a Treated Integra Product or a Partially Treated Integra Produ [...]

## Q015:C014 (comparison, answered)

**failure_category: embedding** - the California governing-law sentence opens the 2,779-char clause 13 GENERAL, whose chunk is dominated by other boilerplate; gold ranks 15 of 33

- Question: Which governing law applies in C006 and C014?
- Gold answer: C006 is governed by New Jersey law; C014 is governed by California law.
- Recall@5 within 0.00; best gold rank within >10, corpus >10; 33 chunks in C014
- Hittable by any chunk: C014:13 True

Gold C014:13 (2779 chars):

> 13. GENERAL This Agreement, and all matters arising out of or relating to this Agreement, shall be governed by the laws of the State of California. Any legal action or proceeding relating to this Agreement shall be instituted in a state or federal court in San Francisco or San Mateo County, California, and each party hereby submits to the personal jurisdiction of such courts. Except for actions for nonpayment of breach of E.piphany's proprietary rights in the Application, no action, regardless of form, arising out of this Agreement may be brought by either party more than two years after the cause of action has accrued. Neither party may 6 assign or otherwise transfer this Agreement to any person or entity without the other's written consent, such consent not to be unreasonably withheld or delayed; provided that the withholding of consent of assignment to a competitor of the other party shall be deemed reasonable. Any assignment in derogation of the foregoing shall be null and void. At E.piphany's written request, not more frequently than annually, HSNS shall furnish E.piphany with a signed certification verifying that the Application is being used pursuant to the provisions of thi [...]

Top 5 within the contract:

1. `C014:fixed:0010` score 0.4814 (no hit): ) which becomes necessary as a consequence of events beyond E.piphany's reasonable control. 6.4 OWNERSHIP OF DELIVERABLES. HSNS acknowledges and agrees that any and all Deliverables shall be and remain the property of E.piphany. E.piphany grants HSNS a non-exclusive, non-transferable, non-sublicensable license to use such Deliverables solely for is internal use consistent with the terms of this Ag [...]
2. `C014:fixed:0026` score 0.4714 (no hit): ---------- | ---------------------------------------- 4.0. ADDITIONAL FEES 4.1 INCREASES TO THE MINIMUM SELL THROUGH COMMITMENT. The Minimum Sell Through Commitment will increase in Years 2 and 3 of this Agreement as follows: YEAR 2 - Annual minimum payment ($250,000.00), plus a percentage increase in the annual minimum payment equal to 50% of the difference between the number of emails sent by HS [...]
3. `C014:fixed:0028` score 0.4571 (no hit): 1 $50,710.00 due and payable in four (4) equal installments of $12,677.50 as follows: Net thirty days from the Effective Date of this Agreement. October 1, 2000. 10 January 1, 2001. April 1, 2001 YEAR 2 $50,710.00 due and payable in four (4) equal quarterly installments of $12,677.50 on: July 1, 2001, October 1, 2001 January 1, 2002 and April 1, 2002. YEAR 3 $50,710.00 due and payable in four (4)  [...]
4. `C014:fixed:0003` score 0.4524 (no hit): cing Services. HSNS shall distribute to all HSNS sales offices marketing materials for the Application, which may be provided by E.piphany to HSNS or that may be created by HSNS, in which case they shall be subject to E.piphany approval, including any brochures describing the functional nature of the Application, its features, and advantages. 2.5. HSNS REPRESENTATIONS. HSNS shall make no represent [...]
5. `C014:fixed:0016` score 0.4521 (no hit): , agents or Contractors. THE PROVISIONS OF SECTION 10.1 ("E.PIPHANY INTELLECTUAL PROPERTY INDEMNITY") STATE THE ENTIRE LIABILITY AND OBLIGATION OF E.PIPHANY, AND THE EXCLUSIVE REMEDY OF HSNS, WITH RESPECT TO ANY ACTUAL OR ALLEGED INFRINGEMENT OF ANY PATENT, COPYRIGHT, TRADE SECRET, TRADEMARK OR OTHER INTELLECTUAL PROPERTY RIGHT BY THE APPLICATION OR ANY PART THEREOF. THIS LIMITATION OF LIABILITY A [...]

## Q024 (exact, answered)

**failure_category: lexical** - same clause as Q002: 'Certificate of Analysis' only in the 141-char clause 1.6; shipment and food-safety chunks outrank it; gold ranks 7 of 19

- Question: What certificate must Supplier provide with each shipment of Ingredients?
- Gold answer: A Certificate of Analysis completed in accordance with the Specifications.
- Recall@5 within 0.00; best gold rank within 7, corpus >10; 19 chunks in C003
- Hittable by any chunk: C003:1.6 True

Gold C003:1.6 (141 chars):

> 1.6 Supplier will provide a Certificate of Analysis (“COA”) completed in accordance with the Specifications with any shipment of Ingredients.

Top 5 within the contract:

1. `C003:fixed:0003` score 0.6952 (no hit): -coded pallet labels; Invoices, Purchase Orders and other business transactions, as may be advised by PNC, for each Ingredient shipment. Supplier will provide, itself or through a third-party provider, the information via Electronic Data Interface (“EDI”) if and as requested by PNC. The technical specifications for all required EDI transactions will be provided by PNC. 2 2 Quality and Food Safety  [...]
2. `C003:fixed:0005` score 0.6673 (no hit): Supplier’s facilities where the Ingredients are produced, stored, packaged or otherwise processed [***] unless food safety is at issue or PNC has a good faith reason to believe the Ingredients are being stored, packaged, or processed 3 in a way that is inconsistent with the Specifications, in which case an audit may be performed at any time during the Term. For routine visits and audits, PNC will  [...]
3. `C003:fixed:0004` score 0.6587 (no hit): required under the Food Safety Modernization Act 21 USC §301 et seq and shall submit a copy of such plan (and any changes thereto) to PNC upon PNC’s request. Supplier will conduct [***] third-party food safety/food defense audits (the “Audits”) in compliance with, and consistent with, relevant audit schemes approved by the Global Food Safety Initiatives, AIB International, Silliker, or GMA SAFE. S [...]
4. `C003:fixed:0017` score 0.6332 (no hit): paragraph; and (ii) all materials incorporated into its products comply with all applicable laws addressing slavery, human trafficking and other forms of forced labor. Supplier shall provide PNC with documentation establishing compliance with this paragraph upon [***] notice. 10 17.3 Child Labor. Supplier will not employ anyone under the legal working age defined by local law. Supplier will comply [...]
5. `C003:fixed:0000` score 0.6216 (no hit): EXHIBIT 10.18 CERTAIN CONFIDENTIAL INFORMATION CONTAINED IN THIS DOCUMENT, MARKED WITH “[***]”, HAS BEEN EXCLUDED BECAUSE IT IS NOT MATERIAL AND WOULD BE COMPETITIVELY HARMFUL IF PUBLICLY DISCLOSED. MASTER SUPPLY AGREEMENT THIS MASTER SUPPLY AGREEMENT (“Agreement”) is made as of 31 October 2019 (“Effective Date”) by and between Premier Nutrition Company, LLC, a Delaware limited liability company w [...]

## Q025 (exact, answered)

**failure_category: metadata** - 'the master supply agreement' in the query pulls the title chunk to rank 1; 12.1 Governing Law ranks 6

- Question: Which state’s law governs the master supply agreement?
- Gold answer: Delaware law, without regard to conflicts of law principles.
- Recall@5 within 0.00; best gold rank within 6, corpus >10; 19 chunks in C003
- Hittable by any chunk: C003:12.1 True

Gold C003:12.1 (124 chars):

> 12.1 This Agreement will be governed by the laws of the State of Delaware without regard to its conflicts of law principles.

Top 5 within the contract:

1. `C003:fixed:0000` score 0.6196 (no hit): EXHIBIT 10.18 CERTAIN CONFIDENTIAL INFORMATION CONTAINED IN THIS DOCUMENT, MARKED WITH “[***]”, HAS BEEN EXCLUDED BECAUSE IT IS NOT MATERIAL AND WOULD BE COMPETITIVELY HARMFUL IF PUBLICLY DISCLOSED. MASTER SUPPLY AGREEMENT THIS MASTER SUPPLY AGREEMENT (“Agreement”) is made as of 31 October 2019 (“Effective Date”) by and between Premier Nutrition Company, LLC, a Delaware limited liability company w [...]
2. `C003:fixed:0001` score 0.5963 (no hit): purchase order that specifies, at minimum, the item, quantities, price, delivery dates, and delivery and payment terms (each a “Purchase Order”). 1.3 PNC and Supplier may enter certain Master Purchase Commitments from time to time during the Term of this Master Supply Agreement. Such Master Purchase Commitments and any Purchase Orders issued against such Commitments shall be subject exclusively to [...]
3. `C003:fixed:0016` score 0.5668 (no hit): applicable laws, rules, and regulations in every country in which it does business. 15 California Transparency Act. PNC does not accept or support the use of illegal, abusive, or forced labor in our own facilities. Within its supply chain, Supplier will comply with all laws of the country they are doing business in and are subject to. 16 U.S. Government Affirmative Action Regulations. During the p [...]
4. `C003:fixed:0012` score 0.5256 (no hit): A.M. Best rating of “A” or better, of the following kinds and in the following amounts during the term of this Agreement: 7.5 7.5.1 Comprehensive General Liability (CGL) Insurance with limits of not less than [***] each occurrence and [***] in the aggregate, including Contractual, Completed-Operations and 7 Product-Liability Coverage’s with limits of not less than [***] for each occurrence, coveri [...]
5. `C003:fixed:0017` score 0.5223 (no hit): paragraph; and (ii) all materials incorporated into its products comply with all applicable laws addressing slavery, human trafficking and other forms of forced labor. Supplier shall provide PNC with documentation establishing compliance with this paragraph upon [***] notice. 10 17.3 Child Labor. Supplier will not employ anyone under the legal working age defined by local law. Supplier will comply [...]

## Q026 (exact, answered)

**failure_category: chunking** - same split as Q003: the rank-1 chunk holds 71% of the documentation-fees quote; the chunk with all of 2.1 ranks 6

- Question: Who pays the documentation fees and costs for product registration?
- Gold answer: The Customer.
- Recall@5 within 0.00; best gold rank within 6, corpus >10; 10 chunks in C004
- Hittable by any chunk: C004:2.1 True

Gold C004:2.1 (391 chars):

> 2.1 Provision by the Manufacturer The Manufacturer agrees to supply to the Customer, within a reasonable period of time, all documentation and information relating to the Products and their Manufacture as is required for the registration of the Products in the Territories as listed in Schedule C of this document. The party responsible for documentation fees and costs will be the Customer.

Top 5 within the contract:

1. `C004:fixed:0001` score 0.6626 (no hit): for documentation fees and costs will be the Customer. 2.2 Provision by the Customer The Customer agrees to supply to the Manufacturer at its own expense, within a reasonable period of time, all documentation and information as is reasonably required by or would be beneficial to the Manufacturer in the performance of its obligations under this agreement. 3. COVENANTS BY THE MANUFACTURER 3.1 Compli [...]
2. `C004:fixed:0008` score 0.5731 (no hit): those products listed in schedule A of this agreement. 14.10 HOW TO ACHIEVE SUPER HEALTH BEYOND 2000 – ADVANCED EDITION BOOK The Manufacturer has appointed the Customer the copyright holder of both the English and the Chinese version of the book How to achieve Super Health beyond 2000 – Advanced Edition, authored by Frank D.P. Ellis and Dr. Michael Tait M.D. This appointment shall be deemed valid  [...]
3. `C004:fixed:0003` score 0.5460 (no hit): ), or (ii) request a Return Material Authorization (“RMA”) number and within seven (7) days of receipt of the RMA number from the Manufacturer return such rejected Product to the Manufacturer. Products not rejected within the foregoing time periods shall be deemed accepted by the Customer. In the event that the Manufacturer determines that the returned Product is defective and properly rejected by [...]
4. `C004:fixed:0002` score 0.5441 (no hit): ums to this agreement. 3.6 Sale of Product The Manufacturer covenants not to sell any product listed in this agreement, or product name (as listed in schedule A of this agreement) to any other party without prior written consent of the Customer. 4. COVENANTS BY THE CUSTOMER 4.1 Compliance with Local Laws and Regulations The Customer covenants that it is and will remain for the term of this agreeme [...]
5. `C004:fixed:0005` score 0.5434 (no hit): to shall be settled by mutual consultation between the parties in good faith as promptly as possible but failing such amicable settlement, shall be decided by Arbitration by the Arbitration Committee of the International Chamber of Commerce located in Switzerland. 8.2 The language to be used in the Arbitration proceedings shall be English. 8.3 The award/decision of the Arbitration Committee shall  [...]

## Q029 (exact, answered)

**failure_category: ranking** - the US-dollar payment sentence is buried in the 1,510-char reporting clause 6.1; an 'exchange or collection charges' chunk ranks first; gold ranks 9 of 37

- Question: In which currency must payments under the agreement be made?
- Gold answer: United States dollars.
- Recall@5 within 0.00; best gold rank within 9, corpus >10; 37 chunks in C006
- Hittable by any chunk: C006:6.1 True

Gold C006:6.1 (1510 chars):

> 6.1. Payment Terms and Reports. Payments due under Section 2.2 shall be payable to PcoMed by Integra on a quarterly basis within 45 days following the end of each calendar quarter. Each such payment shall be accompanied by a statement setting forth in reasonable detail (i) the number and type of Treated Integra Product and Partially Treated Integra Product sold and the Net Sales applicable thereto, (ii) a breakdown of all the components of Net Sales for the determination of payments due under Sections 2.2 (the numbers may be and type of products may be stated in the aggregate and not by customer and are not required to be detailed by geographic area unless Fee rates are different in different geographic areas). Treated Integra Product and/or Partially Treated Integra Product shall be considered as being sold for the purpose of the calculation of payments due under Sections 2.2 when the payments for the Treated Integra Product and/or Partially Treated Integra Product are received by Integra or its Affiliates from a Third Party. All payments to be made under this Agreement shall be paid in United States dollars. Net Sales of Treated Integra Product and/or Partially Treated Integra Pr [...]

Top 5 within the contract:

1. `C006:fixed:0021` score 0.5822 (no hit): /or Partially Treated Integra Product (other than taxes imposed on the income or revenues of PcoMed). All amounts due hereunder shall be without deduction of exchange, collection or other charges, provided that if Integra is required to withhold and pay on behalf of PcoMed any income or other similar tax with respect to the amounts payable under this Agreement, Integra shall deduct such tax paymen [...]
2. `C006:fixed:0013` score 0.5784 (no hit): Payments due under Section 2.4 for any Minimum Payment Period or (ii) fails to make the payments described in Sections 2.1, 2.2, or 2.3 when due, or otherwise defaults under any provision of this Agreement, the exclusive Rights granted to Integra under Section 3.1 shall, at the option of PcoMed, to be exercised in PcoMed’s sole and absolute discretion at any time, convert to a non-exclusive arrang [...]
3. `C006:fixed:0008` score 0.5767 (no hit): authority to approve the to importation, commercialization, transport, storage, marketing and sale of the Treated Integra Product or Partially Treated Integra Product in any country or jurisdiction outside of the United States. 1.26. “Sale” or “Sales” or “Sell” or “Sold” means the transfer or disposition by Integra or its Affiliates of a Treated Integra Product or a Partially Treated Integra Produ [...]
4. `C006:fixed:0005` score 0.5744 (no hit): principles of operations, schematics, programmers’ guides, and other documentation, data, programs and information and works of authorship, whether or not patentable, copyrightable or susceptible to any other form of legal protection. 1.15. “Minimum Payment” means the amounts set forth on Attachment B as payable by Integra to PcoMed in each Minimum Payment Period. 1.16. “Minimum Payment Period” ha [...]
5. `C006:fixed:0010` score 0.5716 (no hit): Sold by Integra or its Affiliates. The Fee rate payable shall be determined based on whether this Agreement is exclusive or non-exclusive at the time of Integra’s Sale of Partially Treated Integra Product, not at the time of PcoMed’s production of the Partially Treated Integra Product. (c) Fee Adjustment. The Fees may be subject to reduction according to the provisions of Sections 8.5 and 10.1. If [...]

## Q034 (exact, answered)

**failure_category: chunking** - the amendment quote straddles a chunk boundary; the rank-3 chunk holds only its tail ('and executed by both Parties'); the full quote's chunk ranks 6

- Question: What form must an amendment or modification take to be valid?
- Gold answer: Unless otherwise expressly provided, it must be in writing and executed by both parties.
- Recall@5 within 0.00; best gold rank within 6, corpus >10; 27 chunks in C013
- Hittable by any chunk: C013:10.3 True

Gold C013:10.3 (470 chars):

> 10.3 Entire Agreement; Amendments. This Agreement (including the exhibits, any written schedules, supplements or amendments) constitutes the entire agreement between the Parties, and shall supersede any prior oral or written agreements between the Parties, relating to the subject matter hereof. Except as otherwise expressly provided in this Agreement, any amendment, modification or change to this Agreement will be void unless in writing and executed by both Parties.

Top 5 within the contract:

1. `C013:fixed:0009` score 0.5438 (no hit): nification pursuant to this Article 5 (each, an “Indemnity Claim”): (i) If an Indemnified Party determines that it is entitled to indemnification under this Section 5, such Indemnified Party shall promptly notify the Indemnifying Party in writing of the Loss specifying (to the extent that such information is available) the following: the factual basis for the Indemnity Claim and the amount of the  [...]
2. `C013:fixed:0012` score 0.5382 (no hit): applicable rules of professional conduct or by mutually acceptable confidentiality agreements. The provisions of this Section 7.1 shall not apply to information within any one of the following categories or any combination thereof: (1) information that was in the public domain prior to the receiving Party’s receipt or that subsequently becomes part of the public domain by publication or otherwise, [...]
3. `C013:fixed:0016` score 0.5167 (no hit): and executed by both Parties. 10.4 Non-Waiver. No failure or delay by either Party in exercising any right, power, privilege, or remedy hereunder will operate as a waiver thereof. No waiver by either Party of a breach of any term or provision contained herein shall be effective unless signed and in writing and signed by the waiving party. No consent by either Party to, or waiver of, a breach by ei [...]
4. `C013:fixed:0010` score 0.5045 (no hit): right to participate in the defense of such Loss using counsel of its choice, at its expense. No settlement that would impose any costs or expense upon the Indemnified Party shall be made without such Party’s prior written consent. (c) Any dispute as to whether or not the Indemnified Party’s right to indemnification applies, and the amount of the Indemnity Claim (as it may have been compromised or [...]
5. `C013:fixed:0003` score 0.5026 (no hit): immediately thereafter in writing specifying the nature of the emergency and the Non-Covered Services provided. (c) Service Provider shall perform any Non-Covered Services only to the extent Service Provider is capable of, and licensed to, provide such Non- Covered Services and in accordance with the provisions of this Agreement. 1.5 Permits. Service Provider shall identify, procure, obtain, maint [...]

## Q042 (multi_clause, answered)

**failure_category: ranking** - two-part question: 7.1 (annual amount) ranks 1, but 7.2.3 (excluded infrastructure costs) ranks 7 of 16

- Question: What annual service amount was specified for 2009, and which infrastructure costs are excluded from it?
- Gold answer: EUR 200,000 excluding taxes; the costs of communication lines, network infrastructure, local servers and micro computing material (PCs and printers) are the Customer's responsibility and excluded.
- Recall@5 within 0.50; best gold rank within 1, corpus >10; 16 chunks in C016
- Hittable by any chunk: C016:7.1 True, C016:7.2.3 True

Gold C016:7.1 (655 chars):

> 7.1. TOTAL ANNUAL AMOUNT The total annual amount to be paid, excluding taxes, for the year 2009, for the total provision of the services described in Article 2 of this Agreement, as well as the supervision of these (establishment of measurements and supervision meetings) will be: TWO HUNDRED THOUSAND EUROS (200,000 €) 7.1.1. This amount has been fixed for the two factories of Silicon Smelters: Polokwane and Rand Carbide, being the annual amount per factory A HUNDRED THOUSAND EUROS (100,000 €). 7.1.2. If one of the factories closes down, the total amount due will be reduced pro rata for the rest of the annual period for the factory’s annual amount.

Gold C016:7.2.3 (249 chars):

> 7.2.3. The costs of the communication lines, the network infrastructure, the local servers, the micro computing material (PC and printers) are the Customer’s responsibility and it is not included in the total annual amount defined in this Agreement.

Top 5 within the contract:

1. `C016:fixed:0006` score 0.5192 (C016:7.1): most appropriate in order to reach the service level convened in this Agreement. This equipment, and its further updates, should it arise, will be shown to the Customer and agreed upon prior to purchase and installation and refusal by the customer will only be valid upon presentation of a justification to EIT. EIT is responsible for the maintenance of its own IT environment, as well as of its main [...]
2. `C016:fixed:0001` score 0.5179 (no hit): . In consideration of the payments to be made and services to be performed hereunder, the parties agree as follows: 2. PURPOSE OF AGREEMENT 2.1. The Agreement documents: 2.1.1. The services EIT renders to the Customer’s users on all the company’s levels; 2.1.2. The clauses made regarding services and products between the Customer and EIT. 2.1.3. The terms and conditions under which the Customer ag [...]
3. `C016:fixed:0005` score 0.5123 (no hit): provision of the mentioned services. 4. PROJECTS 4.1. Apart from these services, EIT must provide other supplementary services, not considered in the present Agreement. These services include the study, development and implementation of new applications, changing to new platforms, as well as any other service that the Customer may need in the field of IT services. 4.2. The terms and conditions of  [...]
4. `C016:fixed:0004` score 0.4942 (no hit): 9. Guarantee a high service level (reasonable response time and correct progress of transactions). With regard to the electronic mail service, EIT will be able, after contacting with the Customer, to restrict the type and size of exchanged files. It is noted that the customer currently do not make use of this service but has the option to use it at no additional cost 3.3.10. Assure the security of [...]
5. `C016:fixed:0008` score 0.4763 (no hit): 7.3.5. R is the new payment, and 7.3.6. S is the last Spanish CPI published on the revision date. 7.3.7. As a result, once the first year, since the date the Agreement was executed, has passed, and on this same date on the following years, the annual price will be modified in proportion with the growth of the Spanish CPI. 7.3.8. In case that the National Statistics Institute of Spain does not publ [...]

## Q053 (negation, answered)

**failure_category: metadata** - 'master supply agreement between PNC and Fonterra' pulls the title chunk to rank 1 (score 0.737); 1.8 nonexclusive ranks 6

- Question: Does the master supply agreement establish an exclusive supply relationship between PNC and Fonterra?
- Gold answer: No. The agreement expressly states that it is nonexclusive.
- Recall@5 within 0.00; best gold rank within 6, corpus 7; 19 chunks in C003
- Hittable by any chunk: C003:1.8 True

Gold C003:1.8 (349 chars):

> 1.8 This Agreement is nonexclusive and sets forth the terms and conditions under which the Parties will supply and purchase Ingredients from the other Party. Nothing herein is intended to, nor does, guarantee that either Party will supply or purchase any specific, item, in any specific quantity, or conclude any business transaction with the other.

Top 5 within the contract:

1. `C003:fixed:0000` score 0.7369 (no hit): EXHIBIT 10.18 CERTAIN CONFIDENTIAL INFORMATION CONTAINED IN THIS DOCUMENT, MARKED WITH “[***]”, HAS BEEN EXCLUDED BECAUSE IT IS NOT MATERIAL AND WOULD BE COMPETITIVELY HARMFUL IF PUBLICLY DISCLOSED. MASTER SUPPLY AGREEMENT THIS MASTER SUPPLY AGREEMENT (“Agreement”) is made as of 31 October 2019 (“Effective Date”) by and between Premier Nutrition Company, LLC, a Delaware limited liability company w [...]
2. `C003:fixed:0001` score 0.6712 (no hit): purchase order that specifies, at minimum, the item, quantities, price, delivery dates, and delivery and payment terms (each a “Purchase Order”). 1.3 PNC and Supplier may enter certain Master Purchase Commitments from time to time during the Term of this Master Supply Agreement. Such Master Purchase Commitments and any Purchase Orders issued against such Commitments shall be subject exclusively to [...]
3. `C003:fixed:0018` score 0.6199 (no hit): or in equity, or under any other agreement. No delay or omission by either Party in the exercise of any right or remedy arising under this Agreement will impair any such right or remedy or the right of such Party to resort thereto at a later date or be construed to be a waiver of any default under this Agreement. The indemnities, representations and warranties of each Party will survive terminatio [...]
4. `C003:fixed:0006` score 0.5797 (no hit): possible. If correction of the deficiency cannot be affected within [***] of such notice, then Supplier shall promptly notify PNC with its plan to correct the deficiency including an estimated schedule. If the deficiency cannot be corrected within [***], unless otherwise agreed, then PNC shall have the right to terminate any Purchase Orders then outstanding, along with any Master Purchase Commitme [...]
5. `C003:fixed:0015` score 0.5794 (no hit): delayed its performance and will state, to the best of its knowledge, the revised date for performance. If a Force Majeure Event persists for longer than [***], the Party not directly affected by the Force Majeure Event may terminate this Agreement with regard to any relevant Master Purchase Commitments or Purchase Orders. 10.3 Should Supplier be unable to comply with its obligations under this Ag [...]

## Q063 (no_answer, redacted)

**failure_category: lexical** - 'Datec Contact Details [*****]' is a 29-char line inside the cover-page notice; only the exact phrase identifies it; gold ranks 13 of 42

- Question: What phone number is listed in the Datec contact details?
- Gold answer: The Datec contact details are redacted ([*****]).
- Recall@5 within 0.00; best gold rank within >10, corpus >10; 42 chunks in C019
- Hittable by any chunk: C019:p0001 True

Gold C019:p0001 (573 chars):

> Exhibit 10.21 Confidential treatment has been requested for portions of this exhibit. The copy filed herewith omits the information subject to the confidentiality request. Omissions are designated as [*****]. A complete version of this exhibit has been filed separately with the Securities and Exchange Commission. Bank of South Pacific Ltd Network Management Outsourcing Agreement Datec Contact Details [*****] [*****] [*****] [*****] [*****] [*****] [*****] [*****] [*****] [*****] Bank Of South Pacific Ltd Document outline prepared by Des Kearse: Datec PNG Ltd May 2004

Top 5 within the contract:

1. `C019:fixed:0005` score 0.6199 (no hit): ) Help Desk will be provided Monday to Friday outside of normal business hours. The Datec (PNG) LTD Deliverables 2.1 General Statements Datec will: (a) provide operational support services for designated Equipment and Networks; (b) perform moves, adds and changes (MACs) for data services; (c) provide pricing and perform MACs for data services; (d) take over where agreed and/or manage existing thir [...]
2. `C019:fixed:0006` score 0.5521 (no hit): change overtime. Whenever required to install a new Site on the Network, Datec will conduct a physical survey of that Site to determine Site features, implementation readiness, and specific installation needs for required standards. Site Survey information will be recorded in a database in the network management system. Site Survey information will include definitions and clarification of: (a) cur [...]
3. `C019:fixed:0020` score 0.5476 (no hit): errors with areas providing the source data 4.1.3 manage reporting platform 4.2 Types Of Reports Datec will make available to the BSP 4.2.1 the reports identified in this document and the Service Level Agreement 4.2.2 the reports and documents which were provided by the BSP prior to the Commencement Date 4.2.3 each month such reports as are necessary to ensure and validate the Supplier’s performan [...]
4. `C019:fixed:0010` score 0.5439 (no hit): problematic software or data distribution. Datec will fallback to previous (original) release of the affected software. 2.9.9 de-install software, as directed by the BSP, and remove it and any associated documentation to an area designated by the BSP; and 2.9.10provide verification of each completed software distribution, installation or de-installation, and update the asset management and softwar [...]
5. `C019:fixed:0009` score 0.5378 (no hit): Services Datec will provide in accordance with BSP requirements Internet Services and follow on support as currently provided to the BSP under Datec’s customer ISP services policy. 2.7 Management Tools Datec will: 2.7.1 Install, configure and test the selected management tools used to support problem management (e.g. to generate automatic alerts for critical outages) 2.7.2 Install, configure and t [...]

## Q067 (no_answer, redacted)

**failure_category: lexical** - the 237-char 'CPDC MAXIMUM LIABILITY' heading is an exact match, but its chunk is dominated by indemnity text; gold ranks 14 of 21

- Question: What is the maximum liability cap for CPDC to FUSION under the supply agreement?
- Gold answer: The liability cap is redacted ([***]) in clause 11.2.
- Recall@5 within 0.00; best gold rank within >10, corpus >10; 21 chunks in C005
- Hittable by any chunk: C005:11.2 True

Gold C005:11.2 (237 chars):

> 11.2 CPDC MAXIMUM LIABILITY. NOTWITHSTANDING ANY OTHER TERM HEREIN, OR ANY TERM OF THE MASTER SERVICES AGREEMENT. CPDC’S MAXIMUM LIABILITY TO FUSION UNDER THIS SUPPLY AGREEMENT FOR ANY REASON WHATSOEVER, INCLUDING, WILL NOT EXCEED [***].

Top 5 within the contract:

1. `C005:fixed:0007` score 0.6928 (no hit): and all facility or other licenses, permits, registrations, and any regulatory approvals necessary to manufacture, handle, store, label, package and prepare under cGMP conditions Products for shipment, and the packaging, supply and export of Product to FUSION or its designees in accordance with the terms and conditions of this Agreement for the Clinical Phase. This includes, but is not limited to, [...]
2. `C005:fixed:0005` score 0.6923 (no hit): of delivery. If CPDC is unable to fulfill the Production Order or any portion thereof within [***] of the planned delivery, then either: (a) CPDC will [***]; or (b) CPDC will [***]. 3.5 Pricing and Payment Terms. Schedule 1 of this Supply Agreement details the pricing and payment terms for the Product. For supply of Product, CPDC shall invoice FUSION [***]. CPDC shall send such invoices to: Addres [...]
3. `C005:fixed:0015` score 0.6920 (no hit): FUSION’S Affiliates and sublicensees), to the extent such Losses arise out of (a) failure of the Product delivered under this Agreement to conform to the Specifications; (b) CPDC’s breach of this Agreement, including without limitation any failure of its representations and warranties set forth in Section 5.1 or 5.2 to have been accurate when made or any breach of the covenants set forth in this A [...]
4. `C005:fixed:0014` score 0.6900 (no hit): Agreement sections 3 and 4 respectively, unless, other work orders under the MSA are still valid. 7.7 Prior Obligations. Except as otherwise set forth in this Section 7, termination of this Supply Agreement for any reason shall not release either Party from any obligation theretofore accrued. 8. Survival. Any provision of this Supply Agreement, which, by its terms, is intended to survive the termi [...]
5. `C005:fixed:0012` score 0.6891 (no hit): Parties shall [***]. Negotiating in good faith, the Parties shall agree to a reasonable minimum percentage of Product supply to [***] Import Alert. In addition, the parties will negotiate the different aspects of the territories and related terms which may include, but are not limited to, [***]. [***] Import Alert [***], the Parties shall amend this Supply Agreement to revise the [***] Territories [...]

## Q073 (no_answer, redacted)

**failure_category: chunking** - 2.1(a) First Payment sits at the tail of a definitions-heavy chunk (rank 18 of 37); the next chunk, starting at 2.1(b), ranks 2

- Question: What dollar amount must Integra pay PcoMed as the first milestone payment upon full execution of the agreement?
- Gold answer: The first payment amount is redacted ($***) in clause 2.1(a).
- Recall@5 within 0.00; best gold rank within >10, corpus >10; 37 chunks in C006
- Hittable by any chunk: C006:2.1(a) True

Gold C006:2.1(a) (105 chars):

> (a) First Payment. Integra shall pay PcoMed $*** ( *** US dollars) upon full execution of this Agreement.

Top 5 within the contract:

1. `C006:fixed:0036` score 0.6912 (no hit): day after Minimum Payment Period 5. “Minimum Payment Period 7” means the one-year period commencing on the first day after Minimum Payment Period 6. ATTACHMENT C NOTICE OF INITIAL ACCEPTANCE OF FIRST PRODUCT ORDER This Notice references the Agreement executed effective as of , 2013, by and between Integra LifeSciences Corporation (“Integra”) and PcoMed, LLC (“PcoMed”) (“Agreement”). In accordance  [...]
2. `C006:fixed:0009` score 0.6843 (no hit): ** US dollars) within 30 days after Notice of Initial Acceptance of First Product Order. Integra shall place the First Product Order within sixty (60) days of the Effective Date of this Agreement. 2.2. Fees. (a) Treated Integra Products. Subject to Section 2.2(c), for so long as the Agreement has not been converted to a non-exclusive arrangement under the provisions of Section 3.2, Integra shall p [...]
3. `C006:fixed:0010` score 0.6773 (no hit): Sold by Integra or its Affiliates. The Fee rate payable shall be determined based on whether this Agreement is exclusive or non-exclusive at the time of Integra’s Sale of Partially Treated Integra Product, not at the time of PcoMed’s production of the Partially Treated Integra Product. (c) Fee Adjustment. The Fees may be subject to reduction according to the provisions of Sections 8.5 and 10.1. If [...]
4. `C006:fixed:0013` score 0.6658 (no hit): Payments due under Section 2.4 for any Minimum Payment Period or (ii) fails to make the payments described in Sections 2.1, 2.2, or 2.3 when due, or otherwise defaults under any provision of this Agreement, the exclusive Rights granted to Integra under Section 3.1 shall, at the option of PcoMed, to be exercised in PcoMed’s sole and absolute discretion at any time, convert to a non-exclusive arrang [...]
5. `C006:fixed:0021` score 0.6646 (no hit): /or Partially Treated Integra Product (other than taxes imposed on the income or revenues of PcoMed). All amounts due hereunder shall be without deduction of exchange, collection or other charges, provided that if Integra is required to withhold and pay on behalf of PcoMed any income or other similar tax with respect to the amounts payable under this Agreement, Integra shall deduct such tax paymen [...]

## Q098 (paraphrase, answered)

**failure_category: ranking** - the paraphrase ('open manufacturing orders', 'deal ends') loses to the 7.7 and Production Order chunks; 7.6(b) ranks 8 of 21

- Question: What becomes of open manufacturing orders if the supply deal ends?
- Gold answer: They are deemed cancelled by FUSION as of the termination date.
- Recall@5 within 0.00; best gold rank within 8, corpus >10; 21 chunks in C005
- Hittable by any chunk: C005:7.6(b) True

Gold C005:7.6(b) (135 chars):

> (b) all then active Production Orders shall be deemed to have been cancelled by FUSION as of the date of termination of this Agreement.

Top 5 within the contract:

1. `C005:fixed:0014` score 0.6258 (no hit): Agreement sections 3 and 4 respectively, unless, other work orders under the MSA are still valid. 7.7 Prior Obligations. Except as otherwise set forth in this Section 7, termination of this Supply Agreement for any reason shall not release either Party from any obligation theretofore accrued. 8. Survival. Any provision of this Supply Agreement, which, by its terms, is intended to survive the termi [...]
2. `C005:fixed:0003` score 0.6199 (no hit): . From time to time during the Term set forth in Section 6 of this Supply Agreement, FUSION and CPDC will agree to binding Production Orders for Products, as follows: (a) Based on a template order form for such Production Orders provided by CPDC to FUSION, FUSION shall complete the Production Order in such form [***] no later than (a) the order cut-off period for the third-party isotope providers  [...]
3. `C005:fixed:0000` score 0.6097 (no hit): Exhibit 10.17 CERTAIN CONFIDENTIAL PORTIONS OF THIS EXHIBIT HAVE BEEN OMITTED AND REPLACED WITH “[***]”. SUCH IDENTIFIED INFORMATION HAS BEEN EXCLUDED FROM THIS EXHIBIT BECAUSE IT IS (I) NOT MATERIAL AND (II) WOULD LIKELY CAUSE COMPETITIVE HARM TO THE COMPANY IF DISCLOSED. SUPPLY AGREEMENT (“Supply Agreement”) effective as of the date of last signing (“Effective Date”) between Centre for Probe Dev [...]
4. `C005:fixed:0012` score 0.5987 (no hit): Parties shall [***]. Negotiating in good faith, the Parties shall agree to a reasonable minimum percentage of Product supply to [***] Import Alert. In addition, the parties will negotiate the different aspects of the territories and related terms which may include, but are not limited to, [***]. [***] Import Alert [***], the Parties shall amend this Supply Agreement to revise the [***] Territories [...]
5. `C005:fixed:0020` score 0.5766 (no hit): . This Agreement may be executed in any number of counterparts, and/or by facsimile or e-mail transmission of standard PDF files, each of which shall constitute an original and all of which, taken together, shall constitute one and the same instrument. (remainder of page intentionally left blank; signature page follows) IN WITNESS WHEREOF, the Parties hereto have each caused this Supply Agreement  [...]

## Q127 (numeric, answered)

**failure_category: metadata** - 'Premier Nutrition and Fonterra master supply agreement' pulls the title chunk to rank 1; 6.1 term and renewal ranks 6

- Question: How far in advance must a party give notice of non-renewal under the Premier Nutrition and Fonterra master supply agreement?
- Gold answer: No less than 12 months prior to the expiration of the then-current term.
- Recall@5 within 0.00; best gold rank within 6, corpus >10; 19 chunks in C003
- Hittable by any chunk: C003:6.1 True

Gold C003:6.1 (369 chars):

> 6.1 This Agreement will commence on the Effective Date and continue for an Initial Term of five (5) years, and will automatically renew for additional periods of five (5) years unless one Party notifies the other of its intention not to renew, no less than 12 months prior to the expiration of the then-current term, unless terminated as permitted under this Agreement.

Top 5 within the contract:

1. `C003:fixed:0000` score 0.7266 (no hit): EXHIBIT 10.18 CERTAIN CONFIDENTIAL INFORMATION CONTAINED IN THIS DOCUMENT, MARKED WITH “[***]”, HAS BEEN EXCLUDED BECAUSE IT IS NOT MATERIAL AND WOULD BE COMPETITIVELY HARMFUL IF PUBLICLY DISCLOSED. MASTER SUPPLY AGREEMENT THIS MASTER SUPPLY AGREEMENT (“Agreement”) is made as of 31 October 2019 (“Effective Date”) by and between Premier Nutrition Company, LLC, a Delaware limited liability company w [...]
2. `C003:fixed:0018` score 0.7027 (no hit): or in equity, or under any other agreement. No delay or omission by either Party in the exercise of any right or remedy arising under this Agreement will impair any such right or remedy or the right of such Party to resort thereto at a later date or be construed to be a waiver of any default under this Agreement. The indemnities, representations and warranties of each Party will survive terminatio [...]
3. `C003:fixed:0006` score 0.6412 (no hit): possible. If correction of the deficiency cannot be affected within [***] of such notice, then Supplier shall promptly notify PNC with its plan to correct the deficiency including an estimated schedule. If the deficiency cannot be corrected within [***], unless otherwise agreed, then PNC shall have the right to terminate any Purchase Orders then outstanding, along with any Master Purchase Commitme [...]
4. `C003:fixed:0015` score 0.6329 (no hit): delayed its performance and will state, to the best of its knowledge, the revised date for performance. If a Force Majeure Event persists for longer than [***], the Party not directly affected by the Force Majeure Event may terminate this Agreement with regard to any relevant Master Purchase Commitments or Purchase Orders. 10.3 Should Supplier be unable to comply with its obligations under this Ag [...]
5. `C003:fixed:0002` score 0.6152 (no hit): **] from receipt of the Change Notification, Supplier will either: (1) accept the Specification change at the current price and terms; or (2) submit to PNC a proposal (“Proposal”) setting forth the conditions of acceptance that may include a change in price and/or other terms, including documentation to support same. Within [***] the Parties will discuss the Proposal in good faith and exercise the [...]

## Q129 (numeric, answered)

**failure_category: metadata** - 'Medical Manager Midwest and MTS technical infrastructure maintenance agreement' pulls the letterhead chunk to rank 1; 5(a) ranks 7 of 8

- Question: Within how many days of the invoice date are charges payable under the Medical Manager Midwest and MTS technical infrastructure maintenance agreement?
- Gold answer: Thirty (30) days after the date of the invoice.
- Recall@5 within 0.00; best gold rank within 7, corpus >10; 8 chunks in C008
- Hittable by any chunk: C008:5(a) True

Gold C008:5(a) (281 chars):

> (a) Charges will be invoiced and are payable within thirty (30) days after the date of the invoice. All charges are subject to change by MMMW for the forthcoming period capped at the CPI annually, on thirty days written notice. MMMW reserves the right to apply [*] finance charges.

Top 5 within the contract:

1. `C008:fixed:0000` score 0.7764 (no hit): EXHIBIT 10.17 [MEDICAL MANAGER LETTERHEAD] TECHNICAL INFRASTRUCTURE MAINTENANCE AGREEMENT Date: | March 1, 1998 Contract No.: | pr-4544 Between Client Name: | MEDICAL MANAGER MIDWEST, INC. 53702 Generations Drive South Bend, IN 46635 Principle Contact: | Tom Liddell And Customer Name: | MTS, INC. 9931 Corporate Service Drive Louisville, KY 40223 Principle Contact: | Gail Knopf ANNUAL FEE. | [ ] Te [...]
2. `C008:fixed:0001` score 0.6949 (no hit): actual date of receival of the renewal technical infrastructure maintenance agreement. Services provided between these two dates are billable. [*] Confidential portions omitted and filed separately with the Securities and Exchange Commission. 2 2. TERM (a) MMMW provided Customer with an all inclusive warranty for a period of 12 months commencing on the date of installation to include system purcha [...]
3. `C008:fixed:0007` score 0.6476 (no hit): the hardware is submitted to MMMW for services, or if any encumbrance does exist, that the holder thereof has consented to this agreement and the service. (g) This Agreement may not be changed, released or discharged except by a written agreement entered into by duly authorized representatives of the parties. MMMW and Customer accept and agree to the terms and conditions of this Agreement. MTS, IN [...]
4. `C008:fixed:0002` score 0.6314 (no hit): ] printer $[*], personal computer $[*]. Cluiterports $[*], muxes $[*], multiport boards $[*], power supplies $[*], and [*] printers $[*] are subject to availability. All other equipment is subject to availability. Phone calls to the MMMW Support Department or Technical Department related to Technical Issues are also charged against your Technical Support Retainer in 15 minute increments. Example:  [...]
5. `C008:fixed:0006` score 0.6016 (no hit): Agreement for any cause and regardless of the form of action, whether in contract or tort, including negligence and strict liability, shall be the remedies set forth in Section 8, provided that if MMMW fails after repeated attempts to perform those remedies, MMMW's entire liability shall be the Customer's actual, direct damages such as would be provided in a court of law, not to exceed the charge  [...]

## Q139 (numeric, answered)

**failure_category: metadata** - 'Organic Preparations ... Agape ... ODM agreement' pulls the parties-and-title chunk to rank 1; 14.8 ranks 8 of 10

- Question: How many new products per year must Organic Preparations supply to Agape under the ODM agreement?
- Gold answer: A minimum of four (4) new products per year, delivered as one new product each quarter.
- Recall@5 within 0.00; best gold rank within 8, corpus >10; 10 chunks in C004
- Hittable by any chunk: C004:14.8 True

Gold C004:14.8 (457 chars):

> 14.8 New Products Designed, Formulated and Supplied by the Manufacturer The Manufacturer agrees to maintain its focus on the design and formulation of new products and agrees to provide the Customer with one new product each quarter for a minimum of four (4) new products per year. The Manufacturer agrees to give the Customer exclusive rights to the marketing, promotion and sales of the new products should the Customer decide to take on the new products.

Top 5 within the contract:

1. `C004:fixed:0000` score 0.7295 (no hit): ODM - SUPPLY AGREEMENT BETWEEN: ORGANIC PREPARATIONS INC. 2nd Floor, Transpacific Haus Lini Highway, Port Vila. Vanuatu “the Manufacturer” -- AND -- AGAPE ATP INTERNATIONAL HOLDING LIMITED Unit 05, 4F, Energy Plaza No. 92, Granville Road Tsim Sha Tsui East Kowloon, Hong Kong “the Customer” ODM SUPPLY AGREEMENT THIS AGREEMENT is made on the 15th day of January 2018. BETWEEN: ORGANIC PREPARATIONS IN [...]
2. `C004:fixed:0008` score 0.5984 (no hit): those products listed in schedule A of this agreement. 14.10 HOW TO ACHIEVE SUPER HEALTH BEYOND 2000 – ADVANCED EDITION BOOK The Manufacturer has appointed the Customer the copyright holder of both the English and the Chinese version of the book How to achieve Super Health beyond 2000 – Advanced Edition, authored by Frank D.P. Ellis and Dr. Michael Tait M.D. This appointment shall be deemed valid  [...]
3. `C004:fixed:0001` score 0.5556 (no hit): for documentation fees and costs will be the Customer. 2.2 Provision by the Customer The Customer agrees to supply to the Manufacturer at its own expense, within a reasonable period of time, all documentation and information as is reasonably required by or would be beneficial to the Manufacturer in the performance of its obligations under this agreement. 3. COVENANTS BY THE MANUFACTURER 3.1 Compli [...]
4. `C004:fixed:0009` score 0.5541 (no hit): ___________ Date 31 JANAURY, 2018 Witness Name Ku Suat Hong Address 17-1, 17-2, 17-3, 17-4, Wisma Laxton, Jalan Desa,Taman Desa, Off Jalan Klang Lama, 58100 Kuala Lumpur. SCHEDULE A – The Products at Commencement Product names: ATP 1S Survivor Select ATP 2 Energized Mineral Concentrate ATP 3 Ionized Cal-Mag ATP 4 Omega Blend ATP 5 BetaMaxx AGP 1 Iron YFA Young Formula ORYC Organic Soap SCHEDULE B  [...]
5. `C004:fixed:0006` score 0.5257 (no hit): one (1) day after the date of posting, and in all other cases deemed to occur on the same day. 14.2 Entire Agreement This agreement contains the entire understanding of the parties with respect to the subject matter hereof and supersedes all prior agreements relating thereto, written or oral, between the parties. Amendments to this agreement must be in writing, signed by the duly authorized office [...]

## Q140 (numeric, answered)

**failure_category: metadata** - 'transfer agent ... BNY Mellon agreement' pulls the title chunk to rank 1; the cap is the last sentence of the long exculpation clause 8(a), which ranks 15 of 26

- Question: What is the aggregate cap on the transfer agent's liability under the BNY Mellon agreement?
- Gold answer: An amount equal to twenty four (24) times the monthly administrative fee payable by Client as set forth in Exhibit B.
- Recall@5 within 0.00; best gold rank within >10, corpus >10; 26 chunks in C025
- Hittable by any chunk: C025:8(a) True

Gold C025:8(a) (734 chars):

> (a) In the absence of gross negligence, bad faith or willful misconduct on its part, Agent shall not be liable for any action taken, suffered or omitted by it or for any error of judgment made by it in the performance of its duties under this Agreement. In no event will Agent be liable for special, indirect, incidental, consequential or punitive losses or damages of any kind whatsoever (including but not limited to lost profits), even if Agent has been advised of the possibility of such losses or damages and regardless of the form of action. Any liability of Agent will be limited in the aggregate to an amount equal to twenty four (24) times the monthly administrative fee to be paid by Client as set forth in Exhibit B hereto.

Top 5 within the contract:

1. `C025:fixed:0000` score 0.7012 (no hit): Exhibit (k)(1) SERVICE AGREEMENT FOR TRANSFER AGENT SERVICES TO BLACKSTONE / GSO LONG-SHORT CREDIT INCOME FUND Rev. December 2009 THIS SERVICE AGREEMENT FOR TRANSFER AGENT SERVICES (this “Agreement”) between Blackstone / GSO Long-Short Credit Income Fund, a Delaware statutory trust (“Client”) and Mellon Investor Services LLC (operating with the service name BNY Mellon Shareowner Services), a New J [...]
2. `C025:fixed:0002` score 0.6206 (no hit): Fund’s ability to carry out its obligations hereunder. This Agreement has been duly authorized, executed and delivered by Client and is enforceable against Client in accordance with its terms, except as may be limited by bankruptcy, insolvency, moratorium, reorganization and other similar laws affecting the enforcement of creditors’ rights generally; and (h) Client agrees to provide to Agent the d [...]
3. `C025:fixed:0011` score 0.5862 (no hit): postage rates that may not reflect all available or utilized postal discounts, such as presort or NCOA discounts. Client shall, at least one business day prior to mail date, provide immediately available funds sufficient to cover all postage due on such mailing. Any material shareholder mailing schedule changes, including, but not limited to, delays in delivering materials to Agent or changes in a [...]
4. `C025:fixed:0003` score 0.5847 (no hit): a) Agent shall act solely as agent for Client under this Agreement and owes no duties hereunder to any other person. Agent undertakes to perform the duties and only the duties that are specifically set forth in this Agreement, and no implied covenants or obligations shall be read into this Agreement against Agent. (b) Agent may rely upon, and shall be protected in acting or refraining from acting  [...]
5. `C025:fixed:0014` score 0.5804 (no hit): or through third parties contingency facilities and procedures reasonably designed to provide for periodic back-up of the computer files and data with respect to the Client and emergency use of electronic data processing equipment to provide services under this Agreement. In the event of equipment failure, work stoppage, governmental action, communication disruption or other impossibility of perfo [...]
