from contract_intel.ingestion.clause_tree import build_clause_tree
from contract_intel.ingestion.extract import Line, build_text
from contract_intel.ingestion.tables import find_table_regions, render_rows, table_rows


def line(
    text: str,
    y: float,
    gaps: int = 0,
    page: int = 1,
    table: int | None = None,
    cells: tuple[str, ...] = (),
) -> Line:
    return Line(
        page=page,
        x0=72,
        y0=y,
        x1=540,
        y1=y + 10,
        text=text,
        col_gaps=gaps,
        table=table,
        cells=cells,
    )


# find_table_regions


def test_run_of_multi_column_lines_is_a_region() -> None:
    lines = [line("Prose before the table.", 50)]
    lines += [line(f"Item {k} 1,000 $ 4.00", 62 + 12 * k, gaps=2) for k in range(4)]
    lines += [line("Prose after the table.", 120)]
    assert find_table_regions(lines) == [[1, 2, 3, 4]]


def test_section_rows_without_gaps_inside_a_table_stay_in_it() -> None:
    lines = [line("Fee A 1 $1", 50, 1), line("Fee B 2 $2", 62, 1), line("Escheatment Services", 74),
             line("Fee C 3 $3", 86, 1), line("Fee D 4 $4", 98, 1)]  # fmt: skip
    assert find_table_regions(lines) == [[0, 1, 2, 3, 4]]


def test_two_gapped_lines_are_not_a_table() -> None:
    lines = [line("Name   Title", 50, 1), line("Smith   CEO", 62, 1), line("Prose.", 74)]
    assert find_table_regions(lines) == []


def test_regions_do_not_cross_pages() -> None:
    lines = [line(f"r{k} a $1", 50 + 12 * k, 1, page=1) for k in range(3)]
    lines += [line(f"s{k} b $2", 50 + 12 * k, 1, page=2) for k in range(3)]
    assert find_table_regions(lines) == [[0, 1, 2], [3, 4, 5]]


# render_rows


def test_rows_render_as_header_value_pairs() -> None:
    rows = render_rows(["Service", "Allowance", "Fee"], [["Active accounts", "1,000", "$ 4.00"]])
    assert rows == ["Service: Active accounts | Allowance: 1,000 | Fee: $ 4.00"]


def test_empty_cells_and_headers_are_skipped() -> None:
    rows = render_rows(["", "Fee"], [["IPO Services", ""], ["Full Fast Closing", "$2,500.00"]])
    assert rows == ["IPO Services", "Full Fast Closing | Fee: $2,500.00"]


def test_rows_without_header_join_cells() -> None:
    assert render_rows(None, [["Lists, per name listed", "$0.05"]]) == [
        "Lists, per name listed | $0.05"
    ]


# clause tree


def test_table_lines_become_one_table_node_under_the_clause() -> None:
    lines = [
        line("4. Fees. The fees are:", 50),
        line("1. Setup | Fee: $100", 62, table=0),
        line("2. Monthly | Fee: $50", 74, table=0),
        line("5. Term. One year.", 100),
    ]
    r = build_clause_tree("C001", build_text(lines, page_count=1))
    assert [(c.clause_id, c.node_type) for c in r.clauses] == [
        ("C001:4", "clause"),
        ("C001:4/table1", "table"),
        ("C001:5", "clause"),
    ]
    table = r.clauses[1]
    assert table.parent_id == "C001:4" and table.number is None
    assert table.text == "1. Setup | Fee: $100\n2. Monthly | Fee: $50"


def test_text_after_a_table_starts_a_new_paragraph_not_part_of_the_table() -> None:
    lines = [
        line("4. Fees. The fees are:", 50),
        line("Setup | Fee: $100", 62, table=0),
        line("Fees are payable monthly.", 90),
        line("5. Term.", 102),
    ]
    r = build_clause_tree("C001", build_text(lines, page_count=1))
    assert [c.node_type for c in r.clauses] == ["clause", "table", "paragraph", "clause"]
    assert r.clauses[2].parent_id == "C001:4"


def test_unnumbered_nodes_are_paragraphs() -> None:
    r = build_clause_tree("C001", build_text([line("SUPPLY AGREEMENT", 50)], page_count=1))
    assert r.clauses[0].node_type == "paragraph"


# table_rows


