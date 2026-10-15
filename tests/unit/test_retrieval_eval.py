from dataclasses import dataclass

from contract_intel.domain.models import Clause
from contract_intel.evaluation.retrieval_eval import build_units, evaluate_unit
from contract_intel.evaluation.retrieval_metrics import Retrieved

TEXT = "Intro text here. 1. Term. Two years from signing. 2. Law. Delaware law governs."


def clause(cid: str, number: str, marker: str, end_marker: str | None) -> Clause:
    start = TEXT.index(marker)
    end = TEXT.index(end_marker) if end_marker else len(TEXT)
    return Clause(
        clause_id=f"{cid}:{number}",
        document_id=f"{cid}:base",
        contract_id=cid,
        number=number,
        heading=None,
        heading_path=[],
        parent_id=None,
        level=1,
        text=TEXT[start:end],
        page_start=1,
        page_end=1,
        char_start=start,
        char_end=end,
        is_redacted=False,
    )


@dataclass
class FakeContract:
    contract_id: str
    text: str
    clauses: list[Clause]


CORPUS = {
    cid: FakeContract(
        cid, TEXT, [clause(cid, "1", "1. Term", "2. Law"), clause(cid, "2", "2. Law", None)]
    )
    for cid in ("C001", "C002")
}


def ev(cid: str, quote: str) -> dict[str, object]:
    return {"contract_id": cid, "page": 1, "quote": quote}


def q(qid: str, category: str, contract_ids: list[str], **kw: object) -> dict[str, object]:
    rec: dict[str, object] = {
        "question_id": qid,
        "question": "What?",
        "category": category,
        "split": "dev",
        "contract_ids": contract_ids,
        "answer": "x",
        "answer_type": "answered",
        "evidence": [],
    }
    rec.update(kw)
    return rec


def test_units_split_comparisons_per_contract_and_skip_portfolio() -> None:
    records = [
        q("Q001", "exact", ["C001"], evidence=[ev("C001", "Delaware law governs")]),
        q(
            "Q002",
            "comparison",
            ["C001", "C002"],
            evidence=[ev("C001", "Two years"), ev("C002", "Delaware law")],
        ),
        q("Q003", "portfolio", [], evidence=[ev("C001", "Two years")]),
    ]
    units = build_units(records, CORPUS)
    assert [u.unit_id for u in units] == ["Q001", "Q002:C001", "Q002:C002"]
    assert [t.clause_id for t in units[1].targets] == ["C001:1"]
    assert [t.clause_id for t in units[2].targets] == ["C002:2"]


def test_unit_targets_group_quotes_by_clause_and_keep_distractors_apart() -> None:
    rec = q(
        "Q004",
        "no_answer",
        ["C001"],
        answer=None,
        answer_type="absent",
        evidence=[],
        distractor_evidence=[ev("C001", "Two years from signing")],
    )
    [unit] = build_units([rec], CORPUS)
    assert unit.targets == [] and [d.clause_id for d in unit.distractors] == ["C001:1"]
    multi = q(
        "Q005",
        "multi_clause",
        ["C001"],
        evidence=[ev("C001", "Two years"), ev("C001", "from signing")],
    )
    [m] = build_units([multi], CORPUS)
    assert len(m.targets) == 1 and len(m.targets[0].quotes) == 2


def test_unmapped_quotes_are_reported_not_scored() -> None:
    rec = q("Q006", "exact", ["C001"], evidence=[ev("C001", "not in the text")])
    [unit] = build_units([rec], CORPUS)
    assert unit.targets == [] and unit.unmapped == ["C001:p1"]


def chunk(cid: str, marker: str, length: int) -> Retrieved:
    s = TEXT.index(marker)
    return Retrieved(chunk_id=f"{cid}:{s}", contract_id=cid, span=(s, s + length), tokens=500)


def test_evaluate_scores_answered_units_and_flags_retrieved_distractors() -> None:
    rec = q(
        "Q007",
        "exact",
        ["C001"],
        evidence=[ev("C001", "Delaware law governs")],
        distractor_evidence=[ev("C001", "Two years from signing")],
    )
    [unit] = build_units([rec], CORPUS)
    ranked = [(chunk("C001", "1. Term", 30), 0.9), (chunk("C001", "2. Law", 40), 0.8)]
    row = evaluate_unit(unit, ranked, ranked, budget=1500)
    within = row["within"]
    assert within["recall@1"] == 0.0 and within["recall@5"] == 1.0 and within["mrr"] == 0.5
    assert within["distractor_retrieved@5"] is True
    assert within["top_score"] == 0.9
    assert within["ranked"][0]["hits"] == []  # a distractor is never a hit


def test_evaluate_absent_units_record_top_score_but_no_recall() -> None:
    rec = q("Q008", "no_answer", ["C001"], answer=None, answer_type="absent", near_miss=False)
    [unit] = build_units([rec], CORPUS)
    row = evaluate_unit(unit, [(chunk("C001", "2. Law", 40), 0.42)], [], budget=1500)
    assert row["scored"] is False
    assert row["within"]["top_score"] == 0.42 and row["within"]["recall@5"] is None
