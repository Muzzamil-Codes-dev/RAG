"""C018 NICE / Flextronics manufacturing outsourcing agreement.

Fixed-width text with the original typed page numbers embedded mid-page, lettered
top-level sections (A. B. C.) with roman items, decimal sections up to four levels,
inserted sections (9A, 12.3A, 12.4A), an attached-letter item (3.4(A)), and gaps in the
source numbering ((xi) is followed by (xiv)). No appendices are attached.

Expectations were read from the rendered PDF pages, not from parser output.
"""

from tests.unit.golden import PAGE_NUMBER_LINE, clause, parse, squash

CID = "C018"


def test_clause_counts() -> None:
    _, r = parse(CID)
    numbered = [c for c in r.clauses if c.number is not None]
    # A (1+32), B (1+8), C (1+12) = 55; sections 1-17 incl. 9A, 3.4(A) and item lists = 187.
    assert len(numbered) == 242
    # 10 preamble paragraphs (EXHIBIT 4.5, title, parties, RECITALS, 5 WHEREAS, NOW THEREFORE)
    # plus the IN WITNESS WHEREOF paragraph, its two-column signature block (a table node,
    # page 26) and the "(Nice-Nice Flex ... Final)" line after it.
    assert len(r.clauses) == 255


def test_lettered_sections_are_top_level() -> None:
    for key, heading in (
        ("A", "DEFINITIONS"),
        ("B", "INTERPRETATIONS"),
        ("C", "APPENDICES AND SCHEDULES"),
    ):
        c = clause(CID, key)
        assert (c.parent_id, c.level, c.heading) == (None, 1, heading)
    assert clause(CID, "A(xxxii)").parent_id == f"{CID}:A"
    assert clause(CID, "C(xiv)").parent_id == f"{CID}:C"  # source skips (xii) and (xiii)


def test_numbers_and_headings() -> None:
    assert clause(CID, "1.2.3").heading == "RELOCATION"
    assert clause(CID, "1.2.1").heading == "OUTSOURCING TRANSITION"
    assert clause(CID, "7").heading == "[DELETED]"
    assert clause(CID, "17.11").heading == "LAW AND JURISDICTION"
    assert clause(CID, "5.3.5").number == "5.3.5"  # written without a trailing dot
    assert clause(CID, "3.4(A)").number == "3.4(A)"


def test_hierarchy_follows_numbering() -> None:
    assert clause(CID, "1.2.2").parent_id == f"{CID}:1.2"
    assert clause(CID, "3.4(A)").parent_id == f"{CID}:3.4"
    assert clause(CID, "3.4(A)(iii)").parent_id == f"{CID}:3.4(A)"
    assert clause(CID, "5.3.7(4)").parent_id == f"{CID}:5.3.7"
    assert clause(CID, "9A.2").parent_id == f"{CID}:9A"
    assert clause(CID, "12.3A").parent_id == f"{CID}:12"
    assert clause(CID, "17.9.4").level == 3


def test_wrapped_inline_enumerations_are_not_clauses() -> None:
    ids = {c.clause_id for c in parse(CID)[1].clauses}
    # 12.6 has "(ii) which is unassignable..." at a line start after an inline "(i)".
    assert f"{CID}:12.6(ii)" not in ids
    # 8.4.2 has "3. for amounts outstanding..." at a line start.
    assert f"{CID}:3~2" not in ids
    assert "3. for amounts outstanding" in squash(clause(CID, "8.4.2").text)


def test_liability_cap_clause_text() -> None:
    text = squash(clause(CID, "15.4").text)
    assert text.startswith(
        "15.4. Notwithstanding anything to the contrary contained herein or otherwise, "
        "Contractor's liability to NICE for any indirect, special, incidental, exemplary or "
        "consequential damages"
    )
    assert (
        "shall not exceed five million US dollars ($5,000,000) in the aggregate for all claims"
        in text
    )
    assert text.endswith("any applicable law which cannot be changed or waived by contract.")


def test_term_clause_text() -> None:
    assert squash(clause(CID, "16.1").text) == (
        "16.1. TERM AND TERMINATION. The initial term of this Agreement shall commence on the "
        'Effective Date and extend for three (3) years thereafter ("INITIAL TERM"), with an '
        'automatic renewal for an indefinite period of time ("EXTENDED TERM"), unless '
        "terminated by the parties according to Sections 16.2. or 16.3. herein."
    )


def test_governing_law_clause_text() -> None:
    assert squash(clause(CID, "17.11").text) == (
        "17.11. LAW AND JURISDICTION. This Agreement shall be governed by and construed in "
        "accordance with the laws of the state of Israel, without giving effect to choice of "
        "law rules."
    )


def test_page_spans() -> None:
    # 1.2.3 starts on PDF page 5 and continues after the embedded "8" page break.
    assert (clause(CID, "1.2.3").page_start, clause(CID, "1.2.3").page_end) == (5, 5)
    # 16.2 runs from the foot of page 22 to "forty-five (45) Days." on the same page.
    assert (clause(CID, "16.2").page_start, clause(CID, "16.2").page_end) == (22, 22)
    # 2.5 starts on page 7 and continues past the embedded "12" onto page 7's lower half.
    assert clause(CID, "2.5").page_start == 7
    # 8.2.2 starts on page 13 and continues on page 14.
    assert (clause(CID, "8.2.2").page_start, clause(CID, "8.2.2").page_end) == (13, 14)


def test_embedded_page_numbers_do_not_leak() -> None:
    for c in parse(CID)[1].clauses:
        assert not any(PAGE_NUMBER_LINE.match(line) for line in c.text.splitlines()), c.clause_id
    # 1.2.3's text runs straight across the embedded "8".
    assert "preparation of production lines that will be able to ensure" in squash(
        clause(CID, "1.2.3").text
    )
