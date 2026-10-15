"""C016 Ferroglobe outsourcing agreement (translated; numbers are separate PDF fragments).

Expectations were read from the rendered PDF pages, not from parser output.
Annexes 2-4 (pages 17-19) are tables, which this parser does not handle yet, so counts
cover the preamble, the numbered body (pages 2-15) and Annex 1.
"""

from tests.unit.golden import PAGE_NUMBER_LINE, clause, parse, squash

CID = "C016"


def body() -> list[str]:
    _, r = parse(CID)
    return [
        c.clause_id
        for c in r.clauses
        if c.number is not None and not c.clause_id.startswith(f"{CID}:Annex")
    ]


def test_numbered_body_clause_count() -> None:
    # 1.-18. with all sub-levels, counted page by page from the PDF.
    assert len(body()) == 163


def test_annexes_are_top_level_branches() -> None:
    annexes = [
        c for c in parse(CID)[1].clauses if c.clause_id in {f"{CID}:Annex{n}" for n in range(1, 5)}
    ]
    assert [(c.page_start, c.parent_id, c.level) for c in annexes] == [
        (16, None, 1),
        (17, None, 1),
        (18, None, 1),
        (19, None, 1),
    ]
    assert clause(CID, "Annex1").heading == "ANNEX 1: DEFINITIONS"


def test_preamble_paragraphs() -> None:
    _, r = parse(CID)
    preamble = [c for c in r.clauses if c.page_start == 1]
    assert len(preamble) == 7
    assert all(c.number is None for c in preamble)


def test_annex_1_definition_paragraphs() -> None:
    # The intro sentence sits directly under the heading (no paragraph gap), so it stays in
    # the annex node's own text; each of the 9 bold-term definitions is its own paragraph.
    _, r = parse(CID)
    children = [c for c in r.clauses if c.parent_id == f"{CID}:Annex1"]
    assert len(children) == 9
    assert "The following definitions apply" in clause(CID, "Annex1").text
    assert squash(children[-1].text) == (
        "Data: The data or information belonging to the Customer saved on magnetic support or "
        "others, and that is subject to computer treatment."
    )


def test_numbers_and_headings() -> None:
    assert (clause(CID, "1").number, clause(CID, "1").heading) == ("1.", "RECORDINGS")
    assert clause(CID, "3.2").heading == "SERVERS"
    assert clause(CID, "5.5.1").heading == "EIT STAFF"
    assert clause(CID, "9.1").heading == "Solution\u2019s Adequacy"
    assert clause(CID, "3.1.3").number == "3.1.3."


def test_deep_and_skipped_levels_nest_correctly() -> None:
    assert clause(CID, "11.1.1.2").parent_id == f"{CID}:11.1.1"
    assert clause(CID, "12.2.1.1").parent_id == f"{CID}:12.2"  # 12.2.1 does not exist
    assert clause(CID, "5.5.1.1").level == 4


def test_stray_embedded_numbers_do_not_create_clauses() -> None:
    # 11.2.2 and 11.2.3 begin with leftover "10.2.2." / "10.2.3." in the source.
    ids = {c.clause_id for c in parse(CID)[1].clauses}
    assert f"{CID}:10.2.2" not in ids
    assert squash(clause(CID, "11.2.3").text) == (
        "11.2.3. 10.2.3. EIT will not be held responsible if a Customer\u2019s user uses an "
        "access code and password of a third party."
    )


def test_liability_cap_clause_text() -> None:
    assert squash(clause(CID, "10.3").text) == (
        "10.3. The liability of EIT will be limited to a value equal to contractual value as "
        "per clause 7.1 and will not exceed this value."
    )


def test_duration_clause_text() -> None:
    assert squash(clause(CID, "13.2").text) == (
        "13.2. The Agreement rests, for all that, cancellable at any time by any of the parties "
        "before the expiry date of the Agreement or any of its renewals, upon three months "
        "prior written notice."
    )


def test_governing_law_clause_text() -> None:
    assert squash(clause(CID, "17.1").text) == (
        "17.1. This Agreement shall be governed by, and construed in accordance with the "
        "laws of Spain."
    )


def test_page_spans() -> None:
    assert (clause(CID, "3.3.10").page_start, clause(CID, "3.3.10").page_end) == (5, 5)
    assert (clause(CID, "13.2").page_start, clause(CID, "13.2").page_end) == (13, 13)
    assert clause(CID, "18").page_start == 15


def test_no_header_footer_or_page_number_leaks() -> None:
    for c in parse(CID)[1].clauses:
        assert "Source: FERROGLOBE" not in c.text, c.clause_id
        assert not any(PAGE_NUMBER_LINE.match(line) for line in c.text.splitlines()), c.clause_id
