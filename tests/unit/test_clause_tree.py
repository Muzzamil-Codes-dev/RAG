from contract_intel.domain.models import Clause
from contract_intel.ingestion.clause_tree import (
    ParseResult,
    build_clause_tree,
    parse_marker,
    split_heading,
)
from contract_intel.ingestion.extract import Line, build_text

# parse_marker


def test_decimal_marker_with_trailing_dot() -> None:
    m = parse_marker("3.2.1. EIT is in charge")
    assert m is not None
    assert (m.style, m.written, m.rest) == ("decimal", "3.2.1.", "EIT is in charge")
    assert m.decimal == (3, 2, 1)


def test_decimal_marker_without_dot() -> None:
    m = parse_marker("14.2 Notices")
    assert m is not None and m.decimal == (14, 2)


def test_article_marker_with_roman_numeral() -> None:
    m = parse_marker("ARTICLE IV PAYMENT")
    assert m is not None
    assert (m.style, m.written, m.ordinal, m.rest) == ("article", "ARTICLE IV", 4, "PAYMENT")


def test_section_marker_feeds_decimal_numbering() -> None:
    m = parse_marker("Section 2.3 Fees")
    assert m is not None
    assert (m.style, m.written, m.decimal) == ("section", "Section 2.3", (2, 3))


def test_paren_letter_and_roman_markers() -> None:
    a = parse_marker("(a) the Services")
    i = parse_marker("(iv) any claim")
    assert a is not None and (a.style, a.ordinal) == ("alpha", 1)
    assert i is not None and (i.style, i.ordinal) == ("roman", 4)


def test_close_paren_number_marker() -> None:
    m = parse_marker("9) Cremer's liability")
    assert m is not None and (m.style, m.ordinal) == ("num_paren", 9)


def test_plain_number_followed_by_lowercase_is_not_marker() -> None:
    assert parse_marker("30 days after the Effective Date") is None


def test_year_like_number_is_not_marker() -> None:
    assert parse_marker("2019. All rights reserved") is None


# split_heading


def test_caps_rest_is_heading() -> None:
    assert split_heading("TERMINATION", bold=False) == ("TERMINATION", "")


def test_inline_title_case_heading_ending_in_period() -> None:
    assert split_heading("Notices. Any notice shall be in writing.", bold=False) == (
        "Notices",
        "Any notice shall be in writing.",
    )


def test_sentence_is_not_heading() -> None:
    assert split_heading("The Supplier shall deliver the Products.", bold=False) == (
        None,
        "The Supplier shall deliver the Products.",
    )


def test_trailing_colon_heading() -> None:
    assert split_heading("SERVERS:", bold=False) == ("SERVERS", "")


# build_clause_tree


def tree(*rows: str | tuple[str, dict[str, object]]) -> ParseResult:
    """Lines 12pt apart on page 1 unless overridden; '' inserts a paragraph gap."""
    lines = []
    y = 50.0
    page = 1
    for row in rows:
        text, kw = (row, {}) if isinstance(row, str) else row
        if text == "":
            y += 30
            continue
        page = int(kw.get("page", page))  # type: ignore[call-overload]
        y = float(kw.get("y", y))  # type: ignore[arg-type]
        bold = bool(kw.get("bold", False))
        lines.append(Line(page=page, x0=72, y0=y, x1=500, y1=y + 10, text=text, bold=bold))
        y += 12
    return build_clause_tree("C001", build_text(lines, page_count=page))


def ids(result: ParseResult) -> list[str]:
    return [c.clause_id for c in result.clauses]


def by_id(result: ParseResult, clause_id: str) -> Clause:
    return next(c for c in result.clauses if c.clause_id == clause_id)


def test_decimal_hierarchy() -> None:
    r = tree(
        "1. DEFINITIONS", "1.1 Term means x.", "1.2 Fee means y.", "2. TERM", "2.1 Starts now."
    )
    assert ids(r) == ["C001:1", "C001:1.1", "C001:1.2", "C001:2", "C001:2.1"]
    assert by_id(r, "C001:1.2").parent_id == "C001:1"
    assert by_id(r, "C001:1.2").level == 2
    assert by_id(r, "C001:2").heading == "TERM"


