"""Recompute gold_in_evidence for stored generation runs with the corrected definition.

    uv run python evaluation/recompute_gold_coverage.py G0_dev G0_dev_rerun G0.1_dev ...

The stored rows keep each evidence unit's chunk ID; the chunk spans come from the same
retrieval v1 corpus the runs used. Writes evaluation/results/<run>_coverage/coverage.json
and leaves the run itself untouched. Must be run on the parse the runs used.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import yaml

from contract_intel.evaluation.generation_metrics import gold_coverage
from contract_intel.evaluation.gold import load_gold
from contract_intel.evaluation.retrieval_eval import build_units
from contract_intel.retrieval.corpus import load_contract, split_contracts
from contract_intel.retrieval.system import RetrievalV1

RESULTS = Path("evaluation/results")
GOLD = Path("evaluation/gold/questions.csv")
CACHE = Path("data/cache/embeddings")


def main() -> int:
    runs = sys.argv[1:]
    corpus = {cid: load_contract(cid) for cid in split_contracts("dev")}
    cfg = yaml.safe_load(Path("experiments/configs/R3b.yaml").read_text(encoding="utf-8"))
    chunks = {c.chunk_id: c for c in RetrievalV1(corpus, cfg, CACHE).chunks}
    records = [r for r in load_gold(GOLD) if r["split"] == "dev"]
    targets = {u.unit_id: u for u in build_units(records, corpus)}
    spans = {c.clause_id: (c.char_start, c.char_end) for k in corpus.values() for c in k.clauses}
    for run in runs:
        lines = (RESULTS / run / "per_question.jsonl").read_text(encoding="utf-8").splitlines()
        rows = [json.loads(line) for line in lines]
        out: list[dict[str, Any]] = []
        for r in rows:
            if r["answer_type"] == "absent":
                continue
            cids, qid = r["contract_ids"], r["question_id"]
            gold = {
                cid: [
                    t.clause_id for t in targets[qid if len(cids) == 1 else f"{qid}:{cid}"].targets
                ]
                if (qid if len(cids) == 1 else f"{qid}:{cid}") in targets
                else []
                for cid in cids
            }
            units = {
                cid: [
                    (chunks[e["chunk_id"]].char_start, chunks[e["chunk_id"]].char_end)
                    for e in r["evidence"]
                    if e["contract_id"] == cid
                ]
                for cid in cids
            }
            quoted = {
                t.clause_id: list(t.quotes)
                for cid in cids
                for uid in (qid if len(cids) == 1 else f"{qid}:{cid}",)
                if uid in targets
                for t in targets[uid].targets
            }
            cov = gold_coverage(gold, units, spans, quoted)
            out.append(
                {
                    "question_id": qid,
                    "category": r["category"],
                    "answer_type": r["answer_type"],
                    "old": r["gold_in_evidence"],
                    "each": cov["each"],
                    "all": cov["all"],
                    "covered": cov["covered"],
                }
            )
        n = len(out)
        summary = {
            "run": run,
            "scored_questions": n,
            "gold_in_evidence_old": sum(o["old"] for o in out) / n,
            "gold_in_evidence": sum(o["each"] for o in out) / n,
            "gold_all_in_evidence": sum(o["all"] for o in out) / n,
            "changed": [o["question_id"] for o in out if o["old"] != o["each"]],
            "not_all_covered": [o["question_id"] for o in out if not o["all"]],
            "per_question": out,
        }
        dest = RESULTS / f"{run}_coverage"
        dest.mkdir(parents=True, exist_ok=True)
        (dest / "coverage.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(json.dumps({k: v for k, v in summary.items() if k != "per_question"}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
