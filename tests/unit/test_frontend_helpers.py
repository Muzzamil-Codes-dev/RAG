"""Pure helpers behind the Streamlit demo (frontend/helpers.py); no UI is tested."""

import importlib.util
import sys
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("demo_helpers", Path("frontend/helpers.py"))
assert spec and spec.loader
helpers = importlib.util.module_from_spec(spec)
sys.modules["demo_helpers"] = helpers
spec.loader.exec_module(helpers)

RESPONSE = {
    "status": "answered",
    "answer": "Within 30 days.",
    "claims": [
        {
            "text": "Payable in 30 days.",
            "citations": [{"clause_id": "C001:5", "quote": "within thirty (30) days"}],
        }
    ],
    "missing_information": "",
    "route": "single",
    "retry_used": False,
    "abstained": False,
    "latency_ms": 1534.2,
    "closest_clauses": [],
    "clause_headings": {"C001:5": "5 Payment"},
    "versions": {
        "git_sha": "4eebe630cf795af4305251f2080ab26fdb7f945b",
        "index_version": "parser-2.1.0-97c83a58a642c5e9ff87b7deffb05510ce79",
        "models": {"generator": "gpt-4.1-2025-04-14", "embedding": "BAAI/bge-base-en-v1.5"},
    },
}


def test_only_dev_contracts_are_listed(tmp_path: Path) -> None:
    manifest = tmp_path / "manifest.csv"
    manifest.write_text(
        "contract_id,title,holdout\n"
        "C001,SUPPLY AGREEMENT,no\nC007,SECRET,yes\nC002,MAINTENANCE AGREEMENT,no\n",
        encoding="utf-8",
    )
    assert helpers.dev_contracts(manifest) == [
        ("C001", "SUPPLY AGREEMENT"),
        ("C002", "MAINTENANCE AGREEMENT"),
    ]


def test_real_manifest_lists_the_20_dev_contracts_and_no_holdout() -> None:
    ids = [c for c, _ in helpers.dev_contracts(Path("data/manifest.csv"))]
    assert len(ids) == 20 and not {"C007", "C011", "C015", "C022", "C024"} & set(ids)


def test_examples_are_three_per_mode_and_dev_only() -> None:
    ex = helpers.load_examples(Path("frontend/examples.json"))
    assert {m: len(v) for m, v in ex.items()} == {"single": 3, "compare": 3, "portfolio": 3}
    holdouts = {"C007", "C011", "C015", "C022", "C024"}
    assert not any(holdouts & set(e["contract_ids"]) for v in ex.values() for e in v)


@pytest.mark.parametrize(
    ("mode", "ids", "expected"),
    [
        ("single", ["C001"], ["C001"]),
        ("compare", ["C001", "C002"], ["C001", "C002"]),
        ("portfolio", [], []),
    ],
)
def test_payload_per_mode(mode: str, ids: list[str], expected: list[str]) -> None:
    assert helpers.build_payload(mode, " When? ", ids) == {
        "question": "When?",
        "contract_ids": expected,
    }


@pytest.mark.parametrize(
    ("mode", "question", "ids"),
    [("single", "Q?", []), ("compare", "Q?", ["C001", "C001"]), ("compare", "Q?", ["C001"]),
     ("portfolio", "Q?", ["C001"]), ("single", "  ", ["C001"])],
)  # fmt: skip
def test_invalid_payloads_are_rejected_before_any_call(
    mode: str, question: str, ids: list[str]
) -> None:
    with pytest.raises(ValueError):
        helpers.build_payload(mode, question, ids)


def test_status_badges() -> None:
    assert helpers.status_badge("answered") == ("Answered", "green")
    assert helpers.status_badge("partially_answered") == ("Partially answered", "orange")
    assert helpers.status_badge("insufficient_evidence") == ("Insufficient evidence", "red")


def test_citations_carry_clause_heading_and_quote() -> None:
    assert helpers.citation_rows(RESPONSE) == [
        {"clause_id": "C001:5", "heading": "5 Payment", "quote": "within thirty (30) days"}
    ]


def test_portfolio_rows_from_the_register() -> None:
    resp = {
        "portfolio": {
            "rows": [
                {
                    "contract_id": "C002",
                    "value": "automatic",
                    "clause_id": "C002:5",
                    "quote": "renewed",
                },
                {"contract_id": "C006", "value": "none", "clause_id": "", "quote": ""},
            ]
        }
    }
    assert helpers.portfolio_rows(resp) == [
        {"contract": "C002", "value": "automatic", "clause": "C002:5", "quote": "renewed"},
        {"contract": "C006", "value": "none", "clause": "", "quote": ""},
    ]
    assert helpers.portfolio_rows({"portfolio": None}) == []


def test_footer_names_latency_route_retry_and_versions() -> None:
    text = helpers.footer_text(RESPONSE)
    assert "1534 ms" in text and "route single" in text and "retry no" in text
    assert "gpt-4.1-2025-04-14" in text and "parser-2.1.0-97c83a58" in text and "4eebe63" in text


def test_closest_clause_rows_use_heading_paths() -> None:
    resp = {**RESPONSE, "closest_clauses": ["C001:5", "C001:9"]}
    assert helpers.closest_rows(resp) == [
        {"clause_id": "C001:5", "heading": "5 Payment"},
        {"clause_id": "C001:9", "heading": ""},
    ]
