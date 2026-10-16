# Retrieval failures: R2_dev

Dataset gold, split dev, git 26c36bc, index parser-2.0.0-b3581e586c2af8468a9...

A failure is a scored unit with within-contract Recall@5 < 1. 9 of 81 scored units failed.

| failure_category | count |
|-|-|
| parsing | 0 |
| chunking | 0 |
| metadata | 2 |
| lexical | 0 |
| embedding | 4 |
| ranking | 3 |
| context | 0 |
| generation | 0 |
| label | 0 |

| question category | failures |
|-|-|
| comparison | 3 |
| negation | 1 |
| numeric | 1 |
| paraphrase | 4 |

## Q009:C025 (comparison, answered)

**failure_category: embedding** - the query is mostly contract IDs plus 'notice to prevent renewal'; BM25 matches 'notice' terms in the shareholder-list unit; clause 2 ranks beyond 10 of 58

- Question: Compare the notice to prevent renewal in C002 and C025. What does each require?
- Gold answer: C002 requires written notice of non-renewal at least three calendar months before the current Term expires. C025 requires written notice at least 60 days before the current or successive three-year term ends.
- Recall@5 within 0.00; best gold rank within >10, corpus >10; 58 chunks in C025
- Hittable by any chunk: C025:2 True

Gold C025:2 (674 chars):

> 2. Term of Agreement. Agent’s appointment hereunder shall commence on the next business day after the later of (i) the date hereof, or (ii) the date Agent has confirmed that Client’s records have been converted to Agent’s system (the “Effective Date”), and shall continue for three years thereafter (the “Initial Term”). Unless either party gives written notice of termination of this Agreement at least 60 days prior to the end of the Initial Term, or any successive three-year term, this Agreement shall automatically renew for successive additional three-year terms; provided, however, that this Agreement shall automatically terminate upon the dissolution of the client.

Top 5 within the contract:

1. `C025:clause:0055` score 5.1277 (no hit): 6. A shareholder list, preferably in machine readable format, certified as true and complete by the person preparing the list, for the issued and outstanding Shares, setting forth as to each holder, his/her name and address, tax identification number certified by the shareholder pursuant to requirements of the Internal Revenue Code and applicable regulations, the number of Shares held, the Share c [...]
2. `C025:clause:0053` score 5.0608 (no hit): 2. A copy of the resolutions adopted by the Board of Directors of Client appointing or authorizing the appointment of Agent as Transfer Agent and/or Registrar and Dividend Disbursing Agent, as the case may be, duly certified by the Secretary or Assistant Secretary of Client under the corporate seal. 3. A copy of the Certificate of Incorporation of Client, and all amendments thereto, certified by t [...]
3. `C025:clause:0056` score 4.5537 (no hit): 7. Opinion of counsel for Client, addressed to Agent, to the effect that: a) the Shares issued and outstanding on the date hereof have been duly authorized, validly issued and are fully paid and are non-assessable; b) the Shares issued and outstanding on the date hereof have been duly registered under the Securities Act of 1933, as amended, and such registration has become effective, or are exempt [...]
4. `C025:clause:0057` score 4.3173 (no hit): 9. A completed Form W-8 or W-9, as applicable. Client further agrees to deliver an opinion of counsel as provided in this Exhibit C, Section 7(a) and (b) upon any future original issuance of Shares for which Agent will act as transfer agent hereunder. NOTIFICATION OF CHANGES Client shall promptly notify Agent of the following: 1. Any change in the name of Client, amendment of its certificate of in [...]
5. `C025:clause:0004` score 4.2927 (no hit): (c) the Shares issued and outstanding will be duly registered under the Securities Act of 1933, as amended (the “Securities Act”), and such registration will have become effective, or are exempt from such registration; and will be duly registered under the Securities Exchange Act of 1934, as amended (the “Exchange Act”), or are exempt from such registration;

## Q014:C017 (comparison, answered)

**failure_category: ranking** - new under R2: 'liability limit measured' shares only common words with 13.4; the Processing Time unit ranks 1 and 13.4 ranks 7 of 112

