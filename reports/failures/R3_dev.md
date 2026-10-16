# Retrieval failures: R3_dev

Dataset gold, split dev, git 26c36bc, index parser-2.0.0-545e126427ec890c6e7...

A failure is a scored unit with within-contract Recall@5 < 1. 6 of 81 scored units failed.

| failure_category | count |
|-|-|
| parsing | 0 |
| chunking | 0 |
| metadata | 2 |
| lexical | 1 |
| embedding | 1 |
| ranking | 2 |
| context | 0 |
| generation | 0 |
| label | 0 |

| question category | failures |
|-|-|
| comparison | 2 |
| negation | 1 |
| no_answer | 1 |
| numeric | 1 |
| paraphrase | 1 |

## Q009:C025 (comparison, answered)

**failure_category: ranking** - the query is mostly contract IDs; fusion lifts clause 2 from beyond 10 (R1 and R2) to rank 8 of 58, still outside the top 5

- Question: Compare the notice to prevent renewal in C002 and C025. What does each require?
- Gold answer: C002 requires written notice of non-renewal at least three calendar months before the current Term expires. C025 requires written notice at least 60 days before the current or successive three-year term ends.
- Recall@5 within 0.00; best gold rank within 8, corpus >10; 58 chunks in C025
- Hittable by any chunk: C025:2 True

Gold C025:2 (674 chars):

> 2. Term of Agreement. Agent’s appointment hereunder shall commence on the next business day after the later of (i) the date hereof, or (ii) the date Agent has confirmed that Client’s records have been converted to Agent’s system (the “Effective Date”), and shall continue for three years thereafter (the “Initial Term”). Unless either party gives written notice of termination of this Agreement at least 60 days prior to the end of the Initial Term, or any successive three-year term, this Agreement shall automatically renew for successive additional three-year terms; provided, however, that this Agreement shall automatically terminate upon the dissolution of the client.

Top 5 within the contract:

1. `C025:clause:0053` score 0.0323 (no hit): 2. A copy of the resolutions adopted by the Board of Directors of Client appointing or authorizing the appointment of Agent as Transfer Agent and/or Registrar and Dividend Disbursing Agent, as the case may be, duly certified by the Secretary or Assistant Secretary of Client under the corporate seal. 3. A copy of the Certificate of Incorporation of Client, and all amendments thereto, certified by t [...]
2. `C025:clause:0055` score 0.0318 (no hit): 6. A shareholder list, preferably in machine readable format, certified as true and complete by the person preparing the list, for the issued and outstanding Shares, setting forth as to each holder, his/her name and address, tax identification number certified by the shareholder pursuant to requirements of the Internal Revenue Code and applicable regulations, the number of Shares held, the Share c [...]
3. `C025:clause:0054` score 0.0311 (no hit): 5. A certificate of the Secretary or an Assistant Secretary of Client, under its corporate seal, stating as follows: a) this Agreement has been executed and delivered pursuant to the authority of Client’s Board of Directors; b) the attached specimen Share certificate(s) are in substantially the form submitted to and approved by Client’s Board of Directors for current use, and the attached specimen [...]
4. `C025:clause:0052` score 0.0310 (no hit): Exhibit C DOCUMENTS AND NOTIFICATIONS TO BE DELIVERED TO AGENT Prior to the Effective Date, to the extent not previously provided by Client to Agent, Client shall provide Agent with the following: 1. An adequate supply of Share certificates (including new Share certificates and specimens whenever the form thereof shall change), properly signed, by facsimile or otherwise, by officers of Client auth [...]
5. `C025:clause:0057` score 0.0308 (no hit): 9. A completed Form W-8 or W-9, as applicable. Client further agrees to deliver an opinion of counsel as provided in this Exhibit C, Section 7(a) and (b) upon any future original issuance of Shares for which Agent will act as transfer agent hereunder. NOTIFICATION OF CHANGES Client shall promptly notify Agent of the following: 1. Any change in the name of Client, amendment of its certificate of in [...]

## Q015:C014 (comparison, answered)

