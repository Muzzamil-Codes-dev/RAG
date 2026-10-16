"""C014 E.piphany / HSNS outsourcing agreement: Exhibit A order form.

Exhibit A numbers its sections "1.0 ORDER FORM EFFECTIVE DATE", "2.0 LICENSED
APPLICATIONS", "3.0 DEVELOPMENT LICENSE FEES ...", "4.0. ADDITIONAL FEES" (with 4.1 and
4.2), "5.0. TERM", "6.0 ANNUAL MAINTENANCE FEES", then "7. DESIGNATED SYSTEM" and
"8. NOTICES". A trailing ".0" is the top-level number written with a zero; before the fix
1.0, 2.0, 4.0, 5.0 and 6.0 were dropped and the annual maintenance fee schedule (G0 Q143)
sat inside 4.2 LEAD SHARING FEES.

Expectations were read from the PDF text (physical pages 9-10), not from parser output.
"""

from tests.unit.golden import clause, parse, squash

CID = "C014"


def exhibit_a_sections() -> list[str]:
    _, r = parse(CID)
    return [
        c.clause_id
        for c in r.clauses
        if c.parent_id == f"{CID}:ExhibitA" and c.number is not None and c.node_type == "clause"
    ]


def test_exhibit_a_top_level_sections_in_order() -> None:
    expected = ["1.0", "2.0", "3.0", "4.0", "5.0", "6.0", "7", "8"]
    assert exhibit_a_sections() == [f"{CID}:ExhibitA/{n}" for n in expected]


def test_point_zero_sections_keep_their_written_numbers_and_headings() -> None:
    assert clause(CID, "ExhibitA/6.0").number == "6.0"
    assert clause(CID, "ExhibitA/6.0").heading == "ANNUAL MAINTENANCE FEES"
    assert clause(CID, "ExhibitA/4.0").heading == "ADDITIONAL FEES"


def test_sub_sections_hang_under_their_point_zero_parent() -> None:
    assert clause(CID, "ExhibitA/4.1").parent_id == f"{CID}:ExhibitA/4.0"
    assert clause(CID, "ExhibitA/4.2").parent_id == f"{CID}:ExhibitA/4.0"
    assert clause(CID, "ExhibitA/3.0(a)").parent_id == f"{CID}:ExhibitA/3.0"


def test_maintenance_fee_schedule_belongs_to_6_0_not_4_2() -> None:
    year2 = "YEAR 2 $50,710.00 due and payable in four (4) equal quarterly installments"
    assert year2 in squash(clause(CID, "ExhibitA/6.0").text)
    assert "YEAR 2" not in clause(CID, "ExhibitA/4.2").text
    assert squash(clause(CID, "ExhibitA/5.0").text).startswith(
        "5.0. TERM. This Agreement shall have an initial term of three (3) years."
    )