- Question: How is the liability limit measured in C014 versus C017?
- Gold answer: C014 caps only E.piphany's liability, at the total payments made by HSNS under the Initial Term; C017 caps only M&I's total liability, at payments made to M&I by Customer in the three months before the event.
- Recall@5 within 0.00; best gold rank within 7, corpus >10; 112 chunks in C017
- Hittable by any chunk: C017:13.4 True

Gold C017:13.4 (592 chars):

> 13.4 Limitation of Liability. Notwithstanding any provision in this Agreement, M&I's total liability under this Agreement shall not exceed payments made to M&I by Customer under this Agreement during the three (3) months prior to the event. No lawsuit or other action may be brought by either party hereto, or on any claim or controversy based upon or arising in any way out of this Agreement be brought, after one (1) year from the date on which the cause of action arose; provided, however, the foregoing limitation shall not apply to the collection of any amounts due under this Agreement.

Top 5 within the contract:

1. `C017:clause:0054` score 7.2703 (no hit): C. Processing Time. M&I will process transactions in an average of 2.5 seconds for teller transactions (not to exceed six (6) seconds for five percent (5%) of all transactions per month) and in an average of three point five (3.5) seconds (not to exceed seven (7) seconds for five percent (5%) of all transactions per month) for bank operations CRT transactions as measured over a calendar month, fro [...]
2. `C017:clause:0029` score 6.9634 (no hit): F. Credit Limits. 1. Customer may from time to time establish one or more credit limits applicable to ACH Entries involving a particular depositor or all depositors of Customer. Such credit limits may be established by written notice from Customer and shall be implemented by M&I as soon as reasonably practicable. 2. In the event that an ACH Entry exceeds a credit limit established pursuant to this [...]
3. `C017:clause:0050` score 5.1806 (no hit): B. On-line Availability. M&I will ensure that its on-line computing facilities are available for the processing of Customer's on-line transactions at a minimum of ninety-seven point five percent (97.5%) of the time, as prescribed by Customer, measured over a calendar month at the point of departure from M&I's communications controller. The time prescribed by Customer for each banking day for which [...]
4. `C017:clause:0090` score 4.9094 (no hit): 21.9 IRS Filing. Customer represents it has complied with all laws, regulations, procedures, and requirements in attempting to secure correct tax identification numbers (TINs) for Customer's payees and customers and agrees to attest to this compliance by an affidavit provided annually. Customer authorizes M&I to act as Customer's agent and sign on Customer's behalf the Affidavit required by the In [...]
5. `C017:clause:0027` score 4.7174 (no hit): D. M&I PC ACH Services. Customer may provide its business depositors with access to M&I's ACH Services as provided in M&I's PC ACH User Manual (the "PC ACH Service"). Customer shall be responsible for informing M&I prior to permitting a new depositor to begin using the PC ACH Service. Customer also shall inform M&I whether any credit limit shall apply to the ACH Entries of a depositor utilizing th [...]

## Q015:C014 (comparison, answered)

**failure_category: embedding** - 'governing law' does not occur in C014 (it says 'governed by the laws of'); without stemming, the Limitation of Liability unit ranks first and clause 13 ranks beyond 10 of 62

- Question: Which governing law applies in C006 and C014?
- Gold answer: C006 is governed by New Jersey law; C014 is governed by California law.
- Recall@5 within 0.00; best gold rank within >10, corpus >10; 62 chunks in C014
- Hittable by any chunk: C014:13 True

Gold C014:13 (2779 chars):

> 13. GENERAL This Agreement, and all matters arising out of or relating to this Agreement, shall be governed by the laws of the State of California. Any legal action or proceeding relating to this Agreement shall be instituted in a state or federal court in San Francisco or San Mateo County, California, and each party hereby submits to the personal jurisdiction of such courts. Except for actions for nonpayment of breach of E.piphany's proprietary rights in the Application, no action, regardless of form, arising out of this Agreement may be brought by either party more than two years after the cause of action has accrued. Neither party may 6 assign or otherwise transfer this Agreement to any person or entity without the other's written consent, such consent not to be unreasonably withheld or delayed; provided that the withholding of consent of assignment to a competitor of the other party shall be deemed reasonable. Any assignment in derogation of the foregoing shall be null and void. At E.piphany's written request, not more frequently than annually, HSNS shall furnish E.piphany with a signed certification verifying that the Application is being used pursuant to the provisions of thi [...]

