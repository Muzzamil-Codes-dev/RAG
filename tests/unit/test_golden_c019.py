"""C019 eLandia / Datec network management outsourcing agreement (60 pages).

Three-line running footer ("Commercial in Confidence / Page N / May 2004", the title, and
on redacted pages a confidentiality legend), a grouped table of contents on pages 6-9,
unnumbered group headings instead of top-level numbers, lowercase-led sub-clauses,
a duplicated source number (2.2.3), restarted (a) lists, "1." lists under 8.5, roman
"i." lists, superscript ordinals (16th), [*****] redactions, and Schedules A-E.

Expectations were read from the rendered PDF pages, not from parser output. Schedule
pages are mostly tables, which this parser does not handle yet, so counts cover the
numbered body on pages 10-40.
"""

from tests.unit.golden import PAGE_NUMBER_LINE, clause, parse, squash

CID = "C019"


def body_numbered() -> list[str]:
    _, r = parse(CID)
    return [
        c.clause_id
        for c in r.clauses
        if c.number is not None
        and 10 <= c.page_start <= 40
        and not c.clause_id.startswith(f"{CID}:Schedule")
    ]


def test_numbered_body_clause_count() -> None:
    # Sections 1-20 with all (a)/(i)/(A)/i./1. items, counted page by page.
    assert len(body_numbered()) == 369


def test_table_of_contents_produces_no_clauses() -> None:
    _, r = parse(CID)
    assert not [c for c in r.clauses if c.number is not None and 6 <= c.page_start <= 9]


def test_schedules_are_top_level_branches() -> None:
    _, r = parse(CID)
    schedules = [
        c for c in r.clauses if c.parent_id is None and c.clause_id.startswith(f"{CID}:Schedule")
    ]
    assert [(c.clause_id, c.page_start) for c in schedules] == [
        (f"{CID}:ScheduleA", 42),
        (f"{CID}:ScheduleB", 45),
        (f"{CID}:ScheduleC", 50),
        (f"{CID}:ScheduleD", 51),
        (f"{CID}:ScheduleE", 55),
    ]


def test_headings() -> None:
    assert clause(CID, "1.1").heading == "Introduction"
    assert (
        clause(CID, "2.10").heading == "Technology (Equipment) Refresh Planning And Implementation"
    )
    assert clause(CID, "14.3").heading == "Termination By BSP For Convenience"
    assert clause(CID, "2.2.3~2").heading == "Floor Space"  # the source repeats 2.2.3


def test_awkward_numbering() -> None:
    ids = {c.clause_id for c in parse(CID)[1].clauses}
    assert f"{CID}:2.11.1" in ids  # "2.11.1 monitor, measure..." starts lowercase
    assert f"{CID}:2.9.10" in ids  # "2.9.10provide" has no space
    assert {f"{CID}:8.5({n})" for n in range(1, 5)} <= ids  # "1." - "4." under 8.5
    assert {f"{CID}:7.2({n})" for n in ("i", "ii", "iii", "iv", "v", "vi")} <= ids
    assert f"{CID}:2.1(a)~2" in ids  # (a) list restarts after an intro sentence
    assert clause(CID, "15.1(c)(i)(B)").parent_id == f"{CID}:15.1(c)(i)"


def test_term_clause_with_superscripts() -> None:
    assert squash(clause(CID, "1.4").text) == (
        "1.4 Contract Term The commencement date for this contract will be 16th June 2004. "
        "The initial term of the contracted agreement is 5 years from the commencement date. "
        "The BSP then have the option to renew the agreement for another 5 years subject to any "
        "restructuring of the agreement as required by the parties. Either party may advise the "
        "other of the impending expiry of the then current term, generally in accordance with "
        "section 14 ."
    )


def test_termination_for_convenience_text() -> None:
    assert squash(clause(CID, "14.3").text) == (
        "14.3 Termination By BSP For Convenience The BSP may terminate the whole or any part of "
        "this agreement for convenience at any time by giving Datec at least 6 months prior "
        "written notice."
    )


def test_governing_law_text() -> None:
    assert squash(clause(CID, "18.3").text) == (
        "18.3 Governing Law This agreement will be construed in accordance with the laws of "
        "Papua New Guinea and the parties submit to the non-exclusive jurisdiction of the "
        "National Court of Papua New Guinea."
    )


def test_page_spans() -> None:
    assert (clause(CID, "2.2.3").page_start, clause(CID, "2.2.3").page_end) == (11, 11)
    assert (clause(CID, "2.3.3").page_start, clause(CID, "2.3.3").page_end) == (12, 12)
    assert (clause(CID, "2.22(b)(ix)").page_start, clause(CID, "2.22(b)(ix)").page_end) == (24, 24)
    # 2.24 runs from page 24 into the redacted router list on page 25.
    assert (clause(CID, "2.24").page_start, clause(CID, "2.24").page_end) == (24, 25)


def test_redactions_are_flagged() -> None:
    assert clause(CID, "2.24").is_redacted
    assert not clause(CID, "14.3").is_redacted


def test_no_header_footer_or_legend_leaks() -> None:
    for c in parse(CID)[1].clauses:
        lines = c.text.splitlines()
        assert "Commercial in Confidence" not in c.text, c.clause_id
        assert "Network Management Outsourcing Agreement" not in lines, c.clause_id
        assert "***** CONFIDENTIAL TREATMENT REQUESTED" not in c.text, c.clause_id
        assert not any(PAGE_NUMBER_LINE.match(line) for line in lines), c.clause_id
