import pytest
from pydantic import ValidationError

from contract_intel.domain.models import (
    Clause,
    Contract,
    Definition,
    Document,
    numbered_clause_id,
    paragraph_clause_id,
)


def make_clause(**overrides: object) -> Clause:
    fields: dict[str, object] = {
        "clause_id": "C014:14.2",
        "document_id": "C014:base",
        "contract_id": "C014",
        "number": "14.2",
        "heading": "Notices",
        "heading_path": ["14 Termination", "14.2 Notices"],
        "parent_id": "C014:14",
        "level": 2,
        "text": "Either party may terminate on thirty (30) days notice.",
        "page_start": 5,
        "page_end": 5,
        "char_start": 100,
        "char_end": 155,
        "is_redacted": False,
    }
    fields.update(overrides)
    return Clause.model_validate(fields)


def test_numbered_clause_id_joins_contract_and_key() -> None:
    assert numbered_clause_id("C014", "14.2") == "C014:14.2"


def test_numbered_clause_id_strips_spaces_from_key() -> None:
    assert numbered_clause_id("C014", "Article IV") == "C014:ArticleIV"


def test_paragraph_clause_id_is_zero_padded() -> None:
    assert paragraph_clause_id("C014", 37) == "C014:p0037"


def test_clause_rejects_page_end_before_page_start() -> None:
    with pytest.raises(ValidationError):
        make_clause(page_start=6, page_end=5)


def test_clause_rejects_char_end_before_char_start() -> None:
    with pytest.raises(ValidationError):
        make_clause(char_start=200, char_end=100)


def test_clause_id_must_belong_to_its_contract() -> None:
    with pytest.raises(ValidationError):
        make_clause(clause_id="C015:14.2")


def test_document_role_is_restricted() -> None:
    with pytest.raises(ValidationError):
        Document(document_id="C014:x", contract_id="C014", role="appendix")


def test_models_accept_nullable_fields() -> None:
    Contract(
        contract_id="C014",
        title="Outsourcing Agreement",
        counterparty=None,
        contract_type="outsourcing",
        source_file="C014.pdf",
        page_count=12,
    )
    Document(document_id="C014:base", contract_id="C014", role="base")
    Definition(
        contract_id="C014",
        term="Services",
        definition_text="the services",
        source_clause_id="C014:1.1",
    )
    assert make_clause(number=None, heading=None, parent_id=None).number is None