Top 5 within the contract:

1. `C014:clause:0037` score 4.6012 (no hit): 11. LIMITATION OF LIABILITY. IN NO EVENT SHALL EITHER PARTY BE LIABLE FOR ANY INDIRECT, INCIDENTAL, SPECIAL OR CONSEQUENTIAL DAMAGES, OR DAMAGES FOR LOSS OF PROFITS, REVENUE, DATA OR USE, INCURRED BY THE OTHER PARTY OR ANY THIRD PARTY, WHETHER IN AN ACTION IN CONTRACT OR TORT, EVEN IF SUCH PARTY HAS BEEN ADVISED OF THE POSSIBILITY OF SUCH DAMAGES. IN NO EVENT SHALL E.PIPHANY'S LIABILITY HEREUNDER  [...]
2. `C014:clause:0011` score 4.1400 (no hit): 2.9. SUPPORT TO CUSTOMERS. HSNS shall be the Outsourcing Customer interface and shall provide all direct communications and services to and from HSNS's Customers with respect to all support, maintenance and warranty services. E.piphany shall have no obligation to provide support, maintenance or warranty services to Outsourcing Customers. 2.10. TRAINING. HSNS shall take the training classes describ [...]
3. `C014:clause:0036` score 3.9584 (no hit): 10.3 LIMITATION ON INDEMNITY. Notwithstanding the provisions of Section 10.1 ("E.piphany Intellectual Property Indemnity"), E.piphany assumes no liability for infringement claims arising from (i) the combination of the Application with products not provided by E.piphany, (ii) any modification to the Application unless such modification was made by E.piphany. Either party shall be solely responsibl [...]
4. `C014:clause:0014` score 3.6588 (no hit): 4.2 EXCLUSIVE REMEDIES. For any breach of the warranties contained in Section 4.1, HSNS's sole and exclusive remedy, and E.piphany's entire liability, shall be: (i) in the case of a nonconforming Application, to correct the nonconforming Application, provided that HSNS notifies E.piphany of the nonconformity within the warranty period and HSNS has installed all Updates and, if E.piphany is unable  [...]
5. `C014:clause:0028` score 3.1193 (no hit): 7. TRAINING SERVICES 7.1 TRAINING SERVICES. In consideration for payment of the fees and charges set forth in Exhibit A, E.piphany shall provide Training Services as set forth in Exhibit C. The training sessions will take place at E.piphany's facilities and E.piphany will supply all necessary equipment. HSNS shall be responsible for all travel and lodging expenses associated with attending the tra [...]

## Q053 (negation, answered)

**failure_category: metadata** - 'master supply agreement', 'PNC' and 'Fonterra' are exact terms of the title and preamble unit, which ranks 1; 1.8 nonexclusive ranks 10

- Question: Does the master supply agreement establish an exclusive supply relationship between PNC and Fonterra?
- Gold answer: No. The agreement expressly states that it is nonexclusive.
- Recall@5 within 0.00; best gold rank within 10, corpus >10; 47 chunks in C003
- Hittable by any chunk: C003:1.8 True

Gold C003:1.8 (349 chars):

> 1.8 This Agreement is nonexclusive and sets forth the terms and conditions under which the Parties will supply and purchase Ingredients from the other Party. Nothing herein is intended to, nor does, guarantee that either Party will supply or purchase any specific, item, in any specific quantity, or conclude any business transaction with the other.

Top 5 within the contract:

