from contract_intel.ingestion.extract import (
    Line,
    PageInfo,
    build_text,
    cells_of,
    count_internal_gaps,
    dehyphenate,
    find_running_lines,
    is_page_number,
    likely_table_pages,
    merge_visual_lines,
    normalise_line_text,
)

A4 = PageInfo(number=1, width=595.0, height=842.0)


def line(text: str, page: int = 1, y: float = 100.0, x0: float = 72.0, **kw: object) -> Line:
    x1 = float(kw.pop("x1", x0 + 6 * len(text)))  # type: ignore[arg-type]
    return Line(page=page, x0=x0, y0=y, x1=x1, y1=y + 10, text=text, **kw)  # type: ignore[arg-type]


# normalise_line_text


def test_normalise_replaces_nbsp_and_greek_question_mark() -> None:
    text, _ = normalise_line_text("Term\xa0of\xa0Agreement\u037e and")
    assert text == "Term of Agreement; and"


def test_normalise_collapses_runs_and_counts_indent() -> None:
    text, indent = normalise_line_text('\xa0\xa0\xa0\xa0(xvi)\xa0\xa0"SUB ASSEMBLY"')
    assert text == '(xvi) "SUB ASSEMBLY"'
    assert indent == 4


def test_normalise_drops_soft_hyphens() -> None:
    assert normalise_line_text("agree\xadment")[0] == "agreement"


# merge_visual_lines


def test_fragments_on_same_baseline_merge_in_x_order() -> None:
    merged = merge_visual_lines([line("SERVERS:", y=53.1, x0=98.6), line("3.2.", y=53.4, x0=69.3)])
    assert [m.text for m in merged] == ["3.2. SERVERS:"]
    assert merged[0].x0 == 69.3


def test_fragments_on_different_baselines_stay_separate() -> None:
    merged = merge_visual_lines([line("first", y=50), line("second", y=62)])
    assert [m.text for m in merged] == ["first", "second"]


def test_merged_line_is_bold_only_if_all_fragments_bold() -> None:
    merged = merge_visual_lines(
        [line("1.", y=50, x0=50, bold=True), line("Term", y=50, x0=80, bold=False)]
    )
    assert merged[0].bold is False


def test_merge_keeps_pages_apart_and_ordered() -> None:
    merged = merge_visual_lines([line("p2", page=2, y=50), line("p1", page=1, y=50)])
    assert [m.text for m in merged] == ["p1", "p2"]


# is_page_number


def test_centred_bare_number_is_page_number() -> None:
    assert is_page_number(line("4", y=223, x0=295, x1=301), A4)


def test_page_x_of_y_is_page_number_anywhere() -> None:
    assert is_page_number(line("Page 15 of 28", y=188, x0=275), A4)


def test_dashed_number_is_page_number() -> None:
    assert is_page_number(line("- 3 -", y=800, x0=285, x1=310), A4)


def test_clause_number_with_dot_is_not_page_number() -> None:
    assert not is_page_number(line("4.", y=300, x0=72), A4)


def test_bare_number_at_left_margin_mid_page_is_not_page_number() -> None:
    assert not is_page_number(line("4", y=400, x0=72, x1=78), A4)


def test_indented_bare_number_in_fixed_width_text_is_page_number() -> None:
    assert is_page_number(line("4", y=223, x0=13, x1=300, indent=39), A4)


# find_running_lines


def _page(
    n: int, body: list[str], header: str | None = None, footer: str | None = None
) -> list[Line]:
    lines = []
    y = 40.0
    if header:
        lines.append(line(header, page=n, y=y))
    for b in body:
        y += 12
        lines.append(line(b, page=n, y=y))
    if footer:
        lines.append(line(footer, page=n, y=800))
    return lines