**failure_category: embedding** - neither retriever ranks the California sentence in clause 13 GENERAL highly ('governing law' not in the text; dense ranks it beyond 10); fused rank beyond 10 of 62

- Question: Which governing law applies in C006 and C014?
- Gold answer: C006 is governed by New Jersey law; C014 is governed by California law.
- Recall@5 within 0.00; best gold rank within >10, corpus >10; 62 chunks in C014
- Hittable by any chunk: C014:13 True

Gold C014:13 (2779 chars):

> 13. GENERAL This Agreement, and all matters arising out of or relating to this Agreement, shall be governed by the laws of the State of California. Any legal action or proceeding relating to this Agreement shall be instituted in a state or federal court in San Francisco or San Mateo County, California, and each party hereby submits to the personal jurisdiction of such courts. Except for actions for nonpayment of breach of E.piphany's proprietary rights in the Application, no action, regardless of form, arising out of this Agreement may be brought by either party more than two years after the cause of action has accrued. Neither party may 6 assign or otherwise transfer this Agreement to any person or entity without the other's written consent, such consent not to be unreasonably withheld or delayed; provided that the withholding of consent of assignment to a competitor of the other party shall be deemed reasonable. Any assignment in derogation of the foregoing shall be null and void. At E.piphany's written request, not more frequently than annually, HSNS shall furnish E.piphany with a signed certification verifying that the Application is being used pursuant to the provisions of thi [...]

Top 5 within the contract:

1. `C014:clause:0014` score 0.0315 (no hit): 4.2 EXCLUSIVE REMEDIES. For any breach of the warranties contained in Section 4.1, HSNS's sole and exclusive remedy, and E.piphany's entire liability, shall be: (i) in the case of a nonconforming Application, to correct the nonconforming Application, provided that HSNS notifies E.piphany of the nonconformity within the warranty period and HSNS has installed all Updates and, if E.piphany is unable  [...]
2. `C014:clause:0037` score 0.0311 (no hit): 11. LIMITATION OF LIABILITY. IN NO EVENT SHALL EITHER PARTY BE LIABLE FOR ANY INDIRECT, INCIDENTAL, SPECIAL OR CONSEQUENTIAL DAMAGES, OR DAMAGES FOR LOSS OF PROFITS, REVENUE, DATA OR USE, INCURRED BY THE OTHER PARTY OR ANY THIRD PARTY, WHETHER IN AN ACTION IN CONTRACT OR TORT, EVEN IF SUCH PARTY HAS BEEN ADVISED OF THE POSSIBILITY OF SUCH DAMAGES. IN NO EVENT SHALL E.PIPHANY'S LIABILITY HEREUNDER  [...]
3. `C014:clause:0036` score 0.0287 (no hit): 10.3 LIMITATION ON INDEMNITY. Notwithstanding the provisions of Section 10.1 ("E.piphany Intellectual Property Indemnity"), E.piphany assumes no liability for infringement claims arising from (i) the combination of the Application with products not provided by E.piphany, (ii) any modification to the Application unless such modification was made by E.piphany. Either party shall be solely responsibl [...]
4. `C014:clause:0004` score 0.0283 (no hit): 1.4 LICENSE RESTRICTIONS. Except as expressly provided herein, HSNS shall not (i) rent, lease, loan, sell or otherwise distribute the Application, or any modification thereto, in whole or in part; (ii) cause or permit reverse engineering, reverse compilation, unauthorized access or assembly of all or any portion of the Application; (iii) allow any outsourcing or application service providers to ac [...]
5. `C014:clause:0035` score 0.0277 (no hit): 10.2 GENERAL INDEMNITY. HSNS hereby agrees to indemnify, defend and hold harmless E.piphany, and its officers, 5 directors and partners (each, an "Indemnified Party") against any and all claims, demands, causes of action, damages, costs, expenses, penalties, losses and liabilities (whether under a theory of negligence, strict liability, contract or otherwise) incurred or to be incurred by an Indem [...]

## Q053 (negation, answered)