def test_continuation_lines_belong_to_clause() -> None:
    r = tree("1. Payment. The Customer shall pay", "30 days after invoice.", "2. Term. Ends.")
    assert by_id(r, "C001:1").text == "1. Payment. The Customer shall pay\n30 days after invoice."


def test_article_parents_decimal_sections() -> None:
    r = tree("ARTICLE IV PAYMENT", "4.1 Fees are due.", "4.2 Taxes are extra.")
    assert ids(r) == ["C001:ArticleIV", "C001:4.1", "C001:4.2"]
    assert by_id(r, "C001:4.1").parent_id == "C001:ArticleIV"
    assert by_id(r, "C001:ArticleIV").heading == "PAYMENT"


def test_section_keyword_uses_decimal_id() -> None:
    r = tree("Section 2.1 Fees.", "Section 2.2 Taxes.")
    assert ids(r) == ["C001:2.1", "C001:2.2"]
    assert by_id(r, "C001:2.2").number == "Section 2.2"


def test_lettered_and_roman_sub_items_nest() -> None:
    r = tree(
        "14. TERMINATION",
        "14.2 Either party may terminate if:",
        "(a) the other party breaches;",
        "(i) a payment term; or",
        "(ii) a delivery term;",
        "(b) the other party is insolvent.",
    )
    assert ids(r)[2:] == ["C001:14.2(a)", "C001:14.2(a)(i)", "C001:14.2(a)(ii)", "C001:14.2(b)"]
    assert by_id(r, "C001:14.2(a)(ii)").parent_id == "C001:14.2(a)"
    assert by_id(r, "C001:14.2(b)").parent_id == "C001:14.2"


def test_i_after_h_is_a_letter_not_roman() -> None:
    items = [f"({c}) item {c};" for c in "abcdefghij"]
    r = tree("1. List:", *items)
    assert ids(r)[-2:] == ["C001:1(i)", "C001:1(j)"]
    assert by_id(r, "C001:1(i)").parent_id == "C001:1"


def test_out_of_sequence_letter_is_continuation_text() -> None:
    r = tree("1. As set out in Section 4.2", "(b) hereof, the Supplier shall comply.")
    assert ids(r) == ["C001:1"]


def test_out_of_sequence_decimal_is_continuation_text() -> None:
    r = tree("1. Term. This lasts until", "15. December 2025 unless renewed.", "2. Fees.")
    assert ids(r) == ["C001:1", "C001:2"]


def test_small_numbering_gap_is_accepted_with_warning() -> None:
    r = tree("2. Services", "2.1 One.", "2.2 Two.", "2.4 Four.")
    assert "C001:2.4" in ids(r)
    assert any("gap" in w for w in r.warnings)


def test_exhibit_starts_new_top_level_branch() -> None:
    r = tree("1. Scope.", "2. Term.", "", "EXHIBIT A", "SERVICE LEVELS", "1. Availability.")
    assert ids(r) == ["C001:1", "C001:2", "C001:ExhibitA", "C001:ExhibitA/1"]
    exhibit = by_id(r, "C001:ExhibitA")
    assert exhibit.parent_id is None and exhibit.level == 1
    assert by_id(r, "C001:ExhibitA/1").parent_id == "C001:ExhibitA"


def test_sec_exhibit_label_at_document_start_is_not_branch() -> None:
    r = tree("Exhibit 10.8", "SUPPLY AGREEMENT", "", "1. Scope.")
    assert "C001:Exhibit10.8" not in ids(r)


def test_exhibit_reference_inside_sentence_is_not_branch() -> None:
    r = tree("1. Lead times will be as detailed in", "APPENDIX C and shall be reviewed.")
    assert ids(r) == ["C001:1"]


def test_unnumbered_preamble_becomes_paragraphs() -> None:
    r = tree(
        "SUPPLY AGREEMENT",
        "",
        "This Agreement is made",
        "between A and B, each",
        "a company.",
        "",
        "WHEREAS A makes products",
        "and B wishes to buy",
        "them.",
        "",
        "1. Scope.",
    )
    assert ids(r) == ["C001:p0001", "C001:p0002", "C001:p0003", "C001:1"]
    assert by_id(r, "C001:p0001").heading == "SUPPLY AGREEMENT"


