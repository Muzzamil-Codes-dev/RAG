"""C008 technical maintenance: expectations read from PDF pages 1, 2 and 4.

Covers parentage, cross-page clauses, notice, liability, governing law and definitions.
No expectations were copied from parsed contract output.
"""

from contract_intel.ingestion.definitions import extract_definitions
from tests.unit.golden import clause, parse, squash

CID = "C008"


def test_notice_clause_text_and_parent() -> None:
    c = clause(CID, "2(d)")
    assert c.parent_id == f"{CID}:2"
    assert (c.page_start, c.page_end) == (2, 2)
    assert squash(c.text) == (
        "(d) Customer, upon thirty days prior written notice, may cancel this Agreement at the "
        "end of the Initial Term and thereafter on each anniversary of the end of the Initial "
        "Term. MMMW may cancel this Agreement if the Customer does not remit payment according "
        "to the terms of MMMW's invoice."
    )


def test_support_plan_continues_across_physical_pages() -> None:
    c = clause(CID, "2(b)")
    assert (c.page_start, c.page_end) == (1, 2)
    assert "TECHNICAL SUPPORT RETAINER is a Support Plan" in squash(c.text)
    assert squash(c.text).endswith("Technical Support Retainer.")


def test_liability_cap_and_governing_law() -> None:
    c = clause(CID, "9(a)")
    assert c.parent_id == f"{CID}:9" and c.page_start == 4
    assert squash(c.text).endswith(
        "MMMW's entire liability shall be the Customer's actual, direct damages such as would "
        "be provided in a court of law, not to exceed the charge for service for the item that "
        "caused the damages."
    )
    assert squash(clause(CID, "10(d)").text) == (
        "(d) This Agreement shall be interpreted in accordance with the laws "
        "of the State of Indiana."
    )


def test_definition_styles_from_first_page() -> None:
    definitions = extract_definitions(parse(CID)[1].clauses)
    assert {"MMMW", "Customer", "Maintenance", "Effective Date"} <= {d.term for d in definitions}
    maintenance = next(d for d in definitions if d.term == "Maintenance")
    assert maintenance.source_clause_id == f"{CID}:1(b)"
    assert maintenance.definition_text == (
        "the services involved in maintenance of equipment already purchased."
    )