1. `C003:clause:0001` score 30.0036 (no hit): MASTER SUPPLY AGREEMENT THIS MASTER SUPPLY AGREEMENT (“Agreement”) is made as of 31 October 2019 (“Effective Date”) by and between Premier Nutrition Company, LLC, a Delaware limited liability company with its headquarters located at 1222 67th Street, Suite 210, Emeryville, CA 94608 (“Buyer” or “PNC”), and Fonterra (USA) Inc., a California corporation with its principal place of business located at [...]
2. `C003:clause:0004` score 24.3348 (no hit): 1.3 PNC and Supplier may enter certain Master Purchase Commitments from time to time during the Term of this Master Supply Agreement. Such Master Purchase Commitments and any Purchase Orders issued against such Commitments shall be subject exclusively to the terms and conditions of this Agreement. In the event the terms of any Master Purchase Commitment conflicts with the terms of this Agreement,  [...]
3. `C003:clause:0017` score 23.1062 (no hit): 3 Business Continuity/Continuous Supply Assurances. Supplier will develop and maintain a business continuity plan that identifies critical pathways and potential crisis situations that could interrupt the supply of Ingredients to PNC and establish contingency plans for dealing with each crisis situation. Upon PNC’s written request, Supplier will submit the business continuity plan to PNC for PNC’s [...]
4. `C003:clause:0002` score 21.4350 (no hit): 1.1 Supplier will provide such materials to PNC or its Third Party Manufacturers (“TPMs”) as are specified in any Master Purchase Commitment or any other purchase orders that the Parties may execute from time to time during the term of this Agreement (“Ingredients”). Ingredients will be produced at Supplier’s facilities listed in a Master Purchase Commitment, or any other of Supplier’s facilities  [...]
5. `C003:clause:0008` score 19.3366 (no hit): 1.9 Supplier Performance metrics will be identified and tracked periodically through Supplier Performance Review meetings no more frequently than each calendar quarter during the Term. [***] Metric targets will be established by PNC and agreed by Fonterra and updated as needed. The ultimate goal is zero defects for quality and administrative compliance issues.

## Q098 (paraphrase, answered)

**failure_category: ranking** - paraphrase vocabulary gap ('open manufacturing orders', 'deal ends' vs 'active Production Orders', 'termination'); a Change Order unit ranks 1 and 7.6(b) ranks 7 of 61

- Question: What becomes of open manufacturing orders if the supply deal ends?
- Gold answer: They are deemed cancelled by FUSION as of the termination date.
- Recall@5 within 0.00; best gold rank within 7, corpus >10; 61 chunks in C005
- Hittable by any chunk: C005:7.6(b) True

Gold C005:7.6(b) (135 chars):

> (b) all then active Production Orders shall be deemed to have been cancelled by FUSION as of the date of termination of this Agreement.

Top 5 within the contract:

