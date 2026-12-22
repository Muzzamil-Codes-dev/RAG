import json
from pathlib import Path

from contract_intel.domain.text import normalise_for_match
from contract_intel.evaluation.gold import (
    TARGETS,
    category_counts,
    check_clause_numbers,
    check_quotes,
    check_split_rule,
    load_gold,
    map_gold,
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
        "answer_type": "answered",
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
    r = record(category="no_answer", answer=None, answer_type="absent")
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
        "question_id,question,category,split,contract_ids,answer,answer_type,near_miss,"
        "register_field,evidence_contract_id,evidence_page,evidence_quote,"
        "evidence_clause_number,notes\n"
        "Q001,Which clauses cover termination?,multi_clause,dev,C001,Both.,answered,,,"
        "C001,1,starts today,1,\n"
        "Q001,,,,,,,,,C001,2,thirty (30) days,14.2,\n"
        "Q002,Is there a cap?,no_answer,dev,C001,,absent,true,,,,,,\n",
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
    assert [r["answer_type"] for r in records] == ["answered", "absent"]
    assert records[1]["evidence"] == []
    # Q002 is a near-miss without distractor_evidence: allowed, but reported.
    assert messages(validate_records(records, SCHEMA, MANIFEST)) == [
        "warning: near-miss has no distractor_evidence"
    ]


def test_load_jsonl(tmp_path: Path) -> None:
    path = tmp_path / "gold.jsonl"
    path.write_text(json.dumps(record()) + "\n\n", encoding="utf-8")
    assert load_gold(path) == [record()]


# clause numbers


def clauses_for(contract_id: str):  # type: ignore[no-untyped-def]
    from contract_intel.domain.models import Clause

    content = text_for(contract_id)
    spans = [("C001:1", "1.", 1, 0, 0), ("C001:14.2", "14.2", 1, 1, 2)]
    out = []
    for cid, number, level, first, last in spans:
        a, b = content.lines[first], content.lines[last]
        out.append(
            Clause(
                clause_id=cid,
                document_id="C001:base",
                contract_id="C001",
                number=number,
                heading=None,
                heading_path=[],
                parent_id=None,
                level=level,
                text=content.text[a.char_start : b.char_end],
                page_start=a.line.page,
                page_end=b.line.page,
                char_start=a.char_start,
                char_end=b.char_end,
                is_redacted=False,
            )
        )
    return out


def test_matching_clause_number_passes() -> None:
    assert check_clause_numbers([record()], text_for, clauses_for) == []


def test_clause_number_written_with_section_keyword_and_dot_passes() -> None:
    ev = {
        "contract_id": "C001",
        "page": 2,
        "quote": "thirty (30) days",
        "clause_number": "Section 14.2.",
    }
    assert check_clause_numbers([record(evidence=[ev])], text_for, clauses_for) == []


def test_different_clause_number_is_flagged_with_parser_value() -> None:
    ev = {"contract_id": "C001", "page": 2, "quote": "thirty (30) days", "clause_number": "14.3"}
    [issue] = check_clause_numbers([record(evidence=[ev])], text_for, clauses_for)
    assert issue.level == "warning"
    assert "'14.3'" in issue.message and "C001:14.2" in issue.message


def test_evidence_without_clause_number_is_skipped() -> None:
    ev = {"contract_id": "C001", "page": 2, "quote": "thirty (30) days"}
    assert check_clause_numbers([record(evidence=[ev])], text_for, clauses_for) == []


def test_number_key_treats_dots_and_brackets_alike_but_not_digits_run_together() -> None:
    from contract_intel.evaluation.gold import _number_key

    assert _number_key("VI.C") == _number_key("VI(C)")
    assert _number_key("Article 5(1)") == _number_key("Article5(1)")
    assert _number_key("Section 14.2.") == _number_key("14.2")
    assert _number_key("1.1") != _number_key("11")


def test_quote_spanning_child_items_matches_their_parent() -> None:
    from contract_intel.domain.models import Clause

    content = text_for("C001")

    def node(cid: str, parent: str | None, level: int, line: int) -> Clause:
        pl = content.lines[line]
        return Clause(
            clause_id=cid,
            document_id="C001:base",
            contract_id="C001",
            number=cid.split(":")[1],
            heading=None,
            heading_path=[],
            parent_id=parent,
            level=level,
            text=pl.line.text,
            page_start=pl.line.page,
            page_end=pl.line.page,
            char_start=pl.char_start,
            char_end=pl.char_end,
            is_redacted=False,
        )

    tree = [
        node("C001:14", None, 1, 0),
        node("C001:14(a)", "C001:14", 2, 1),
        node("C001:14(b)", "C001:14", 2, 2),
    ]
    ev = {
        "contract_id": "C001",
        "page": 2,
        "quote": "may terminate on thirty (30) days",
        "clause_number": "14",
    }
    assert check_clause_numbers([record(evidence=[ev])], text_for, lambda _c: tree) == []


# distractor evidence and redaction


def test_csv_distractor_rows_and_requires_column(tmp_path: Path) -> None:
    csv_path = tmp_path / "gold.csv"
    csv_path.write_text(
        "question_id,question,category,split,contract_ids,answer,answer_type,near_miss,"
        "register_field,requires,evidence_kind,evidence_contract_id,evidence_page,"
        "evidence_quote,evidence_clause_number,notes\n"
        "Q001,How long is the initial term?,no_answer,dev,C001,,absent,true,,,distractor,"
        "C001,1,starts today,1,\n"
        "Q002,What is the price?,no_answer,dev,C001,The price is redacted (clause 14.2).,"
        "redacted,false,,redaction,,C001,2,thirty (30) days,14.2,\n",
        encoding="utf-8",
    )
    q1, q2 = load_gold(csv_path)
    assert q1["evidence"] == []
    assert q1["distractor_evidence"] == [
        {"contract_id": "C001", "page": 1, "quote": "starts today", "clause_number": "1"}
    ]
    assert q2["requires"] == ["redaction"]
    assert q2["evidence"][0]["clause_number"] == "14.2"
    assert validate_records([q1, q2], SCHEMA, MANIFEST) == []


def test_no_answer_evidence_is_only_allowed_for_redaction() -> None:
    ev = [{"contract_id": "C001", "page": 2, "quote": "thirty (30) days"}]
    plain = record(
        category="no_answer", answer=None, answer_type="absent", near_miss=True, evidence=ev
    )
    redacted = record(
        category="no_answer",
        answer="Redacted in 14.2.",
        answer_type="redacted",
        near_miss=False,
        requires=["redaction"],
        evidence=ev,
    )
    assert any("evidence" in m for m in messages(validate_records([plain], SCHEMA, MANIFEST)))
    assert validate_records([redacted], SCHEMA, MANIFEST) == []


def test_distractor_contract_must_be_named_and_quote_must_exist() -> None:
    bad = record(
        category="no_answer",
        answer=None,
        answer_type="absent",
        near_miss=True,
        evidence=[],
        distractor_evidence=[{"contract_id": "C002", "page": 1, "quote": "x y z"}],
    )
    assert any("C002" in m for m in messages(validate_records([bad], SCHEMA, MANIFEST)))
    missing = record(
        category="no_answer",
        answer=None,
        answer_type="absent",
        near_miss=True,
        evidence=[],
        distractor_evidence=[{"contract_id": "C001", "page": 2, "quote": "sixty (60) days"}],
    )
    [issue] = check_quotes([missing], text_for)
    assert issue.level == "error" and "distractor" in issue.message


def test_mapping_keeps_distractors_out_of_gold_hits() -> None:
    rec = record(
        category="no_answer",
        answer=None,
        answer_type="absent",
        near_miss=True,
        evidence=[],
        distractor_evidence=[{"contract_id": "C001", "page": 2, "quote": "thirty (30) days"}],
    )
    [mapped] = map_gold([rec, record(question_id="Q002")][:1], text_for, clauses_for)
    assert mapped["gold_clause_ids"] == []
    assert mapped["distractor_clause_ids"] == ["C001:14.2"]
    assert mapped["answer_type"] == "absent"
    [answered] = map_gold([record(question_id="Q002")], text_for, clauses_for)
    assert answered["gold_clause_ids"] == ["C001:14.2"] and answered["distractor_clause_ids"] == []


# split rule (test only on holdout contracts, dev only on non-holdout)

HOLDOUTS = {"C002"}
DEV_ON_HOLDOUT = ["error: dev question uses holdout ['C002']"]


def test_split_rule_accepts_dev_on_non_holdout_and_test_on_holdout() -> None:
    dev = record()
    test = record(
        question_id="Q002",
        split="test",
        contract_ids=["C002"],
        evidence=[{"contract_id": "C002", "page": 1, "quote": "x", "clause_number": "1"}],
    )
    assert check_split_rule([dev, test], HOLDOUTS) == []


def test_split_rule_rejects_test_question_on_non_holdout() -> None:
    issues = check_split_rule([record(split="test")], HOLDOUTS)
    assert messages(issues) == ["error: test question uses non-holdout ['C001']"]


def test_split_rule_rejects_dev_question_on_holdout() -> None:
    r = record(
        contract_ids=["C001", "C002"],
        evidence=[{"contract_id": "C002", "page": 1, "quote": "x", "clause_number": "1"}],
    )
    assert messages(check_split_rule([r], HOLDOUTS)) == DEV_ON_HOLDOUT


def test_split_rule_counts_distractor_contracts() -> None:
    r = record(
        category="no_answer",
        answer=None,
        answer_type="absent",
        evidence=[],
        near_miss=True,
        distractor_evidence=[{"contract_id": "C002", "page": 1, "quote": "x", "clause_number": ""}],
    )
    assert messages(check_split_rule([r], HOLDOUTS)) == DEV_ON_HOLDOUT


def portfolio(split: str, contracts: list[str]) -> dict[str, object]:
    return record(
        category="portfolio",
        split=split,
        contract_ids=[],
        register_field="governing_law",
        evidence=[
            {"contract_id": c, "page": 1, "quote": "x", "clause_number": "1"} for c in contracts
        ],
    )


def test_split_rule_rejects_portfolio_question_without_evidence() -> None:
    assert messages(check_split_rule([portfolio("dev", [])], HOLDOUTS)) == [
        "error: portfolio question has no evidence, so its scope is unchecked"
    ]


def test_split_rule_scopes_portfolio_questions_by_their_evidence() -> None:
    scoped = [portfolio("dev", ["C001"]), portfolio("test", ["C002"])]
    assert check_split_rule(scoped, HOLDOUTS) == []
    leaky = portfolio("dev", ["C001", "C002"])
    assert messages(check_split_rule([leaky], HOLDOUTS)) == DEV_ON_HOLDOUT


# answer_type (answered | redacted | absent)

EV = [{"contract_id": "C001", "page": 2, "quote": "thirty (30) days"}]


def test_answer_type_is_required() -> None:
    r = record()
    del r["answer_type"]
    assert any("answer_type" in m for m in messages(validate_records([r], SCHEMA, MANIFEST)))


def test_absent_needs_no_answer_category_null_answer_and_no_evidence() -> None:
    issues = messages(validate_records([record(answer_type="absent")], SCHEMA, MANIFEST))
    assert any("category" in m for m in issues)
    assert any("answer" in m for m in issues)
    assert any("evidence" in m for m in issues)


def test_redacted_needs_redaction_tag_answer_and_evidence() -> None:
    untagged = record(category="no_answer", answer_type="redacted", near_miss=False, evidence=EV)
    assert any("requires" in m for m in messages(validate_records([untagged], SCHEMA, MANIFEST)))
    no_evidence = record(
        category="no_answer",
        answer_type="redacted",
        answer="Redacted.",
        near_miss=False,
        requires=["redaction"],
        evidence=[],
    )
    assert any("evidence" in m for m in messages(validate_records([no_evidence], SCHEMA, MANIFEST)))


def test_no_answer_category_cannot_be_answered() -> None:
    r = record(category="no_answer", near_miss=False, answer_type="answered")
    assert any("answer_type" in m for m in messages(validate_records([r], SCHEMA, MANIFEST)))


def test_answered_question_may_still_touch_a_redaction() -> None:
    assert (
        validate_records([record(category="numeric", requires=["redaction"])], SCHEMA, MANIFEST)
        == []
    )