**failure_category: metadata** - both retrievers put the title and preamble unit first ('master supply agreement', 'PNC', 'Fonterra'); 1.8 ranks beyond 10

- Question: Does the master supply agreement establish an exclusive supply relationship between PNC and Fonterra?
- Gold answer: No. The agreement expressly states that it is nonexclusive.
- Recall@5 within 0.00; best gold rank within >10, corpus >10; 47 chunks in C003
- Hittable by any chunk: C003:1.8 True

Gold C003:1.8 (349 chars):

> 1.8 This Agreement is nonexclusive and sets forth the terms and conditions under which the Parties will supply and purchase Ingredients from the other Party. Nothing herein is intended to, nor does, guarantee that either Party will supply or purchase any specific, item, in any specific quantity, or conclude any business transaction with the other.

Top 5 within the contract:

1. `C003:clause:0001` score 0.0328 (no hit): MASTER SUPPLY AGREEMENT THIS MASTER SUPPLY AGREEMENT (“Agreement”) is made as of 31 October 2019 (“Effective Date”) by and between Premier Nutrition Company, LLC, a Delaware limited liability company with its headquarters located at 1222 67th Street, Suite 210, Emeryville, CA 94608 (“Buyer” or “PNC”), and Fonterra (USA) Inc., a California corporation with its principal place of business located at [...]
2. `C003:clause:0004` score 0.0323 (no hit): 1.3 PNC and Supplier may enter certain Master Purchase Commitments from time to time during the Term of this Master Supply Agreement. Such Master Purchase Commitments and any Purchase Orders issued against such Commitments shall be subject exclusively to the terms and conditions of this Agreement. In the event the terms of any Master Purchase Commitment conflicts with the terms of this Agreement,  [...]
3. `C003:clause:0002` score 0.0315 (no hit): 1.1 Supplier will provide such materials to PNC or its Third Party Manufacturers (“TPMs”) as are specified in any Master Purchase Commitment or any other purchase orders that the Parties may execute from time to time during the term of this Agreement (“Ingredients”). Ingredients will be produced at Supplier’s facilities listed in a Master Purchase Commitment, or any other of Supplier’s facilities  [...]
4. `C003:clause:0006` score 0.0308 (no hit): 1.5 Supplier represents and warrants that at the time and date of delivery, the Ingredients will comply with all specifications (“Specifications”), a copy of which will be attached to the relevant Master Purchase Commitment or Purchase Order accordingly. A Specification may be updated from time to time by PNC in its sole discretion, provided PNC provides Supplier with reasonable prior notice on an [...]
5. `C003:clause:0017` score 0.0306 (no hit): 3 Business Continuity/Continuous Supply Assurances. Supplier will develop and maintain a business continuity plan that identifies critical pathways and potential crisis situations that could interrupt the supply of Ingredients to PNC and establish contingency plans for dealing with each crisis situation. Upon PNC’s written request, Supplier will submit the business continuity plan to PNC for PNC’s [...]

## Q063 (no_answer, redacted)

**failure_category: lexical** - as R1: the 29-char 'Datec Contact Details [*****]' line in the 573-char cover-page paragraph; 'Datec' is in most of the 97 units, so neither retriever lifts it; beyond rank 10

- Question: What phone number is listed in the Datec contact details?
- Gold answer: The Datec contact details are redacted ([*****]).
- Recall@5 within 0.00; best gold rank within >10, corpus 9; 97 chunks in C019
- Hittable by any chunk: C019:p0001 True

Gold C019:p0001 (573 chars):

> Exhibit 10.21 Confidential treatment has been requested for portions of this exhibit. The copy filed herewith omits the information subject to the confidentiality request. Omissions are designated as [*****]. A complete version of this exhibit has been filed separately with the Securities and Exchange Commission. Bank of South Pacific Ltd Network Management Outsourcing Agreement Datec Contact Details [*****] [*****] [*****] [*****] [*****] [*****] [*****] [*****] [*****] [*****] Bank Of South Pacific Ltd Document outline prepared by Des Kearse: Datec PNG Ltd May 2004

