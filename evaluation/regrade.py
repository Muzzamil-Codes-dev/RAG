"""Re-grade a stored generation run with another grader (grading calls only, no generation).

    uv run python evaluation/regrade.py experiments/configs/G0.2.yaml G0.1_dev G0.1_dev_rerun

Uses the `grader` block of the given config. Writes evaluation/results/<run>_regraded/
(grades.jsonl, summary.json); the run itself is untouched. Dev runs only.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

from contract_intel.evaluation.gold import load_gold
from contract_intel.evaluation.grader import grade
from contract_intel.providers.openai_provider import OpenAIProvider

RESULTS = Path("evaluation/results")
GOLD = Path("evaluation/gold/questions.csv")
GRADES = ("correct", "partially_correct", "incorrect")


def counts(rows: list[dict[str, Any]]) -> dict[str, int]:
    c = Counter(r["grade"] for r in rows)
    return {g: c.get(g, 0) for g in (*GRADES, "ungraded")}


def main() -> int:
    load_dotenv()
    cfg = yaml.safe_load(Path(sys.argv[1]).read_text(encoding="utf-8"))["grader"]
    if cfg["provider"] != "openai":
        raise SystemExit("regrade supports the openai grader only")
    grader = OpenAIProvider(
        cfg["model"],
        cfg["price_in_per_mtok"],
        cfg["price_out_per_mtok"],
        seed=cfg.get("seed"),
        reasoning_effort=cfg.get("reasoning_effort"),
    )
    gold = {r["question_id"]: r for r in load_gold(GOLD)}
    for run in sys.argv[2:]:
        lines = (RESULTS / run / "per_question.jsonl").read_text(encoding="utf-8").splitlines()
        rows = [json.loads(line) for line in lines]
        if any(gold[r["question_id"]]["split"] != "dev" for r in rows):
            raise SystemExit(f"{run} contains non-dev questions")
        out = []
        for r in rows:
            rec = gold[r["question_id"]]
            g, usage = grade(grader, rec["question"], rec.get("answer"), r["final"])
            out.append(
                {
                    "question_id": r["question_id"],
                    "category": r["category"],
                    "answer_type": r["answer_type"],
                    "grade": g["grade"],
                    "grade_reason": g["reason"],
                    "previous_grade": r.get("grade"),
                    "tokens": [usage.input_tokens, usage.output_tokens],
                    "reasoning_tokens": usage.extra.get("reasoning_tokens"),
                    "cost_usd": usage.cost_usd,
                    "model": usage.model,
                }
            )
            print(f"{run} {r['question_id']} {g['grade']}", flush=True)
        agree = sum(o["grade"] == o["previous_grade"] for o in out)
        summary = {
            "run": run,
            "grader_model": cfg["model"],
            "grader_prompt": cfg["prompt"],
            "overall": counts(out),
            "by_answer_type": {
                t: counts([o for o in out if o["answer_type"] == t])
                for t in sorted({o["answer_type"] for o in out})
            },
            "by_category": {
                c: counts([o for o in out if o["category"] == c])
                for c in sorted({o["category"] for o in out})
            },
            "previous_grader_overall": counts([{"grade": o["previous_grade"]} for o in out]),
            "agreement_with_previous": agree,
            "disagreements": [
                [o["question_id"], o["previous_grade"], o["grade"]]
                for o in out
                if o["grade"] != o["previous_grade"]
            ],
            "cost_usd": round(sum(o["cost_usd"] for o in out), 4),
            "tokens_in": sum(o["tokens"][0] for o in out),
            "tokens_out": sum(o["tokens"][1] for o in out),
        }
        dest = RESULTS / f"{run}_regraded"
        dest.mkdir(parents=True, exist_ok=True)
        with (dest / "grades.jsonl").open("w", encoding="utf-8") as fh:
            for o in out:
                fh.write(json.dumps(o, ensure_ascii=False) + "\n")
        (dest / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(json.dumps({k: v for k, v in summary.items() if k != "by_category"}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