def test_redaction_markers_set_is_redacted() -> None:
    r = tree(
        "1. Price is [***].",
        "2. Volume is {***}.",
        "3. Term is * * *.",
        "4. Cap is [ * * * ].",
        "5. Plain.",
    )
    assert [c.is_redacted for c in r.clauses] == [True, True, True, True, False]


def test_clause_text_matches_char_span_and_pages() -> None:
    r = tree(
        "1. Start.", ("1.1 Spans", {"page": 1}), ("onto page two.", {"page": 2, "y": 50}), "2. End."
    )
    c = by_id(r, "C001:1.1")
    assert c.text == "1.1 Spans\nonto page two."
    assert (c.page_start, c.page_end) == (1, 2)
    assert c.char_end - c.char_start == len(c.text)


def test_heading_path_includes_ancestors() -> None:
    r = tree("14. TERMINATION", "14.2 Notice. Either party may terminate.")
    assert by_id(r, "C001:14.2").heading_path == ["14. TERMINATION", "14.2 Notice"]


def test_duplicate_ids_get_suffix_and_warning() -> None:
    r = tree("1. Scope.", "", "EXHIBIT A", "1. Prices.", "", "EXHIBIT A", "1. Prices again.")
    assert ids(r) == [
        "C001:1",
        "C001:ExhibitA",
        "C001:ExhibitA/1",
        "C001:ExhibitA~2",
        "C001:ExhibitA~2/1",
    ]
    assert any("duplicate" in w for w in r.warnings)


def test_styles_are_reported() -> None:
    r = tree("ARTICLE I GENERAL", "1.1 Text.", "(a) item;")
    assert set(r.styles) == {"article", "decimal", "alpha"}


def test_first_number_in_document_need_not_be_one() -> None:
    r = tree("3. Fees.", "4. Term.")
    assert ids(r) == ["C001:3", "C001:4"]


def test_section_reference_followed_by_lowercase_is_not_marker() -> None:
    assert parse_marker("Section 17.1 may only be changed further") is None


def test_stray_early_number_does_not_block_real_numbering() -> None:
    r = tree(
        "WHEREAS the parties agree that",
        "17.1 Units Shall Be Counted Monthly",
        "",
        "1. Scope.",
        "2. Term.",
        "3. Fees.",
    )
    assert ids(r)[-3:] == ["C001:1", "C001:2", "C001:3"]
    assert "C001:17.1" not in ids(r)


def test_exhibit_label_wrapped_from_sentence_is_not_branch() -> None:
    r = tree("1. Lead times are as set out in", "APPENDIX C.", "2. Fees.")
    assert ids(r) == ["C001:1", "C001:2"]


def test_numeric_sec_exhibit_label_with_suffix_is_not_branch() -> None:
    r = tree("Exhibit 10(xiv)", "MASTER SERVICES AGREEMENT", "", "1. Scope.")
    assert not any("Exhibit10" in i for i in ids(r))


def test_table_of_contents_does_not_capture_numbering() -> None:
    headings = ["DEFINITIONS", "TERM", "FEES", "TERMINATION", "NOTICES", "GENERAL"]
    toc = [f"{n}. {h}" for n, h in enumerate(headings, start=1)]
    body = [f"{n}. {h}. The parties agree on {h.lower()}." for n, h in enumerate(headings, start=1)]
    r = tree("TABLE OF CONTENTS", *toc, "", *body)
    assert ids(r) == ["C001:p0001"] + [f"C001:{n}" for n in range(1, 7)]
    assert by_id(r, "C001:p0001").heading == "TABLE OF CONTENTS"
    assert by_id(r, "C001:3").text == "3. FEES. The parties agree on fees."
    assert any("table of contents" in w for w in r.warnings)


def test_numbered_recitals_get_their_own_branch() -> None:
    r = tree(
        "SERVICE AGREEMENT",
        "",
        "1. The Trust offers Funds.",
        "2. The Administrator services Plans.",
        "Accordingly, the parties hereto agree as follows:",
        "1. Services. Administrator shall service.",
        "2. Fees. Trust shall pay.",
        "3. Term. One year.",
    )
    assert ids(r)[-5:] == [
        "C001:Recitals/1",
        "C001:Recitals/2",
        "C001:1",
        "C001:2",
        "C001:3",
    ]


