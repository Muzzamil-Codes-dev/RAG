import json
import sqlite3

from contract_intel.ingestion.pipeline import parse_contract
from contract_intel.storage.repository import ContractRepository
from tests.unit.golden import FIXTURES


def test_parse_contract_produces_consistent_records() -> None:
    parsed = parse_contract("C016", FIXTURES / "C016.pdf", contract_type="outsourcing")

    assert parsed.contract.contract_id == "C016"
    assert parsed.contract.page_count == 19
    assert parsed.contract.title == "OUTSOURCING AGREEMENT"
    assert [d.role for d in parsed.documents] == ["base"]
    assert {c.document_id for c in parsed.clauses} == {"C016:base"}
    ids = {c.clause_id for c in parsed.clauses}
    assert all(d.source_clause_id in ids for d in parsed.definitions)
    assert parsed.table_pages == [15, 17, 18, 19]  # 15: two-column signature block
    assert 0.8 < parsed.numbered_share < 1.0


def test_parsed_contract_round_trips_through_json_and_sqlite() -> None:
    parsed = parse_contract("C016", FIXTURES / "C016.pdf", contract_type="outsourcing")

    payload = json.loads(json.dumps(parsed.to_json()))
    assert len(payload["clauses"]) == len(parsed.clauses)
    assert payload["stats"]["table_pages"] == [15, 17, 18, 19]

    repo = ContractRepository(sqlite3.connect(":memory:"))
    repo.create_schema()
    parsed.save(repo)
    assert repo.get_clauses("C016") == parsed.clauses
    assert repo.get_definitions("C016") == parsed.definitions


def test_parse_output_carries_parser_version_and_length_diagnostics() -> None:
    from contract_intel.ingestion.version import PARSER_VERSION

    parsed = parse_contract("C016", FIXTURES / "C016.pdf", contract_type="outsourcing")
    payload = parsed.to_json()
    assert payload["parser_version"] == PARSER_VERSION
    assert payload["stats"]["max_clause_length"] == max(len(c.text) for c in parsed.clauses)
    assert payload["stats"]["long_clauses"] == [
        {
            "clause_id": c.clause_id,
            "length": len(c.text),
            "page_start": c.page_start,
            "page_end": c.page_end,
        }
        for c in parsed.clauses
        if len(c.text) > 4000
    ]