def test_top_row_without_figures_names_the_cells_of_same_width_rows() -> None:
    rows = [
        line(
            "Name Functionality Priority",
            50,
            2,
            cells=("Name of Servers", "Functionality", "Priority"),
        ),
        line("ERP Management High", 62, 2, cells=("ERP Ges-indus", "Management of flow", "High")),
        line(
            "SMTP Transmission High", 74, 2, cells=("SMTP.EIT.ES", "Transmission of mail", "High")
        ),
        line("Note: all central", 86),
    ]
    assert table_rows(rows) == [
        "Name of Servers | Functionality | Priority",
        "Name of Servers: ERP Ges-indus | Functionality: Management of flow | Priority: High",
        "Name of Servers: SMTP.EIT.ES | Functionality: Transmission of mail | Priority: High",
        "Note: all central",
    ]


def test_section_row_on_top_is_not_a_header() -> None:
    rows = [
        line(
            "Annual Compliance Services Included",
            50,
            1,
            cells=("Annual Compliance Services", "Included"),
        ),
        line(
            "Annual Surety Fee Waived", 62, 1, cells=("Annual Surety Fee", "Waived upon Enrollment")
        ),
        line("Lists $0.05", 74, 1, cells=("Lists, per name listed", "$0.05")),
    ]
    assert table_rows(rows) == [
        "Annual Compliance Services | Included",
        "Annual Surety Fee | Waived upon Enrollment",
        "Lists, per name listed | $0.05",
    ]


def test_top_row_ending_in_colon_is_not_a_header() -> None:
    rows = [
        line("Issues Covered: Common", 50, 1, cells=("Issues Covered:", "Common")),
        line("Full Fast Closing $2,500.00", 62, 1, cells=("Full Fast Closing", "$2,500.00")),
        line("Stock Transfer $ 18,000.00", 74, 1, cells=("Stock Transfer", "$ 18,000.00")),
    ]
    assert table_rows(rows)[1] == "Full Fast Closing | $2,500.00"


def test_indented_sub_items_inside_a_table_stay_in_it() -> None:
    def at(text: str, y: float, gaps: int, x0: float) -> Line:
        return Line(page=1, x0=x0, y0=y, x1=540, y1=y + 10, text=text, col_gaps=gaps)

    lines = [
        at("Full Fast Closing $2,500.00", 50, 1, 70),
        at("Stock Transfer $18,000.00", 62, 1, 70),
    ]
    lines += [at(f"Sub-service {k}", 74 + 12 * k, 0, 97) for k in range(6)]
    lines += [
        at("Investment Plan Per Agreement", 146, 1, 70),
        at("Out-of-Pocket Billed", 158, 1, 70),
    ]
    assert find_table_regions(lines) == [list(range(10))]


def test_unindented_prose_still_ends_a_table() -> None:
    def at(text: str, y: float, gaps: int, x0: float) -> Line:
        return Line(page=1, x0=x0, y0=y, x1=540, y1=y + 10, text=text, col_gaps=gaps)

    lines = [at(f"Fee {k} $1", 50 + 12 * k, 1, 70) for k in range(3)]
    lines += [at(f"Prose line {k}", 86 + 12 * k, 0, 70) for k in range(4)]
    lines += [at(f"Fee {k} $2", 140 + 12 * k, 1, 70) for k in range(3)]
    assert find_table_regions(lines) == [[0, 1, 2], [7, 8, 9]]


def test_region_never_swallows_an_exhibit_label() -> None:
    lines = [line(f"Name {k} Title", 50 + 12 * k, 1) for k in range(3)]
    lines += [line("Schedule A: Equipment List", 90, 1)] + [
        line(f"Site {k} Cisco", 102 + 12 * k, 1) for k in range(3)
    ]
    assert find_table_regions(lines) == [[0, 1, 2], [4, 5, 6]]


def test_rows_continuing_a_numbered_table_stay_in_it() -> None:
    lines = [
        line("Level Time to Respond Escalation Time", 50, 2),
        line("1 2 hours 3 hours", 62, 1),
        line("2 3 hours 4 hours", 74, 1),
        line("3 Next business day Next business day", 86),
        line("4 Next business day Next business day", 98),
        line("1(c). Severity Definitions", 110),
    ]
    assert find_table_regions(lines) == [[0, 1, 2, 3, 4]]