def test_as_follows_inside_a_clause_is_not_end_of_recitals() -> None:
    r = tree(
        "1. Fees. Fees are payable monthly.",
        "(a) one half in January;",
        "2. Pricing. The parties agree as follows:",
        "(a) prices are fixed;",
        "3. Term. One year.",
    )
    assert not any("Recitals" in i for i in ids(r))


def test_caps_lettered_sections_after_preamble_are_top_level() -> None:
    r = tree(
        "NOW THEREFORE THE PARTIES AGREE AS FOLLOWS:",
        "",
        "A. DEFINITIONS. The following terms apply:",
        '(i) "RFI" - a request.',
        "B. INTERPRETATIONS",
        "(i) Headings are for reference.",
        "1. SERVICES",
    )
    assert ids(r) == ["C001:p0001", "C001:A", "C001:A(i)", "C001:B", "C001:B(i)", "C001:1"]
    assert by_id(r, "C001:A").parent_id is None


def test_list_gap_of_three_is_accepted() -> None:
    r = tree("1. Appendices:", "(i) Appendix A;", "(ii) Appendix B;", "(v) Appendix N.")
    assert "C001:1(v)" in ids(r)


def test_decimal_with_attached_letter_is_child_list_item() -> None:
    r = tree(
        "3.4 PERMITTED COMPONENTS. Text.",
        "3.4(A) PURCHASE OF INVENTORY BY NICE.",
        "(i) DEAD INVENTORY - x.",
        "3.5 CHANGE ORDERS. Text.",
    )
    assert ids(r) == ["C001:3.4", "C001:3.4(A)", "C001:3.4(A)(i)", "C001:3.5"]
    assert by_id(r, "C001:3.4(A)").parent_id == "C001:3.4"
    assert by_id(r, "C001:3.4(A)").number == "3.4(A)"


def test_lettered_section_numbers_insert_between_siblings() -> None:
    r = tree(
        "9. WARRANTIES",
        "9.1 Text.",
        "9A. NICE WARRANTIES",
        "9A.1 NICE warrants.",
        "10. AUDIT",
        "10.1 Text.",
        "10.2 Text.",
        "10.2A Notwithstanding anything.",
        "10.3 Text.",
    )
    assert ids(r) == [
        "C001:9",
        "C001:9.1",
        "C001:9A",
        "C001:9A.1",
        "C001:10",
        "C001:10.1",
        "C001:10.2",
        "C001:10.2A",
        "C001:10.3",
    ]
    assert by_id(r, "C001:9A.1").parent_id == "C001:9A"
    assert by_id(r, "C001:10.2A").parent_id == "C001:10"  # sibling of 10.2, not its child


def test_caps_heading_followed_by_dash() -> None:
    assert split_heading("RELOCATION- Contractor will complete it.", bold=False) == (
        "RELOCATION",
        "Contractor will complete it.",
    )
    assert split_heading("OUTSOURCING TRANSITION - NICE intends to outsource.", bold=False) == (
        "OUTSOURCING TRANSITION",
        "NICE intends to outsource.",
    )


def test_long_roman_numerals_are_markers() -> None:
    m = parse_marker('(xxviii) "QUARTER" - a calendar quarter.')
    assert m is not None and (m.style, m.ordinal) == ("roman", 28)


def test_lowercase_led_sub_clause_is_marker() -> None:
    r = tree(
        "2.8 Document Management",
        "2.8.1 in a mutually agreed format provide documentation;",
        "2.8.2 provide such information.",
    )
    assert ids(r) == ["C001:2.8", "C001:2.8.1", "C001:2.8.2"]


def test_single_level_number_with_lowercase_is_still_not_marker() -> None:
    assert parse_marker("3. for amounts outstanding upon termination") is None


def test_number_glued_to_text_is_marker() -> None:
    r = tree(
        "2.9 Distribution",
        "2.9.9 de-install software;",
        "2.9.10provide verification of each distribution.",
    )
    assert "C001:2.9.10" in ids(r)


def test_duplicated_source_number_with_heading_becomes_suffixed_clause() -> None:
    r = tree(
        "2.2 Boundaries",
        "2.2.3 Datec will be responsible for site information:",
        "(a) current Network Services;",
        "2.2.3 Floor Space",
        "Certain hardware will be relocated.",
        "2.3 Operations",
    )
    assert ids(r) == ["C001:2.2", "C001:2.2.3", "C001:2.2.3(a)", "C001:2.2.3~2", "C001:2.3"]
    assert by_id(r, "C001:2.2.3~2").heading == "Floor Space"


