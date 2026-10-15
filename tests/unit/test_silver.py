from contract_intel.domain.models import Clause
from contract_intel.evaluation.silver import build_silver, locate_answer
from contract_intel.ingestion.extract import Line, build_text

TEXT_LINES = [
    "Florida Chemical Company, a Delaware limited liability company.",
    "1. Term. This Agreement starts today.",
    "2. Law. This Agreement is governed by the laws of Delaware.",
]


def content():  # type: ignore[no-untyped-def]
    lines = [
        Line(page=i + 1, x0=72, y0=50, x1=500, y1=60, text=t) for i, t in enumerate(TEXT_LINES)
    ]
    return build_text(lines, page_count=3)


def clauses(text: str) -> list[Clause]:
    out = []
    for n, marker in (("1", "1. Term"), ("2", "2. Law")):
        start = text.index(marker)
        end = text.find("\n", start)
        out.append(
            Clause(
                clause_id=f"C001:{n}",
                document_id="C001:base",
                contract_id="C001",
                number=n,
                heading=None,
                heading_path=[],
                parent_id=None,
                level=1,
                text=text[start : end if end > 0 else len(text)],
                page_start=int(n) + 1,
                page_end=int(n) + 1,
                char_start=start,
                char_end=end if end > 0 else len(text),
                is_redacted=False,
            )
        )
    return out


def test_repeated_span_resolves_to_the_occurrence_nearest_cuad_position() -> None:
    text = content().text
    near_end = locate_answer(text, "Delaware", answer_start=95, context_len=100)
    assert near_end is not None and text.index("laws of Delaware") < near_end[0]
    near_start = locate_answer(text, "Delaware", answer_start=5, context_len=100)
    assert near_start is not None and near_start[0] < text.index("1. Term")


def test_build_silver_maps_spans_to_clauses_and_skips_unfound_and_short() -> None:
    c = content()
    doc = {
        "title": "FLOTEK",
        "paragraphs": [
            {
                "context": "x" * 100,
                "qas": [
                    {
                        "id": "FLOTEK__Governing Law",
                        "answers": [
                            {"text": "governed by the laws of Delaware", "answer_start": 90},
                            {"text": "no such text anywhere", "answer_start": 10},
                            {"text": "a", "answer_start": 1},
                        ],
                    },
                    {"id": "FLOTEK__Parties", "answers": [{"text": "Florida", "answer_start": 0}]},
                    {"id": "FLOTEK__Expiration Date", "answers": []},
                ],
            }
        ],
    }
    records, stats = build_silver([doc], {"FLOTEK": "C001"}, lambda cid: (c, clauses(c.text)))
    assert stats == {"spans": 3, "mapped": 1, "too_short": 1, "not_found": 1, "no_clause": 0}
    [rec] = records
    assert rec["question_id"] == "S001" and rec["source"] == "silver"
    assert rec["category"] == "silver_governing_law" and rec["gold_clause_ids"] == ["C001:2"]
    assert rec["evidence"][0]["page"] == 3
