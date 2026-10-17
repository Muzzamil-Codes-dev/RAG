"""Agreement between Ras's hand grades and the LLM grader, and blended correctness.

    uv run python evaluation/human_agreement.py reports/G0.2_human_grading.csv G0.2_dev

Reads human_grade/human_notes from the CSV (written blind to the LLM grade), the LLM grade
from evaluation/results/<run>/per_question.jsonl, and writes
evaluation/results/<run>_human_agreement.json: exact agreement, Cohen's kappa over the
three grade labels, the confusion table, every disagreement, and run correctness using the
human grade where one exists and the LLM grade otherwise.
"""

from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

RESULTS = Path("evaluation/results")
LABELS = ("correct", "partially_correct", "incorrect")
RANK = {label: i for i, label in enumerate(reversed(LABELS))}  # incorrect 0 .. correct 2


def cohen_kappa(pairs: list[tuple[str, str]]) -> float:
    n = len(pairs)
    observed = sum(a == b for a, b in pairs) / n
    human, llm = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    expected = sum(human[label] * llm[label] for label in LABELS) / (n * n)
    return 1.0 if expected == 1 else (observed - expected) / (1 - expected)


def main() -> int:
    csv_path, run = Path(sys.argv[1]), sys.argv[2]
    with csv_path.open(encoding="utf-8-sig", newline="") as fh:
        human = {r["question_id"]: r for r in csv.DictReader(fh)}
    lines = (RESULTS / run / "per_question.jsonl").read_text(encoding="utf-8").splitlines()
    rows = {r["question_id"]: r for r in map(json.loads, lines)}
    graded = {q: h for q, h in human.items() if h["human_grade"].strip()}
    if any(h["human_grade"] not in LABELS for h in graded.values()):
        raise SystemExit("unknown human grade label")
    pairs = [(graded[q]["human_grade"], rows[q]["grade"]) for q in sorted(graded)]
    confusion = {h: {g: 0 for g in LABELS} for h in LABELS}
    for h, g in pairs:
        confusion[h][g] += 1
    disagreements = [
        {
            "question_id": q,
            "category": rows[q]["category"],
            "answer_type": rows[q]["answer_type"],
            "human": graded[q]["human_grade"],
            "llm": rows[q]["grade"],
            "human_reason": graded[q]["human_notes"],
            "llm_reason": rows[q].get("grade_reason", ""),
        }
        for q in sorted(graded)
        if graded[q]["human_grade"] != rows[q]["grade"]
    ]
    lenient = sum(RANK[d["llm"]] > RANK[d["human"]] for d in disagreements)
    strict = sum(RANK[d["llm"]] < RANK[d["human"]] for d in disagreements)
    blended = {
        q: (graded[q]["human_grade"], "human") if q in graded else (r["grade"], "llm")
        for q, r in rows.items()
    }
    report = {
        "run": run,
        "csv": str(csv_path),
        "n_human": len(pairs),
        "exact_agreement": sum(a == b for a, b in pairs) / len(pairs),
        "cohen_kappa": cohen_kappa(pairs),
        "confusion_human_rows_llm_columns": confusion,
        "llm_more_lenient": lenient,
        "llm_more_strict": strict,
        "disagreements": disagreements,
        "blended": {
            "n": len(blended),
            "grades": {
                label: sum(1 for g, _ in blended.values() if g == label) for label in LABELS
            },
            "from_human": sum(1 for _, s in blended.values() if s == "human"),
            "from_llm": sum(1 for _, s in blended.values() if s == "llm"),
            "llm_only_grades": {
                label: sum(1 for r in rows.values() if r["grade"] == label) for label in LABELS
            },
        },
    }
    out = RESULTS / f"{run}_human_agreement.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