def test_footer_recurring_on_most_pages_is_flagged() -> None:
    pages = [
        _page(
            n,
            [f"clause on topic {'abcdef'[n - 1]}", "x" * n],
            footer="Source: FERROGLOBE PLC, F-4/A, 6/24/2015",
        )
        for n in range(1, 7)
    ]
    lines = [ln for p in pages for ln in p]
    flagged = find_running_lines(lines, page_count=6)
    assert {lines[i].text for i in flagged} == {"Source: FERROGLOBE PLC, F-4/A, 6/24/2015"}


def test_header_with_changing_page_number_is_flagged() -> None:
    lines = [
        ln for n in range(1, 5) for ln in _page(n, ["x", "y", "z", "w"], header=f"Page {n} of 4")
    ]
    flagged = find_running_lines(lines, page_count=4)
    assert {lines[i].text for i in flagged} == {f"Page {n} of 4" for n in range(1, 5)}


def test_multi_line_legend_before_page_number_is_flagged() -> None:
    legend = ["{***} Confidential portions have been redacted", "request under Rule 24b-2"]
    lines = [
        ln
        for n in range(1, 6)
        for ln in _page(n, [f"clause {n} text", f"more {n}", *legend, f"Page {n} of 5"])
    ]
    flagged = {lines[i].text for i in find_running_lines(lines, page_count=5)}
    assert set(legend) <= flagged


def test_repeated_line_in_page_middle_is_not_flagged() -> None:
    lines = [
        ln
        for n in range(1, 6)
        for ln in _page(n, [f"start {n}", "a", "b", "(a)", "c", "d", f"end {n}"])
    ]
    flagged = {lines[i].text for i in find_running_lines(lines, page_count=5)}
    assert "(a)" not in flagged


def test_line_at_page_top_once_is_not_flagged() -> None:
    words = ["Termination", "Payment", "Warranty", "Insurance", "Notices"]
    lines = [
        ln
        for n, w in enumerate(words, start=1)
        for ln in _page(
            n,
            (["Termination"] if n == 1 else [])
            + [f"{w} line {k}" for k in "abcde"]
            + ([] if n == 1 else ["Termination"])
            + [f"{w} line {k}" for k in "fghij"],
        )
    ]
    flagged = {lines[i].text for i in find_running_lines(lines, page_count=5)}
    assert "Termination" not in flagged


# dehyphenate


def test_split_word_is_joined_when_whole_word_occurs_in_document() -> None:
    out = dehyphenate([line("this agree-", y=50), line("ment applies", y=62)], {"agreement"})
    assert [o.text for o in out] == ["this agreement", "applies"]


def test_compound_hyphen_is_kept_without_space() -> None:
    out = dehyphenate([line("any third-", y=50), line("party claims", y=62)], set())
    assert [o.text for o in out] == ["any third-party", "claims"]


def test_hyphen_before_capital_is_left_alone() -> None:
    out = dehyphenate([line("Licensor-", y=50), line("Owned Marks", y=62)], set())
    assert [o.text for o in out] == ["Licensor-", "Owned Marks"]


def test_line_emptied_by_dehyphenation_is_dropped() -> None:
    out = dehyphenate([line("the agree-", y=50), line("ment", y=62)], {"agreement"})
    assert [o.text for o in out] == ["the agreement"]


# build_text


def test_build_text_records_offsets_and_pages() -> None:
    doc = build_text([line("Alpha", page=1, y=50), line("Beta", page=2, y=50)], page_count=2)
    assert doc.text == "Alpha\nBeta"
    assert [(pl.char_start, pl.char_end) for pl in doc.lines] == [(0, 5), (6, 10)]
    assert doc.page_for_offset(0) == 1
    assert doc.page_for_offset(7) == 2


# tables


def test_internal_space_runs_count_as_column_gaps() -> None:
    assert count_internal_gaps("    Friday      6:45 a.m. -    12:00 midnight") == 2


def test_wide_x_gaps_between_fragments_count_as_column_gaps() -> None:
    merged = merge_visual_lines(
        [
            line("Fee", y=50, x0=72, x1=90),
            line("$100", y=50, x0=200, x1=230),
            line("Q1", y=50, x0=350),
        ]
    )
    assert merged[0].col_gaps == 2


