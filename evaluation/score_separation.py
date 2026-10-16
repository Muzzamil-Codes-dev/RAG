"""Report how a run's within-contract scores separate absent from answered questions.

    uv run python evaluation/score_separation.py RUN_ID [RUN_ID ...]

Signals per unit: the top-1 score and the top-1 minus top-2 margin, within the selected
contract. Groups: answered, redacted and absent (answer_type). For reranked runs the
scores are raw cross-encoder logits. Prints distributions, AUC and the best-balanced-
accuracy threshold for answered vs absent, and writes score_separation.json into the run
directory. Report only: no threshold is adopted (CLAUDE.md).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from contract_intel.evaluation.separation import auc, best_threshold, summary

RESULTS = Path("evaluation/results")


def signals(run: Path) -> dict[str, dict[str, list[float]]]:
    out: dict[str, dict[str, list[float]]] = {}
    for line in (run / "per_question.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        scores = [item["score"] for item in r["within"]["ranked"]]
        if len(scores) < 2:
            continue
        group = out.setdefault(r["answer_type"], {"top1": [], "margin": []})
        group["top1"].append(scores[0])
        group["margin"].append(scores[0] - scores[1])
    return out


def main() -> int:
    for run_id in sys.argv[1:]:
        run = RESULTS / run_id
        sig = signals(run)
        report: dict[str, Any] = {"run": run_id, "signals": {}}
        print(f"\n{run_id}")
        for name in ("top1", "margin"):
            block: dict[str, Any] = {t: summary(sig.get(t, {}).get(name, [])) for t in sig}
            answered, absent = sig["answered"][name], sig.get("absent", {}).get(name, [])
            if absent:
                block["auc_answered_vs_absent"] = round(auc(answered, absent), 3)
                block["best_threshold"] = best_threshold(answered, absent)
            report["signals"][name] = block
            print(f"  {name}:")
            for t in ("answered", "redacted", "absent"):
                if t in block:
                    s = block[t]
                    print(
                        f"    {t:<9} n={s['n']:<3} min {s.get('min')} p25 {s.get('p25')} "
                        f"median {s.get('median')} p75 {s.get('p75')} max {s.get('max')}"
                    )
            if absent:
                bt = block["best_threshold"]
                print(
                    f"    AUC answered>absent {block['auc_answered_vs_absent']}; best threshold "
                    f"{bt['threshold']:.4f}: balanced acc {bt['balanced_accuracy']:.3f} "
                    f"(answered kept {bt['answered_kept']:.2f}, absent caught "
                    f"{bt['absent_caught']:.2f}), separates={bt['separates']}"
                )
        (run / "score_separation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