Top 5 within the contract:

1. `C019:clause:0023` score 0.0320 (no hit): 2.15 Help Desk Services Datec will 2.15.1 provide a single-point-of-contact (SPOC) Help Desk. The Help Desk will support and have access to, and maintain, sufficient information that will facilitate knowledge of the BSP’s business and technology environment; 2.15.2 provide one primary Help Desk contact phone number and enable contact fax, e-mail and browser for all technology requests. This includ [...]
2. `C019:clause:0026` score 0.0282 (no hit): 2.18 Project Services Datec will provide project services as agreed with the BSP that fall outside the scope of this document. 2.18.1Datec will execute Projects according to the following guidelines: All new projects, new Requests for Service (RFS), and work considered out-of-scope of day-to-day operations will be treated as competitive 2.18.2BSP will ask Datec for a quote based on a Scope of Work [...]
3. `C019:clause:0011` score 0.0274 (no hit): 2.2 Physical Boundaries And Demarcation Points 2.2.1 It is agreed that Datec will have operational responsibility on behalf of the BSP to manage the Wide Area Network (WAN), which is defined as “Hosting the HUB and PIX Firewall plus the management of the network to each and including the main branch switch, including all Financial Point of Sale (FPOS) links” owned by the BSP. 2.2.2 BSP will have o [...]
4. `C019:clause:0012` score 0.0274 (no hit): 2.3 Network Operations Management Datec will: 2.3.1 Maintain designated Equipment as listed in Schedule A, and any other equipment that may added from time to time within Papua New Guinea. (i) BSP will provide Datec with tine required authority to acquire spares parts in order to complete any repairs /replacement that may be required (ii) Datec will be responsible for the provision of any spare pa [...]
5. `C019:clause:0054` score 0.0270 (no hit): 8.5 Rebates 1. Should Datec not achieve the agreed Service Levels contained in the Service Level Agreement as detailed in Schedule B, a monthly rebate will be applied as per the Rebate Table in Pricing Schedule C, 2. Rebates will apply to Severity Levels One (1) and Two (2) during the agreed business hours detailed in Schedule B. 3. The maximum rebate in any given month will be 50% of the monthly  [...]

## Q098 (paraphrase, answered)

**failure_category: ranking** - paraphrase: dense ranks 7.6(b) 9th and BM25 7th; fused rank 8 of 61

- Question: What becomes of open manufacturing orders if the supply deal ends?
- Gold answer: They are deemed cancelled by FUSION as of the termination date.
- Recall@5 within 0.00; best gold rank within 8, corpus >10; 61 chunks in C005
- Hittable by any chunk: C005:7.6(b) True

Gold C005:7.6(b) (135 chars):

> (b) all then active Production Orders shall be deemed to have been cancelled by FUSION as of the date of termination of this Agreement.

Top 5 within the contract:

