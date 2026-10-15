import json
from pathlib import Path

from contract_intel.evaluation.gold import (
    TARGETS,
    category_counts,
    check_quotes,
    load_gold,
    normalise_for_match,
    validate_records,
)
from contract_intel.ingestion.extract import Line, build_text

SCHEMA = json.loads(Path("evaluation/gold/schema.json").read_text(encoding="utf-8"))
MANIFEST = {"C001", "C002"}


def record(**overrides: object) -> dict[str, object]:
    r: dict[str, object] = {
        "question_id": "Q001",
        "question": "What is the notice period for termination?",
        "category": "exact",
        "split": "dev",
        "contract_ids": ["C001"],
        "answer": "Thirty days.",
        "evidence": [
            {"contract_id": "C001", "page": 2, "quote": "thirty (30) days", "clause_number": "14.2"}
        ],
    }
    r.update(overrides)
    return r


def messages(issues: list) -> list[str]:  # type: ignore[type-arg]
    return [f"{i.level}: {i.message}" for i in issues]


# normalise_for_match


def test_normalise_maps_typographic_characters_and_whitespace() -> None:
    raw = "\u201cServices\u201d\xa0means\u037e the  \u2018support\u2019 \u2013 all\nof it"
    assert normalise_for_match(raw) == "\"Services\" means; the 'support' - all of it"


def test_normalise_drops_soft_hyphens_and_rejoins_line_break_hyphens() -> None:
    assert normalise_for_match("agree\xadment and agree-\nment") == "agreement and agreement"


# structure


def test_valid_record_has_no_issues() -> None:
    assert validate_records([record()], SCHEMA, MANIFEST) == []


def test_missing_required_field_is_an_error() -> None:
    r = record()
    del r["split"]
    assert any("split" in m for m in messages(validate_records([r], SCHEMA, MANIFEST)))


def test_unknown_category_and_split_are_errors() -> None:
    issues = messages(
        validate_records([record(category="trivia", split="train")], SCHEMA, MANIFEST)
    )
    assert any("trivia" in m for m in issues)
    assert any("train" in m for m in issues)


def test_contract_not_in_manifest_is_an_error() -> None:
    r = record(contract_ids=["C099"])
    assert any("C099" in m for m in messages(validate_records([r], SCHEMA, MANIFEST)))


def test_evidence_contract_must_be_named_in_the_question() -> None:
    r = record(evidence=[{"contract_id": "C002", "page": 1, "quote": "something here"}])
    assert any("C002" in m for m in messages(validate_records([r], SCHEMA, MANIFEST)))


def test_no_answer_must_have_no_evidence_and_a_near_miss_flag() -> None:
    r = record(category="no_answer", answer=None)
    issues = messages(validate_records([r], SCHEMA, MANIFEST))
    assert any("near_miss" in m for m in issues)
    assert any("evidence" in m for m in issues)


def test_comparison_needs_two_contracts() -> None:
    issues = messages(validate_records([record(category="comparison")], SCHEMA, MANIFEST))
    assert any("contract_ids" in m for m in issues)


def test_multi_clause_needs_two_evidence_spans() -> None:
    issues = messages(validate_records([record(category="multi_clause")], SCHEMA, MANIFEST))
    assert any("evidence" in m for m in issues)


def test_duplicate_question_ids_are_an_error() -> None:
    issues = messages(validate_records([record(), record()], SCHEMA, MANIFEST))
    assert any("duplicate" in m for m in issues)


# category counts


def test_category_counts_compare_against_targets() -> None:
    rows = category_counts([record(), record(question_id="Q002", split="test")])
    exact = next(r for r in rows if r.category == "exact")
    assert (exact.dev, exact.test, exact.total, exact.target) == (1, 1, 2, TARGETS["exact"])
    assert sum(r.target for r in rows) == 120


# quotes


def text_for(contract_id: str):  # type: ignore[no-untyped-def]
    lines = [
        Line(page=1, x0=72, y0=50, x1=500, y1=60, text="1. Term. This Agreement starts today."),
        Line(page=2, x0=72, y0=50, x1=500, y1=60, text="14.2 Either party may terminate on"),
        Line(page=2, x0=72, y0=62, x1=500, y1=72, text="thirty (30) days\u2019 written notice."),
    ]
    return build_text(lines, page_count=2)


def test_quote_found_on_stated_page_passes() -> None:
    assert check_quotes([record()], text_for) == []


def test_quote_across_line_break_with_curly_apostrophe_is_found() -> None:
    r = record(
        evidence=[
            {
                "contract_id": "C001",
                "page": 2,
                "quote": "terminate on thirty (30) days' written notice",
            }
        ]
    )
    assert check_quotes([r], text_for) == []


def test_quote_on_other_page_is_a_warning() -> None:
    r = record(evidence=[{"contract_id": "C001", "page": 1, "quote": "thirty (30) days"}])
    [issue] = check_quotes([r], text_for)
    assert issue.level == "warning" and "page 2" in issue.message


def test_missing_quote_reports_closest_match() -> None:
    r = record(
        evidence=[{"contract_id": "C001", "page": 2, "quote": "terminate on sixty (60) days"}]
    )
    [issue] = check_quotes([r], text_for)
    assert issue.level == "error"
    assert "terminate on thirty (30) days" in issue.message


# loading


def test_load_csv_groups_evidence_rows_by_question(tmp_path: Path) -> None:
    csv_path = tmp_path / "gold.csv"
    csv_path.write_text(
        "question_id,question,category,split,contract_ids,answer,near_miss,register_field,"
        "evidence_contract_id,evidence_page,evidence_quote,evidence_clause_number,notes\n"
        "Q001,Which clauses cover termination?,multi_clause,dev,C001,Both.,,,"
        "C001,1,starts today,1,\n"
        "Q001,,,,,,,,C001,2,thirty (30) days,14.2,\n"
        "Q002,Is there a cap?,no_answer,dev,C001,,true,,,,,,\n",
        encoding="utf-8",
    )
    records = load_gold(csv_path)
    assert [r["question_id"] for r in records] == ["Q001", "Q002"]
    assert len(records[0]["evidence"]) == 2
    assert records[0]["evidence"][1] == {
        "contract_id": "C001",
        "page": 2,
        "quote": "thirty (30) days",
        "clause_number": "14.2",
    }
    assert records[1]["answer"] is None and records[1]["near_miss"] is True
    assert records[1]["evidence"] == []
    assert validate_records(records, SCHEMA, MANIFEST) == []


def test_load_jsonl(tmp_path: Path) -> None:
    path = tmp_path / "gold.jsonl"
    path.write_text(json.dumps(record()) + "\n\n", encoding="utf-8")
    assert load_gold(path) == [record()]
