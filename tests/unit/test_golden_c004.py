"""C004 Agape supply agreement: expectations read from PDF pages 2 and 3.

Covers decimal hierarchy, multi-sentence renewal and single-quoted party aliases.
No expectations were copied from parsed contract output.
"""

from contract_intel.ingestion.definitions import extract_definitions
from tests.unit.golden import clause, parse, squash

CID = "C004"


def test_term_and_renewal_text_and_pages() -> None:
    assert squash(clause(CID, "1.2").text) == (
        "1.2 Term This agreement is for a term of ten (10) years."
    )
    renewal = clause(CID, "1.3")
    assert squash(renewal.text) == (
        "1.3 Renewal This agreement will be automatically renewed at the end of every ten (10) "
        "year term, with each subsequent term of renewal being for a ten (10) year term. "
        "A six (6) months notice must be given by either party of their intention to terminate "
        "relations due to any reason other than breach of this agreement."
    )
    assert renewal.parent_id == f"{CID}:1"
    assert (renewal.page_start, renewal.page_end) == (2, 2)


def test_manufacturer_obligations_keep_all_sentences() -> None:
    c = clause(CID, "3.1")
    assert c.parent_id == f"{CID}:3" and c.page_start == 3
    assert squash(c.text) == (
        "3.1 Compliance with Local Laws and Regulations The Manufacturer covenants that it is "
        "and will remain for the term of this agreement in compliance with any and all Local "
        "Laws and Regulations. This includes without limitation laws relating to business "
        "practice, workplace relations, safety and taxation."
    )


def test_single_quoted_party_terms_are_recognised() -> None:
    definitions = extract_definitions(parse(CID)[1].clauses)
    assert {"Manufacturer", "Customer"} <= {d.term for d in definitions}
    assert all(d.source_clause_id.startswith(f"{CID}:") for d in definitions)