1. `C005:clause:0014` score 0.0318 (no hit): (d) Cancelation of a Production Orders: (i) [***] (ii) All cancellations of Production Orders shall be provided to CPDC by FUSION in writing [***]. (e) [***].
2. `C005:clause:0012` score 0.0313 (no hit): (b) CPDC will respond, by email, the acceptance or rejection of each duly completed Production Order within [***] of receipt of such Production Order (an ‘Accepted Production Order” or “Rejected Production Order,” respectively). If there is no response to a Production Order within such timeline, it shall be considered an Accepted Production Order. In the case of a Rejected Production Order, [***].
3. `C005:clause:0013` score 0.0311 (no hit): (c) FUSION shall be entitled to make changes to Production Orders (a ‘Change Order”) to alter the quantity of Units packaged or distributed up to [***] prior to the Date of Manufacturing by providing CPDC with written notice [***]. CPDC will respond, by email, the acceptance or rejection of each Change Order within [***] of receipt of such change (an “Accepted Change Order” or “Rejected Change Ord [...]
4. `C005:clause:0010` score 0.0310 (no hit): 3. Manufacture and Supply of Products 3.1 Scope and Object; Engagement. This Supply Agreement governs Clinical Phase supply for the Products in connection with Clinical Trials sponsored by FUSION, and in accordance with the responsibilities and obligations attributed to each of the Parties as set out in this Supply Agreement. Accordingly, FUSION hereby engages CPDC, and CPDC hereby accepts such en [...]
5. `C005:clause:0000` score 0.0306 (no hit): Exhibit 10.17 CERTAIN CONFIDENTIAL PORTIONS OF THIS EXHIBIT HAVE BEEN OMITTED AND REPLACED WITH “[***]”. SUCH IDENTIFIED INFORMATION HAS BEEN EXCLUDED FROM THIS EXHIBIT BECAUSE IT IS (I) NOT MATERIAL AND (II) WOULD LIKELY CAUSE COMPETITIVE HARM TO THE COMPANY IF DISCLOSED. SUPPLY AGREEMENT (“Supply Agreement”) effective as of the date of last signing (“Effective Date”) between Centre for Probe Dev [...]

## Q127 (numeric, answered)

**failure_category: metadata** - new vs R1: BM25 matches 'Premier Nutrition', 'Fonterra' and 'master supply agreement' in the title and preamble unit, and fusion drops 6.1 from the R1 top 5 to rank 7

- Question: How far in advance must a party give notice of non-renewal under the Premier Nutrition and Fonterra master supply agreement?
- Gold answer: No less than 12 months prior to the expiration of the then-current term.
- Recall@5 within 0.00; best gold rank within 7, corpus >10; 47 chunks in C003
- Hittable by any chunk: C003:6.1 True

Gold C003:6.1 (369 chars):

> 6.1 This Agreement will commence on the Effective Date and continue for an Initial Term of five (5) years, and will automatically renew for additional periods of five (5) years unless one Party notifies the other of its intention not to renew, no less than 12 months prior to the expiration of the then-current term, unless terminated as permitted under this Agreement.

Top 5 within the contract:

1. `C003:clause:0001` score 0.0328 (no hit): MASTER SUPPLY AGREEMENT THIS MASTER SUPPLY AGREEMENT (“Agreement”) is made as of 31 October 2019 (“Effective Date”) by and between Premier Nutrition Company, LLC, a Delaware limited liability company with its headquarters located at 1222 67th Street, Suite 210, Emeryville, CA 94608 (“Buyer” or “PNC”), and Fonterra (USA) Inc., a California corporation with its principal place of business located at [...]
2. `C003:clause:0046` score 0.0318 (no hit): 21 Miscellaneous. 21.1 If any provision of this Agreement is determined to be illegal or unenforceable, all other provisions will continue in full force and effect. 21.2 This Agreement may be executed concurrently by original or facsimile signature in counterparts, each of which will be deemed an original, but all of which together will constitute one and the same instrument. 21.3 Each right and r [...]
3. `C003:clause:0002` score 0.0313 (no hit): 1.1 Supplier will provide such materials to PNC or its Third Party Manufacturers (“TPMs”) as are specified in any Master Purchase Commitment or any other purchase orders that the Parties may execute from time to time during the term of this Agreement (“Ingredients”). Ingredients will be produced at Supplier’s facilities listed in a Master Purchase Commitment, or any other of Supplier’s facilities  [...]
4. `C003:clause:0006` score 0.0308 (no hit): 1.5 Supplier represents and warrants that at the time and date of delivery, the Ingredients will comply with all specifications (“Specifications”), a copy of which will be attached to the relevant Master Purchase Commitment or Purchase Order accordingly. A Specification may be updated from time to time by PNC in its sole discretion, provided PNC provides Supplier with reasonable prior notice on an [...]
5. `C003:clause:0004` score 0.0303 (no hit): 1.3 PNC and Supplier may enter certain Master Purchase Commitments from time to time during the Term of this Master Supply Agreement. Such Master Purchase Commitments and any Purchase Orders issued against such Commitments shall be subject exclusively to the terms and conditions of this Agreement. In the event the terms of any Master Purchase Commitment conflicts with the terms of this Agreement,  [...]