def test_list_restarts_after_intro_paragraph() -> None:
    r = tree(
        "2.1 General Statements",
        "(a) provide support;",
        "(b) perform changes.",
        "",
        "Datec will deliver the following project related Services:",
        "(a) perform Site Surveys.",
    )
    assert "C001:2.1(a)~2" in ids(r)


def test_single_numbers_under_a_decimal_clause_are_list_items() -> None:
    r = tree(
        "8.4 Pricing Criteria",
        "8.5 Rebates",
        "1. Should Datec not achieve the Service Levels,",
        "2. Rebates will apply.",
        "3. The maximum rebate is 50%.",
        "9.1 CPI Adjustments",
        "9.2 Pass Through Expenses",
        "9.3 Service Level Reviews",
    )
    assert ids(r)[1:5] == ["C001:8.5", "C001:8.5(1)", "C001:8.5(2)", "C001:8.5(3)"]


def test_lowercase_roman_dot_items_are_markers() -> None:
    r = tree("7.2 Terms", "i. confidentiality obligations;", "ii. approval rights;", "7.3 Other")
    assert ids(r) == ["C001:7.2", "C001:7.2(i)", "C001:7.2(ii)", "C001:7.3"]


def test_toc_split_by_group_headings_is_detected() -> None:
    toc = [
        "TABLE OF CONTENTS",
        "OVERVIEW",
        "1.1 Introduction 10",
        "1.2 Structure 10",
        "1.3 Term 10",
        "Deliverables",
        "2.1 General 11",
        "2.2 Boundaries 11",
        "2.3 Operations 12",
    ]
    body = [
        "",
        "OVERVIEW",
        "1.1 Introduction",
        "Text.",
        "1.2 Structure",
        "Text.",
        "1.3 Term",
        "Text.",
        "Deliverables",
        "2.1 General",
        "Text.",
        "2.2 Boundaries",
        "Text.",
        "2.3 Operations",
        "Text.",
    ]
    r = tree(*toc, *body)
    numbered = [c for c in r.clauses if c.number]
    assert [c.clause_id for c in numbered] == [
        f"C001:{n}" for n in ("1.1", "1.2", "1.3", "2.1", "2.2", "2.3")
    ]
    assert all(c.text.endswith("Text.") or c.text.endswith("Deliverables") for c in numbered)


def test_number_glued_to_capitalised_text_is_marker() -> None:
    r = tree(
        "2.17 User Logon",
        "2.17.1Datec will provide a central point.",
        "2.17.2Datec will reset passwords.",
    )
    assert ids(r) == ["C001:2.17", "C001:2.17.1", "C001:2.17.2"]


def test_list_restarts_after_colon_intro_without_gap() -> None:
    r = tree(
        "2.10 Technology Refresh",
        "(a) Management of installation;",
        "(b) tracking information.",
        "Datec will be responsible for provisioning of Equipment.",
        "Datec will:",
        "(a) install Network Equipment;",
        "(b) store and deliver items;",
        "(c) configure Equipment.",
    )
    assert ids(r)[1:] == [
        "C001:2.10(a)",
        "C001:2.10(b)",
        "C001:2.10(a)~2",
        "C001:2.10(b)~2",
        "C001:2.10(c)",
    ]


def test_group_heading_between_numbered_sections_is_its_own_node() -> None:
    r = tree(
        "18.2 Assignment By BSP",
        "BSP may assign this agreement.",
        "18.3 Governing Law",
        "This agreement is governed by the laws of Papua New Guinea.",
        "",
        ("Dispute Resolution", {"bold": True}),
        "19.1 Notice",
        "A party must notify the other.",
    )
    assert by_id(r, "C001:18.3").text.endswith("Papua New Guinea.")
    heading = next(c for c in r.clauses if c.heading == "Dispute Resolution")
    assert heading.number is None and heading.parent_id is None