def test_page_with_several_multi_column_lines_is_likely_table() -> None:
    table = [line("row", page=2, y=50 + 12 * i, col_gaps=2) for i in range(4)]
    prose = [line("prose", page=1, y=50 + 12 * i) for i in range(4)]
    assert likely_table_pages(prose + table) == [2]


def test_exhibit_prefixed_page_number_is_page_number() -> None:
    assert is_page_number(line("E - 12", y=780, x0=280, x1=310), A4)


def test_superscript_suffix_merges_into_its_line() -> None:
    merged = merge_visual_lines(
        [
            line("The commencement date will be 16", y=100.0, x0=72, x1=240, size=10.0),
            line("th", y=97.5, x0=240.5, x1=246, size=6.0),
            line("June 2004.", y=100.0, x0=248, x1=300, size=10.0),
        ]
    )
    assert [m.text for m in merged] == ["The commencement date will be 16th June 2004."]


def test_legend_only_ever_seen_at_page_bottoms_is_flagged_even_if_rare() -> None:
    legend = "***** CONFIDENTIAL TREATMENT REQUESTED"
    pages = []
    for n in range(1, 21):
        body = [
            f"clause {n} line {k} with distinct words {'abcdefghijklmnopqrstu'[n]}"
            for k in range(6)
        ]
        pages.append(_page(n, body, footer=legend if n in (2, 3, 9, 14) else None))
    lines = [ln for p in pages for ln in p]
    flagged = {lines[i].text for i in find_running_lines(lines, page_count=20)}
    assert flagged == {legend}


def test_spacing_after_a_leading_number_is_not_a_column_gap() -> None:
    assert count_internal_gaps("II.    TERM AND RENEWAL") == 0
    assert count_internal_gaps("    1.    You have complied with the provisions") == 0
    assert count_internal_gaps("(a)    Fees      $100") == 1


def test_merged_line_keeps_cells_split_at_column_gaps() -> None:
    merged = merge_visual_lines(
        [
            line("Number of active", y=50, x0=72, x1=160, cells=("Number of active",)),
            line("accounts", y=50, x0=163, x1=210, cells=("accounts",)),
            line("1,000", y=50, x0=420, x1=450, cells=("1,000",)),
            line("$ 4.00", y=50, x0=490, x1=520, cells=("$ 4.00",)),
        ]
    )
    assert merged[0].cells == ("Number of active accounts", "1,000", "$ 4.00")


def test_fixed_width_cells_split_at_space_runs_but_not_after_a_label() -> None:
    assert cells_of("    Friday      6:45 a.m. -    12:00 midnight") == (
        "Friday",
        "6:45 a.m. -",
        "12:00 midnight",
    )
    assert cells_of("II.    TERM AND RENEWAL") == ("II. TERM AND RENEWAL",)


def test_gap_after_a_number_fragment_is_not_a_column_gap() -> None:
    merged = merge_visual_lines(
        [
            line("6.4", y=50, x0=72, x1=86),
            line("On the termination of this Agreement", y=50, x0=130, x1=400),
        ]
    )
    assert merged[0].col_gaps == 0
    assert merged[0].cells == ("6.4 On the termination of this Agreement",)


def test_gap_after_a_bare_number_fragment_is_not_a_column_gap() -> None:
    merged = merge_visual_lines(
        [
            line("2", y=50, x0=72, x1=78),
            line('A "Severity Level 2" Problem is one', y=50, x0=110, x1=400),
        ]
    )
    assert merged[0].col_gaps == 0


def test_numeric_first_column_in_a_table_still_counts_as_a_column() -> None:
    merged = merge_visual_lines(
        [line("4", y=50, x0=420, x1=426), line("Below", y=50, x0=500, x1=530)]
    )
    assert merged[0].col_gaps == 1
    assert count_internal_gaps("3      Next business day      Next business day") == 2
