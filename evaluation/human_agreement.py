"""Agreement between Ras's hand grades and the LLM grader, and blended correctness.

    uv run python evaluation/human_agreement.py G0.2_dev round1 reports/G0.2_human_grading.csv
    uv run python evaluation/human_agreement.py G0.2_dev combined reports/a.csv reports/b.csv

Reads human_grade/human_notes from one or more CSVs (written blind to the LLM grade; a
question may appear in only one), the LLM grade from
evaluation/results/<run>/per_question.jsonl, and writes
evaluation/results/<run>_human_agreement_<name>.json: exact agreement, Cohen's kappa over
the three grade labels, the confusion table, every disagreement, lenient/strict counts
overall and for three slices, and run correctness using the human grade where one exists
and the LLM grade otherwise.

Slices (a question can be in several):
- partial: system status partially_answered, or either grader gave partially_correct;
- wrong_clause: the answer cites clauses and none of them is a gold clause (strict ID match);
- abstention: system status insufficient_evidence.
"""

from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

RESULTS = Path("evaluation/results")
LABELS = ("correct", "partially_correct", "incorrect")
RANK = {label: i for i, label in enumerate(reversed(LABELS))}  # incorrect 0 .. correct 2


def cohen_kappa(pairs: list[tuple[str, str]]) -> float:
    n = len(pairs)
    observed = sum(a == b for a, b in pairs) / n
    human, llm = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    expected = sum(human[label] * llm[label] for label in LABELS) / (n * n)
    return 1.0 if expected == 1 else (observed - expected) / (1 - expected)


def cited(row: dict[str, Any]) -> set[str]:
    return {c["clause_id"] for claim in row["final"]["claims"] for c in claim["citations"]}


def direction(pairs: list[tuple[str, str]]) -> dict[str, int]:
    return {
        "n": len(pairs),
        "agree": sum(h == g for h, g in pairs),
        "llm_more_lenient": sum(RANK[g] > RANK[h] for h, g in pairs),
        "llm_more_strict": sum(RANK[g] < RANK[h] for h, g in pairs),
    }


def main() -> int:
    run, name, csv_paths = sys.argv[1], sys.argv[2], [Path(p) for p in sys.argv[3:]]
    graded: dict[str, dict[str, str]] = {}
    for path in csv_paths:
        with path.open(encoding="utf-8-sig", newline="") as fh:
            for h in csv.DictReader(fh):
                if not h["human_grade"].strip():
                    raise SystemExit(f"{path}: {h['question_id']} has no human grade")
                if h["question_id"] in graded:
                    raise SystemExit(f"{h['question_id']} is graded in more than one CSV")
                graded[h["question_id"]] = h
    if any(h["human_grade"] not in LABELS for h in graded.values()):
        raise SystemExit("unknown human grade label")
    lines = (RESULTS / run / "per_question.jsonl").read_text(encoding="utf-8").splitlines()
    rows = {r["question_id"]: r for r in map(json.loads, lines)}
    qids = sorted(graded)
    pair = {q: (graded[q]["human_grade"], rows[q]["grade"]) for q in qids}
    pairs = list(pair.values())
    confusion = {h: {g: 0 for g in LABELS} for h in LABELS}
    for h, g in pairs:
        confusion[h][g] += 1
    slices = {
        "partial": [
            q
            for q in qids
            if rows[q]["final"]["status"] == "partially_answered" or "partially_correct" in pair[q]
        ],
        "wrong_clause": [
            q
            for q in qids
            if rows[q]["gold_clause_ids"]
            and cited(rows[q])
            and not cited(rows[q]) & set(rows[q]["gold_clause_ids"])
        ],
        "abstention": [q for q in qids if rows[q]["final"]["status"] == "insufficient_evidence"],
    }
    disagreements = [
        {
            "question_id": q,
            "category": rows[q]["category"],
            "answer_type": rows[q]["answer_type"],
            "system_status": rows[q]["final"]["status"],
            "human": pair[q][0],
            "llm": pair[q][1],
            "human_reason": graded[q]["human_notes"],
            "llm_reason": rows[q].get("grade_reason", ""),
            "slices": [s for s, members in slices.items() if q in members],
        }
        for q in qids
        if pair[q][0] != pair[q][1]
    ]
    blended = {
        q: (graded[q]["human_grade"], "human") if q in graded else (r["grade"], "llm")
        for q, r in rows.items()
    }

    def grade_counts(group: list[str]) -> dict[str, int]:
        return {label: sum(1 for q in group if blended[q][0] == label) for label in LABELS}

    report = {
        "run": run,
        "csvs": [str(p) for p in csv_paths],
        "n_human": len(pairs),
        "exact_agreement": sum(h == g for h, g in pairs) / len(pairs),
        "cohen_kappa": cohen_kappa(pairs),
        "confusion_human_rows_llm_columns": confusion,
        "direction_overall": direction(pairs),
        "direction_by_slice": {
            s: {**direction([pair[q] for q in members]), "questions": members}
            for s, members in slices.items()
        },
        "disagreements": disagreements,
        "blended": {
            "n": len(blended),
            "from_human": sum(1 for _, s in blended.values() if s == "human"),
            "from_llm": sum(1 for _, s in blended.values() if s == "llm"),
            "grades": grade_counts(list(rows)),
            "by_answer_type": {
                t: grade_counts([q for q, r in rows.items() if r["answer_type"] == t])
                for t in ("answered", "redacted", "absent")
            },
            "llm_only_grades": {
                label: sum(1 for r in rows.values() if r["grade"] == label) for label in LABELS
            },
        },
    }
    out = RESULTS / f"{run}_human_agreement_{name}.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
