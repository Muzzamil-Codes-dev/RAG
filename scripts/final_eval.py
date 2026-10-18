"""The one final run on the frozen test split (52 questions). Run once, for the write-up.

    uv run python scripts/final_eval.py            # dry run: plan and cost estimate only
    uv run python scripts/final_eval.py --final    # the real run

With --final, behind guard_final (refuses if the frozen test rows changed) and only on a
clean git tree, this runs the frozen system and writes everything to one folder,
evaluation/results/final_v1/:

1. retrieval/  : scripts/retrieval_eval.py experiments/configs/R3b.yaml --final
2. generation/ : scripts/generation_eval.py experiments/configs/G0.2.yaml --final
                 (G0.2 with the pinned grader, evidence checked against step 1's run)
3. portfolio/  : each test-split portfolio question (Q134) through the portfolio route
                 against the hold-out register (split = holdout), scored per contract
4. summary.json and summary.md

Without --final nothing is run and no test question is read beyond a count.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import yaml

from contract_intel.evaluation.freeze import add_final_flag, guard_final
from contract_intel.evaluation.gold import load_gold

RESULTS = Path("evaluation/results")
OUT = "final_v1"
GOLD = Path("evaluation/gold/questions.csv")
G02 = Path("experiments/configs/G0.2.yaml")
R3B = Path("experiments/configs/R3b.yaml")
CLAUSE_MAP = Path("data/gold/clause_map.jsonl")
DB = Path("data/contract_intel.sqlite")
COST_REFERENCE = "G0.2_dev"  # per-question generation and grading cost on dev


def commands() -> list[list[str]]:
    py = [sys.executable]
    return [
        [*py, "scripts/retrieval_eval.py", str(R3B), "--final", "--run-id", f"{OUT}/retrieval"],
        [*py, "scripts/generation_eval.py", str(G02), "--final", "--run-id", f"{OUT}/generation",
         "--retrieval-check-run", f"{OUT}/retrieval"],
    ]  # fmt: skip


def estimate() -> dict[str, Any]:
    test = [r for r in load_gold(GOLD) if r["split"] == "test"]  # counted, not printed
    portfolio = sum(r["category"] == "portfolio" for r in test)
    ref = json.loads((RESULTS / COST_REFERENCE / "run.json").read_text(encoding="utf-8"))
    per_gen = ref["generation_cost_usd"] / ref["questions"]
    per_grade = ref["grading_cost_usd"] / ref["questions"]
    n = len(test) - portfolio
    return {
        "test_questions": len(test),
        "generated": n,
        "portfolio": portfolio,
        "per_question_generation_usd": round(per_gen, 5),
        "per_question_grading_usd": round(per_grade, 5),
        "generation_usd": round(per_gen * n, 3),
        "grading_usd": round(per_grade * n, 3),
        "portfolio_usd": round(0.0013 * portfolio, 4),
        "total_usd": round(per_gen * n + per_grade * n + 0.0013 * portfolio, 2),
        "basis": f"{COST_REFERENCE} per-question averages (with retries); retrieval is free",
    }


def clean_tree() -> bool:
    out = subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=no"], capture_output=True, text=True
    ).stdout
    return not out.strip()


def run_portfolio(out: Path) -> dict[str, Any]:
    import sqlite3

    from dotenv import load_dotenv

    from contract_intel.evaluation.portfolio_scoring import score_per_contract
    from contract_intel.generation.portfolio import compose_answer, map_question_detailed
    from contract_intel.providers.factory import provider_from_config
    from contract_intel.storage.repository import ContractRepository

    load_dotenv()
    cfg = yaml.safe_load(G02.read_text(encoding="utf-8"))
    provider = provider_from_config(cfg["generator"])
    prompt = Path("src/contract_intel/generation/prompts/portfolio_v1.md").read_text(
        encoding="utf-8"
    )
    repo = ContractRepository(sqlite3.connect(DB))
    gold_ids = {
        r["question_id"]: r["gold_clause_ids"]
        for r in map(json.loads, CLAUSE_MAP.read_text(encoding="utf-8").splitlines())
    }
    results = {}
    for rec in (
        r for r in load_gold(GOLD) if r["split"] == "test" and r["category"] == "portfolio"
    ):
        mapping = map_question_detailed(rec["question"], provider, prompt)
        t = mapping.template
        rows = repo.query_register(t["field"], t["operator"], t["value"], "holdout") if t else []
        results[rec["question_id"]] = {
            "template": t,
            "rejected_template": mapping.rejected,
            "answer": compose_answer(t, rows),
            "rows": rows,
            "score": score_per_contract(rec, rows, gold_ids),
            "cost_usd": mapping.usage.cost_usd,
        }
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return results


def summarise(out: Path, portfolio: dict[str, Any]) -> dict[str, Any]:
    retr = json.loads((out / "retrieval" / "metrics.json").read_text(encoding="utf-8"))
    gen_metrics = json.loads((out / "generation" / "metrics.json").read_text(encoding="utf-8"))
    gen_run = json.loads((out / "generation" / "run.json").read_text(encoding="utf-8"))
    summary = {
        "retrieval": {s: retr[s]["overall"] for s in ("within", "corpus")},
        "generation": {
            "overall": gen_metrics["overall"],
            "by_answer_type": gen_metrics["by_answer_type"],
            "abstention": gen_metrics["abstention"],
            "redacted_handled": gen_metrics.get("redacted_handled"),
        },
        "portfolio": {
            q: {
                "correct": v["score"]["correct"],
                "of": v["score"]["of"],
                "template": v["template"],
                "rejected_template": v["rejected_template"],
            }
            for q, v in portfolio.items()
        },
        "cost_usd": {
            "generation": gen_run["generation_cost_usd"],
            "grading": gen_run["grading_cost_usd"],
            "portfolio": round(sum(v["cost_usd"] for v in portfolio.values()), 4),
        },
        "git_sha": gen_run["git_sha"],
        "config_hash": gen_run["config_hash"],
        "caveats": [
            "test abstention rests on 3 absent questions: indicative only",
            "correctness is LLM-graded (pinned grader), not hand-graded",
            "portfolio route refuses 'subset and the rest' questions (LIMITATIONS §12)",
        ],
    }
    (out / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    o, ab = gen_metrics["overall"], gen_metrics["abstention"]
    lines = [
        "# Final run (test split)",
        "",
        f"git {gen_run['git_sha']}, G0.2 config hash {gen_run['config_hash']}.",
        "",
        "| Retrieval | R@5 | R@1 | MRR |",
        "|---|---|---|---|",
        *(
            f"| {s} | {retr[s]['overall']['recall@5']:.3f} | {retr[s]['overall']['recall@1']:.3f} |"
            f" {retr[s]['overall']['mrr']:.3f} |"
            for s in ("within", "corpus")
        ),
        "",
        f"Generation: grades {o.get('grades')}, abstention precision {ab['precision']},"
        f" recall {ab['recall']} (on {ab['absent']} absent questions, indicative only).",
        "",
        *(
            f"Portfolio {q}: {v['score']['correct']}/{v['score']['of']} contracts correct."
            for q, v in portfolio.items()
        ),
        "",
        f"Cost: ${summary['cost_usd']}.",
    ]
    (out / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return summary


def main() -> int:
    ap = argparse.ArgumentParser()
    add_final_flag(ap)
    args = ap.parse_args()
    guard_final(args.final)
    est = estimate()
    if not args.final:
        print("Dry run. Nothing is run without --final.")
        for c in commands():
            print("  " + " ".join(c[1:]))
        n = est["portfolio"]
        print(f"  portfolio route for {n} test portfolio question(s), hold-out register")
        print(json.dumps(est, indent=2))
        return 0
    if not clean_tree():
        raise SystemExit("the final run needs a clean git tree (dirty runs are discarded)")
    out = RESULTS / OUT
    if out.exists():
        raise SystemExit(f"{out} already exists: the final run happens once")
    for c in commands():
        print("$ " + " ".join(c), flush=True)
        subprocess.run(c, check=True)
    portfolio = run_portfolio(out / "portfolio")
    summary = summarise(out, portfolio)
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
