"""C025 Blackstone / BNY Mellon transfer-agent agreement: Exhibit B fee schedule.

Pages 14-15 (B-1, B-2) hold one boxed fee table: label rows with right-aligned amounts,
indented sub-service rows without amounts, a mid-table "Allowance / Fee" sub-header,
and amounts wrapped over two lines ("Charged / to / broker", "See / Below").

Expectations were read from the rendered PDF pages, not from parser output.
"""

from tests.unit.golden import clause, parse

CID = "C025"


def rows() -> list[str]:
    return clause(CID, "ExhibitB/table1").text.split("\n")


def test_fee_schedule_is_one_table_node_under_exhibit_b() -> None:
    table = clause(CID, "ExhibitB/table1")
    assert table.node_type == "table"
    assert table.parent_id == f"{CID}:ExhibitB"
    assert (table.page_start, table.page_end) == (14, 15)


def test_no_numbered_clauses_come_from_the_table() -> None:
    _, r = parse(CID)
    on_fee_pages = [c for c in r.clauses if c.page_start in (14, 15) and c.number is not None]
    assert [c.clause_id for c in on_fee_pages] == [f"{CID}:ExhibitB"]  # no "4 Below" clauses


def test_amount_rows_keep_label_and_value_together() -> None:
    expected = [
        "Full Fast Closing (one-time)/Conversion | $2,500.00",
        "Stock Transfer Administration (Annual Fee, payable monthly) | $ 18,000.00",
        "Investment Plan Services | Per Separate Plan Agreement",
        "Out-of-Pocket Expenses | Billed as Incurred",
        "Annual Surety Fee | Waived upon Enrollment",
        "Customization of advices and statements (if requested) | $500.00",
        "Lists, per name listed | $0.05",
        "2nd Enclosure, per piece | $0.04",
        "Manual Inserting | By Appraisal",
    ]
    for row in expected:
        assert row in rows(), row


def test_allowance_rows_keep_both_figures_on_one_row() -> None:
    row = next(r for r in rows() if r.startswith("Number of active accounts maintained"))
    assert "1,000" in row and "4.00" in row


def test_indented_sub_services_stay_inside_the_table() -> None:
    for item in (
        "Account Maintenance Services",
        "Proxy and Annual Meeting Services (1 Common file)",
    ):
        assert item in rows()


def test_page_two_section_rows_continue_the_same_table() -> None:
    r = rows()
    assert r.index("Escheatment Services", r.index("Number of lists or labels | See")) > 0
    assert r[-1] == "Manual Inserting | By Appraisal"
