# Golden-test contracts

Copies of CUAD v1 contracts used by the parser golden tests
(`tests/unit/test_golden_*.py`). C016/C018/C019 were chosen as the hardest non-hold-out layouts in
`data/manifest.csv`. F001 is from the rest of CUAD: top-level roman sections with
item numbering that restarts inside each section.

| File | CUAD filename |
|------|---------------|
| C016.pdf | FerroglobePlc_20150624_F-4A_EX-10.20_9154746_EX-10.20_Outsourcing Agreement.pdf |
| C018.pdf | NICELTD_06_26_2003-EX-4.5-OUTSOURCING AGREEMENT.PDF |
| C025.pdf | BLACKSTONEGSOLONG-SHORTCREDITINCOMEFUND_05_11_2020-EX-99.(K)(1)-SERVICE AGREEMENT.PDF (fee-table golden test) |
| F001.pdf | BUFFALOWILDWINGSINC_06_05_1998-EX-10.3-FRANCHISE AGREEMENT.PDF (tuning fixture, not in the 25-contract corpus) |
| C019.pdf | ELANDIAINTERNATIONALINC_04_25_2007-EX-10.21-Outsourcing Agreement.PDF |

Source: The Atticus Project, Contract Understanding Atticus Dataset (CUAD) v1,
licensed under CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/).

## Additional golden contracts (Phase 1 step 6)

- C004.pdf: AgapeAtpCorp_20191202_10-KA_EX-10.1_11911128_EX-10.1_Supply Agreement.pdf.
  Visually read pages 2-3: term, renewal, manufacturer obligations and single-quoted aliases.
- C008.pdf: TRIZETTOGROUPINC_08_18_1999-EX-10.17-TECHNICAL INFRASTRUCTURE MAINTENANCE AGREEMENT.PDF.
  Visually read physical pages 1, 2 and 4: definitions, notice, support-plan page span,
  liability cap and Indiana governing law. Printed EDGAR page numbers differ from physical pages.

Both are non-hold-outs and are additional to the original C016/C018/C019 goldens.

- C014.pdf: OASYSMOBILE,INC_07_05_2001-EX-10.17-OUTSOURCING AGREEMENT.PDF.
  Exhibit A (order form) numbers its sections 1.0, 2.0, 3.0, "4.0.", "5.0." and 6.0 with 4.1/4.2
  under 4.0; G0 question Q143 showed 6.0 merged into 4.2. Non-hold-out.
