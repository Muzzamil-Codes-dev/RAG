from contract_intel.domain.models import Clause
from contract_intel.ingestion.definitions import extract_definitions

LQ, RQ = "“", "”"


def clause(text: str, clause_id: str = "C001:1.1") -> Clause:
    return Clause(
        clause_id=clause_id,
        document_id="C001:base",
        contract_id="C001",
        number=None,
        heading=None,
        heading_path=[],
        parent_id=None,
        level=1,
        text=text,
        page_start=1,
        page_end=1,
        char_start=0,
        char_end=len(text),
        is_redacted=False,
    )


def defs(*texts: str) -> list[tuple[str, str, str]]:
    clauses = [clause(t, f"C001:{i}") for i, t in enumerate(texts, start=1)]
    return [(d.term, d.definition_text, d.source_clause_id) for d in extract_definitions(clauses)]


def test_means_definition() -> None:
    assert defs('1.1 "Product" means the goods listed in Schedule 1. Other text.') == [
        ("Product", "the goods listed in Schedule 1.", "C001:1")
    ]


def test_shall_mean_with_curly_quotes_ends_at_semicolon() -> None:
    assert defs(f"{LQ}Effective Date{RQ} shall mean the date first written above; and") == [
        ("Effective Date", "the date first written above;", "C001:1")
    ]


def test_definition_wrapped_over_lines_is_joined() -> None:
    assert defs('"Term" means\nthe period of five years.') == [
        ("Term", "the period of five years.", "C001:1")
    ]


def test_has_the_meaning_is_kept_in_text() -> None:
    assert defs('"Fees" has the meaning set forth in Section 8.') == [
        ("Fees", "has the meaning set forth in Section 8.", "C001:1")
    ]


def test_dash_style_definition() -> None:
    text = '(xvi) "SUB ASSEMBLY LEAD TIME" - The maximum agreed time for completion.'
    assert defs(text) == [
        ("SUB ASSEMBLY LEAD TIME", "The maximum agreed time for completion.", "C001:1")
    ]


def test_parenthetical_the_definition_keeps_preceding_context() -> None:
    text = f"This Agreement is made between Acme Ltd (the {LQ}Supplier{RQ}) and Beta Inc."
    [(term, definition, _)] = defs(text)
    assert term == "Supplier"
    assert definition == "This Agreement is made between Acme Ltd"


def test_hereinafter_variants() -> None:
    text = (
        'NICE Systems Ltd (hereinafter "NICE") and Flextronics '
        '(hereinafter referred to as "Contractor").'
    )
    assert [d[0] for d in defs(text)] == ["NICE", "Contractor"]


def test_bare_parenthetical_quote() -> None:
    assert [d[0] for d in defs('Kubient Inc. ("Kubient") agrees.')] == ["Kubient"]


def test_quoted_words_that_are_not_definitions_are_ignored() -> None:
    assert defs('The words "including" and "include" are not limiting.') == []


def test_same_term_twice_in_one_clause_is_kept_once() -> None:
    text = '"Services" means support. "Services" means support again.'
    assert len(defs(text)) == 1


def test_same_term_in_two_clauses_is_kept_for_each() -> None:
    result = defs('"Services" means support.', '"Services" means maintenance.')
    assert [d[2] for d in result] == ["C001:1", "C001:2"]


def test_article_inside_quotes_is_dropped_from_term() -> None:
    text = f"ORGANIC PREPARATIONS INC. ({LQ}the Manufacturer{RQ}) of one part"
    assert [d[0] for d in defs(text)] == ["Manufacturer"]


def test_truncated_context_starts_at_a_word_boundary() -> None:
    text = "x" * 50 + " " + "abcdefg " * 50 + '("Party")'
    [(_, definition, _)] = defs(text)
    assert definition.startswith("abcdefg")
