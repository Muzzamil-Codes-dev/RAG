"""Second blind hand-grading sample from a stored run.

    uv run python evaluation/build_round2_sample.py G0.2_dev reports/G0.2_human_grading.csv \
        reports/G0.2_human_grading_round2.csv

Rows, excluding every question already in round 1:
1. the LLM grader marked partially_correct or incorrect;
2. the LLM grader marked correct but no cited clause ID equals a gold clause ID;
3. five more grader-correct questions at random (seed 20261017) as controls.

Rows are written in question_id order with the round 1 columns plus `gold_clauses`. The
file never contains the grader's grade, reasoning or the group a row came from; only the
group sizes are printed.
"""

from __future__ import annotations

import csv
import json
import random
import sys
from pathlib import Path

from contract_intel.evaluation.gold import load_gold

RESULTS = Path("evaluation/results")
GOLD = Path("evaluation/gold/questions.csv")
SEED = 20261017
CONTROLS = 5
COLUMNS = [
    "question_id",
    "category",
    "answer_type",
    "question",
    "gold_answer",
    "gold_clauses",
    "system_status",
    "system_answer",
    "system_claims_with_citations",
    "human_grade",
    "human_notes",
]


def main() -> int:
    run, round1_path, out_path = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
    lines = (RESULTS / run / "per_question.jsonl").read_text(encoding="utf-8").splitlines()
    rows = {r["question_id"]: r for r in map(json.loads, lines)}
    with round1_path.open(encoding="utf-8-sig", newline="") as fh:
        round1 = {r["question_id"] for r in csv.DictReader(fh)}
    gold = {r["question_id"]: r for r in load_gold(GOLD)}
    pool = {q: r for q, r in rows.items() if q not in round1}

    def cited(r: dict[str, object]) -> set[str]:
        final = r["final"]
        assert isinstance(final, dict)
        return {c["clause_id"] for claim in final["claims"] for c in claim["citations"]}

    not_correct = {q for q, r in pool.items() if r["grade"] in ("partially_correct", "incorrect")}
    wrong_clause = {
        q
        for q, r in pool.items()
        if r["grade"] == "correct"
        and r["gold_clause_ids"]
        and cited(r)
        and not cited(r) & set(r["gold_clause_ids"])
    }
    rest = sorted(q for q, r in pool.items() if r["grade"] == "correct" and q not in wrong_clause)
    controls = set(random.Random(SEED).sample(rest, CONTROLS))
    picked = sorted(not_correct | wrong_clause | controls)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(COLUMNS)
        for q in picked:
            r, rec = rows[q], gold[q]
            claims = " | ".join(
                f"{c['text']} ["
                + "; ".join(f'{x["clause_id"]}: "{x["quote"]}"' for x in c["citations"])
                + "]"
                for c in r["final"]["claims"]
            )
            numbers = "; ".join(
                f"{e['contract_id']} {e.get('clause_number') or '(unnumbered)'}"
                for e in rec.get("evidence", [])
            )
            gold_clauses = (
                f"{'; '.join(r['gold_clause_ids'])} (as written: {numbers})"
                if r["gold_clause_ids"]
                else "(none: not in the contract)"
            )
            w.writerow(
                [
                    q,
                    r["category"],
                    r["answer_type"],
                    rec["question"],
                    rec.get("answer") or "(no answer: not in the contract)",
                    gold_clauses,
                    r["final"]["status"],
                    r["final"]["answer"],
                    claims,
                    "",
                    "",
                ]
            )
    print(
        f"group 1 (grader partial/incorrect): {len(not_correct)}; "
        f"group 2 (grader correct, no cited gold clause): {len(wrong_clause)}; "
        f"group 3 (random grader-correct controls): {len(controls)}; "
        f"total rows {len(picked)} -> {out_path}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