1. `C005:clause:0013` score 10.6935 (no hit): (c) FUSION shall be entitled to make changes to Production Orders (a ‘Change Order”) to alter the quantity of Units packaged or distributed up to [***] prior to the Date of Manufacturing by providing CPDC with written notice [***]. CPDC will respond, by email, the acceptance or rejection of each Change Order within [***] of receipt of such change (an “Accepted Change Order” or “Rejected Change Ord [...]
2. `C005:clause:0014` score 10.4953 (no hit): (d) Cancelation of a Production Orders: (i) [***] (ii) All cancellations of Production Orders shall be provided to CPDC by FUSION in writing [***]. (e) [***].
3. `C005:clause:0016` score 10.1717 (no hit): 3.4 Inability to Supply. In the event that it becomes apparent to CPDC at any time that it will be unable to fulfill any Production Order, then CPDC shall immediately notify FUSION in writing of CPDC’s inability to meet such requirements for Product, along with a specific indication of the amount of such shortfall in manufacture of Product and anticipated timing of delivery. If CPDC is unable to f [...]
4. `C005:clause:0010` score 9.0472 (no hit): 3. Manufacture and Supply of Products 3.1 Scope and Object; Engagement. This Supply Agreement governs Clinical Phase supply for the Products in connection with Clinical Trials sponsored by FUSION, and in accordance with the responsibilities and obligations attributed to each of the Parties as set out in this Supply Agreement. Accordingly, FUSION hereby engages CPDC, and CPDC hereby accepts such en [...]
5. `C005:clause:0012` score 8.8489 (no hit): (b) CPDC will respond, by email, the acceptance or rejection of each duly completed Production Order within [***] of receipt of such Production Order (an ‘Accepted Production Order” or “Rejected Production Order,” respectively). If there is no response to a Production Order within such timeline, it shall be considered an Accepted Production Order. In the case of a Rejected Production Order, [***].

## Q102 (paraphrase, answered)

**failure_category: embedding** - new under R2: paraphrase with no shared content words ('deadline lands on a weekend or holiday' vs 'last day of a time period is not a business day'); clause 20 ranks beyond 10 of 61

- Question: If a deadline lands on a weekend or holiday, when does it actually run out?
- Gold answer: The period ends on the next business day.
- Recall@5 within 0.00; best gold rank within >10, corpus >10; 61 chunks in C005
- Hittable by any chunk: C005:20 True

Gold C005:20 (564 chars):

> 20. Calculation of Time Periods. Where a time period is expressed to begin or end at, on or with a specified day, or to continue to or until a specified day, the time period includes that day. Where a time period is expressed to begin after or to be from a specified day, the time period does not include that day. Where anything is to be done within a time period expressed after, from or before a specified day, the time period does not include that day. If the last day of a time period is not a business day, the time period shall end on the next business day.

Top 5 within the contract:

1. `C005:clause:0050` score 3.8838 (no hit): 16. Notices. Any notice or other communication required or permitted to be given hereunder shall be in writing and shall be delivered in person, transmitted by facsimile, e-mail or similar means of recorded electronic communication or sent by registered mail, charges prepaid, addressed to the addresses set out on the signature page hereof. Any such notice or other communication shall be deemed to  [...]
2. `C005:clause:0045` score 3.5862 (no hit): 11. LIMITATIONS OF LIABILITY. 11.1 GENERAL. EXCEPT FOR DAMAGES FOR WHICH A PARTY IS RESPONSIBLE PURSUANT TO ITS INDEMNIFICATION OBLIGATIONS SET FORTH IN SECTION 10 ABOVE, EACH PARTY SPECIFICALLY DISCLAIMS ALL LIABILITY FOR AND SHALL IN NO EVENT BE LIABLE FOR ANY INCIDENTAL, SPECIAL, INDIRECT OR CONSEQUENTIAL DAMAGES, EXPENSES, LOST PROFITS, LOST SAVINGS, INTERRUPTIONS OF BUSINESS OR OTHER DAMAGES  [...]
3. `C005:clause:0056` score 3.3089 (no hit): 22. Further Assurances. Each of the Parties hereto shall, at all times and from time to time hereafter, execute, acknowledge, and deliver such other instruments and shall take such other action as may be necessary to carry out their respective obligations under this Agreement.
4. `C005:clause:0032` score 2.8543 (no hit): 5.3 No Implied or Other Warranties. CPDC is manufacturing Batches to meet Specifications and is supplying Products to FUSION’S designees. Except as expressly set out in this Supply Agreement, CPDC and FUSION hereby disclaim all other warranties or conditions, whether express or implied, statutory or otherwise including, but not limited to, any implied warranties or conditions of merchantability or [...]
5. `C005:clause:0031` score 2.8156 (no hit): 5.2 CPDC Limited Product Warranty. CPDC hereby provides a limited product warranty, and accordingly does warrant for each Batch, that the Product shipped will (i) conform with the Specifications, (ii) be manufactured, tested, processed, packed and prepared for shipment in accordance with cGMPs, and (iii) be free from defects in material and workmanship for the period from the date of manufacture t [...]

## Q106 (paraphrase, answered)

**failure_category: ranking** - new under R2: paraphrase ('ends the licence on notice', 'written confirmation') vs 'terminates ... certify'; the Grant of License unit ranks 1 and 17(b) ranks 6 of 26

- Question: If Sparkling ends the licence on notice, what written confirmation about the software does it owe Garman, and how soon?
- Gold answer: Within thirty calendar days of termination, Sparkling must certify that it has destroyed or returned to Garman all Software, Documentation and Codes.
- Recall@5 within 0.00; best gold rank within 6, corpus 6; 26 chunks in C010
- Hittable by any chunk: C010:17(b) True

Gold C010:17(b) (442 chars):

> (b) Sparkling may terminate this Agreement at any time upon ninety (90) calendar days written notice to Garman. If Sparkling terminates this Agreement pursuant to this Section 17(b), Sparkling shall cease using the Software at the end of the ninety (90) day notice period, and shall certify to Garman within thirty (30) calendar days of termination that Sparkling has destroyed or has returned to Garman all Software, Documentation and Codes.

Top 5 within the contract:

1. `C010:clause:0002` score 26.4406 (no hit): 2. GRANT OF LICENSE Garman hereby grants to Sparkling, for the use of Sparkling and affiliated companies of Sparkling operating at Authorized Locations, a non-transferable and non-exclusive licence to use: (i) the Software, safely in executable object code format, at each AS400 at each of the Authorized Locations; and (ii) the Documentation. Sparkling's right, if any, to use the Software and Docum [...]
2. `C010:clause:0006` score 24.8375 (no hit): 6. ACCEPTANCE TESTING AT EACH AUTHORIZED LOCATION (a) For each new Authorized Location, upon written notice by Garman of the completion of the installation of the Software as contracted for in Section 4 including training provided for in Section 5, Sparkling shall operate and test the Software for an acceptance period of 30 business days in accordance with Sparkling's normal operating practices. A [...]
3. `C010:clause:0007` score 24.1794 (no hit): 7. OPTION TO REJECT SOFTWARE If during the acceptance period described in Section 6, the Software has failed to perform in accordance with the Specifications and Garman has been unable to correct the deficiency within 45 business days of written notice being provided to Garman of such failure then Sparkling shall have the option, exercisable on 15 business days written notice to Garman, in lieu of [...]
4. `C010:clause:0009` score 22.6385 (no hit): 9. CO-OPERATION AND IMPLEMENTATION (a) Both Garman and Sparkling have designated in Schedule "E" a responsible individual from their respective organizations with the authority and competence to act, and responsibility to serve, as a project manager hereunder and deal with the other party with respect to the Software. Sparkling's project manager shall also be responsible for providing or coordinat [...]
5. `C010:clause:0010` score 22.6369 (no hit): 10. MAINTENANCE AND SUPPORT For a renewable one-year term commencing upon the Maintenance Commencement Date, subject to payment of maintenance fees in accordance with the Fee Schedule but without additional fees or charges, Garman shall provide the following Maintenance Services: (a) SOFTWARE UPDATE SERVICE As part of the Software Update Service, Garman shall provide to Sparkling as soon as reason [...]

## Q110 (paraphrase, answered)

**failure_category: embedding** - new under R2: paraphrase with no shared content words ('group company', 'sign-off' vs 'Affiliate', 'prior written consent'); 10.9 ranks beyond 10 of 88

- Question: Does handing the contract to a group company need the other side's sign-off?
- Gold answer: No. Assignment to any Affiliate is permitted; the consent requirement applies otherwise.
- Recall@5 within 0.00; best gold rank within >10, corpus >10; 88 chunks in C012
- Hittable by any chunk: C012:10.9 True

Gold C012:10.9 (577 chars):

> 10.9 Assignment. A party may assign this Agreement to any Affiliate. Otherwise, neither party may assign this Agreement without the other party's prior written consent (not to be unreasonably withheld). No transfer of this Agreement by operation of law or change in Control of a party, including, without limitation, by merger, consolidation or sale or other transfer of equity interests, shall be considered an assignment for purposes of this Section 11.9. This Agreement will bind and inure to the benefit of the parties and their respective successors and permitted assigns.

Top 5 within the contract:

1. `C012:clause:0057` score 3.5385 (no hit): 7.2 Nondisclosure and Nonuse Obligations. Each of the parties, as Recipient, agrees that such Recipient will not use, disseminate, or in any way disclose any Confidential Information of the other party, as Discloser, to any person, firm or business, except to the extent necessary for the performance of such party's obligations or the enjoyment of such party's rights and benefits hereunder, and for [...]
2. `C012:clause:0053` score 3.4364 (no hit): 6.3 Maximum Aggregate Liability. TO THE MAXIMUM EXTENT PERMITTED BY LAW, THE MAXIMUM LIABILITY OF EACH PARTY TO THE OTHER OR TO ANY THIRD PARTY FOR DAMAGES, IF ANY, RELATING TO THIS AGREEMENT OR ANY MAINTENANCE UPDATE, ENHANCEMENT OR SERVICES PROVIDED OR TO BE PROVIDED HEREUNDER, WHETHER FOR BREACH OF CONTRACT OR WARRANTY, STRICT LIABILITY, NEGLIGENCE OR OTHER TORT, STRICT PRODUCT LIABILITY, THE F [...]
3. `C012:clause:0051` score 2.9061 (no hit): 6.1 Disclaimer of Liability for Certain Damages. 6.1.1 Consequential and Similar Damages. TO THE MAXIMUM EXTENT PERMITTED BY LAW, IN NO EVENT SHALL EITHER PARTY BE LIABLE OR OBLIGATED IN ANY MANNER FOR ANY SPECIAL, INCIDENTAL, EXEMPLARY OR CONSEQUENTIAL DAMAGES OF ANY KIND ARISING OUT OF OR RELATING TO THIS AGREEMENT (INCLUDING, BUT NOT LIMITED TO, LOST PROFITS, REVENUES OR BUSINESS OPPORTUNITIES) [...]
4. `C012:clause:0059` score 0.8676 (no hit): 7.4 Confidentiality of this Agreement. The parties hereto agree to keep the terms of this Agreement confidential and not to divulge any part thereof to any third party except: (a) with the prior written consent of the other party; (b) to any governmental body having jurisdiction to request and to read the same; (c) as otherwise may be required by law or legal process; or (d) to legal counsel repre [...]
5. `C012:clause:0011` score 0.8397 (no hit): 1.25 "Support Request" means a question, inquiry or other support request by Converge with respect to a Deployed Product, but excluding any Problem Report or request for an Enhancement. Should any question, inquiry or other support request by Converge include or encompass a Problem Report, the portion of such question, inquiry or other support request that is a Problem Report shall be treated as s [...]

## Q127 (numeric, answered)

**failure_category: metadata** - 'Premier Nutrition', 'Fonterra' and 'master supply agreement' are exact terms of the title and preamble unit, which ranks 1; 6.1 ranks beyond 10 of 47

- Question: How far in advance must a party give notice of non-renewal under the Premier Nutrition and Fonterra master supply agreement?
- Gold answer: No less than 12 months prior to the expiration of the then-current term.
- Recall@5 within 0.00; best gold rank within >10, corpus >10; 47 chunks in C003
- Hittable by any chunk: C003:6.1 True

Gold C003:6.1 (369 chars):

> 6.1 This Agreement will commence on the Effective Date and continue for an Initial Term of five (5) years, and will automatically renew for additional periods of five (5) years unless one Party notifies the other of its intention not to renew, no less than 12 months prior to the expiration of the then-current term, unless terminated as permitted under this Agreement.

Top 5 within the contract:

1. `C003:clause:0001` score 30.7410 (no hit): MASTER SUPPLY AGREEMENT THIS MASTER SUPPLY AGREEMENT (“Agreement”) is made as of 31 October 2019 (“Effective Date”) by and between Premier Nutrition Company, LLC, a Delaware limited liability company with its headquarters located at 1222 67th Street, Suite 210, Emeryville, CA 94608 (“Buyer” or “PNC”), and Fonterra (USA) Inc., a California corporation with its principal place of business located at [...]
2. `C003:clause:0046` score 20.8945 (no hit): 21 Miscellaneous. 21.1 If any provision of this Agreement is determined to be illegal or unenforceable, all other provisions will continue in full force and effect. 21.2 This Agreement may be executed concurrently by original or facsimile signature in counterparts, each of which will be deemed an original, but all of which together will constitute one and the same instrument. 21.3 Each right and r [...]
3. `C003:clause:0002` score 17.4659 (no hit): 1.1 Supplier will provide such materials to PNC or its Third Party Manufacturers (“TPMs”) as are specified in any Master Purchase Commitment or any other purchase orders that the Parties may execute from time to time during the term of this Agreement (“Ingredients”). Ingredients will be produced at Supplier’s facilities listed in a Master Purchase Commitment, or any other of Supplier’s facilities  [...]
4. `C003:clause:0004` score 15.0723 (no hit): 1.3 PNC and Supplier may enter certain Master Purchase Commitments from time to time during the Term of this Master Supply Agreement. Such Master Purchase Commitments and any Purchase Orders issued against such Commitments shall be subject exclusively to the terms and conditions of this Agreement. In the event the terms of any Master Purchase Commitment conflicts with the terms of this Agreement,  [...]
5. `C003:clause:0008` score 10.8400 (no hit): 1.9 Supplier Performance metrics will be identified and tracked periodically through Supplier Performance Review meetings no more frequently than each calendar quarter during the Term. [***] Metric targets will be established by PNC and agreed by Fonterra and updated as needed. The ultimate goal is zero defects for quality and administrative compliance issues.