def test_list_items_in_unnumbered_paragraph_are_siblings() -> None:
    r = tree(
        '"Material Breach" includes the following:',
        "(i) a breach;",
        "(ii) an accumulation;",
        "(iii) a series.",
    )
    assert ids(r) == ["C001:p0001", "C001:p0001(i)", "C001:p0001(ii)", "C001:p0001(iii)"]


def test_paragraph_after_list_in_unnumbered_region_is_not_swallowed() -> None:
    r = tree(
        '"Material Breach" includes the following:',
        "(i) a breach;",
        "(ii) an accumulation.",
        "",
        '"Business Hours" means Monday to Friday.',
        "",
        "TABLE OF CONTENTS",
        "",
        "1.1 Introduction",
        "Text.",
    )
    assert by_id(r, "C001:p0001(ii)").text == "(ii) an accumulation."
    assert by_id(r, "C001:p0002").text == '"Business Hours" means Monday to Friday.'
    assert by_id(r, "C001:p0003").heading == "TABLE OF CONTENTS"


def test_roman_sections_with_restarting_items() -> None:
    r = tree(
        "I. APPOINTMENT",
        "A. We grant you a license.",
        "B. You must meet conditions:",
        "1. First condition;",
        "2. Second condition.",
        "II. TERM AND RENEWAL",
        "A. The term is ten years.",
        "B. You may renew if:",
        "1. You comply;",
        "III. TRAINING",
        "A. We train you.",
    )
    assert ids(r) == [
        "C001:I", "C001:I(A)", "C001:I(B)", "C001:I(B)(1)", "C001:I(B)(2)",
        "C001:II", "C001:II(A)", "C001:II(B)", "C001:II(B)(1)",
        "C001:III", "C001:III(A)",
    ]  # fmt: skip
    assert by_id(r, "C001:II").heading == "TERM AND RENEWAL"


def test_roman_table_of_contents_with_dot_leaders_is_skipped() -> None:
    toc = [f"{x}. {h}. . . . . . . . {n}" for n, (x, h) in enumerate(
        [("I", "APPOINTMENT"), ("II", "TERM"), ("III", "TRAINING"), ("IV", "MARKS"),
         ("V", "MANUALS"), ("VI", "FEES")], start=1)]  # fmt: skip
    body = ["", "I. APPOINTMENT", "A. Text.", "II. TERM", "A. Text.", "III. TRAINING",
            "A. Text.", "IV. MARKS", "A. Text.", "V. MANUALS", "A. Text.",
            "VI. FEES", "A. Text."]  # fmt: skip
    r = tree("TABLE OF CONTENTS", *toc, *body)
    assert [i for i in ids(r) if "(" not in i and not i.startswith("C001:p")] == [
        f"C001:{x}" for x in ("I", "II", "III", "IV", "V", "VI")
    ]
    assert by_id(r, "C001:I").page_start == 1 and by_id(r, "C001:I").text.startswith(
        "I. APPOINTMENT"
    )


def test_letter_i_inside_roman_section_is_a_letter() -> None:
    letters = [f"{c}. Item {c} text." for c in "ABCDEFGH"]
    r = tree(
        "I. GENERAL", "II. QUALITY", *letters, "I. All inventory must conform.", "III. INSURANCE"
    )
    assert by_id(r, "C001:II(I)").parent_id == "C001:II"
    assert "C001:III" in ids(r)


def test_schedule_heading_without_identifier_uses_full_title() -> None:
    r = tree("1. Fees.", "", "SCHEDULE OF CHARGES AND FEES", "1. CONSULTATION $100.00")
    sched = by_id(r, "C001:ScheduleOfChargesAndFees")
    assert sched.heading == "SCHEDULE OF CHARGES AND FEES"
    assert sched.number is None and sched.parent_id is None


def test_exhibit_heading_is_the_full_line() -> None:
    r = tree("1. Scope.", "", "ANNEX 1: DEFINITIONS", "The following definitions apply.")
    annex = by_id(r, "C001:Annex1")
    assert (annex.number, annex.heading) == ("Annex 1", "ANNEX 1: DEFINITIONS")


def test_bare_exhibit_label_takes_the_title_line_below() -> None:
    r = tree("1. Scope.", "", "Schedule A:", "Equipment List - Asset Register", "Daru 1721")
    assert by_id(r, "C001:ScheduleA").heading == "Schedule A: Equipment List - Asset Register"
