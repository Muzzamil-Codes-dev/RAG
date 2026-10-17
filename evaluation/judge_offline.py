"""Offline benchmark of the G0.3 entailment judge on stored answers (judge calls only).

    uv run python evaluation/judge_offline.py experiments/configs/G0.3.yaml OUT_NAME \
        G0.2_dev reports/G0.2_human_grading.csv reports/G0.2_human_grading_round2.csv \
        --extra G0.1_dev:Q107

Runs the judge on each stored final answer of the hand-graded questions (and any --extra
RUN:QID), exactly as the G0.3 pipeline would after the deterministic checks: abstentions
(no claims) are not judged. Clause texts come from the current parse, which every judged
contract shares with the run that produced the answer. Writes
evaluation/results/<OUT_NAME>/{per_question.jsonl,summary.json}. Dev only: refuses any
question whose gold split is not dev.
"""

from __future__ import annotations

import argparse
import csv
import json
import time
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

from contract_intel.evaluation.gold import load_gold
from contract_intel.generation.context import clause_texts
from contract_intel.providers.openai_provider import OpenAIProvider
from contract_intel.retrieval.corpus import load_contract
from contract_intel.validation.entailment import BLOCKING, EntailmentJudge

RESULTS = Path("evaluation/results")
GOLD = Path("evaluation/gold/questions.csv")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("config", type=Path)
    ap.add_argument("out_name")
    ap.add_argument("run")
    ap.add_argument("csvs", nargs="+", type=Path)
    ap.add_argument("--extra", action="append", default=[], help="RUN:QID, no human grade")
    args = ap.parse_args()
    load_dotenv()
    jc = yaml.safe_load(args.config.read_text(encoding="utf-8"))["validation"]["entailment_judge"]
    judge = EntailmentJudge(
        OpenAIProvider(
            jc["model"],
            jc["price_in_per_mtok"],
            jc["price_out_per_mtok"],
            temperature=jc.get("temperature"),
            seed=jc.get("seed"),
            reasoning_effort=jc.get("reasoning_effort"),
        ),
        Path(jc["prompt"]).read_text(encoding="utf-8"),
        int(jc.get("max_tokens", 4000)),
    )
    gold = {r["question_id"]: r for r in load_gold(GOLD)}
    human: dict[str, dict[str, str]] = {}
    for path in args.csvs:
        with path.open(encoding="utf-8-sig", newline="") as fh:
            human.update({r["question_id"]: r for r in csv.DictReader(fh)})
    targets = [(args.run, q) for q in sorted(human)] + [
        tuple(e.split(":", 1))
        for e in args.extra  # type: ignore[misc]
    ]
    stored: dict[str, dict[str, Any]] = {}
    corpus: dict[str, Any] = {}
    out = []
    for run, qid in targets:
        if gold[qid]["split"] != "dev":
            raise SystemExit(f"{qid} is not a dev question")
        if run not in stored:
            lines = (RESULTS / run / "per_question.jsonl").read_text(encoding="utf-8")
            stored[run] = {r["question_id"]: r for r in map(json.loads, lines.splitlines())}
        r = stored[run][qid]
        final = r["final"]
        row: dict[str, Any] = {
            "run": run,
            "question_id": qid,
            "category": r["category"],
            "answer_type": r["answer_type"],
            "status": final["status"],
            "human_grade": human[qid]["human_grade"] if qid in human and run == args.run else None,
            "human_notes": human[qid]["human_notes"] if qid in human and run == args.run else None,
            "cited": sorted({c["clause_id"] for cl in final["claims"] for c in cl["citations"]}),
            "gold": r["gold_clause_ids"],
        }
        if not final["claims"]:
            row.update({"judged": False, "outcome": "not judged (no claims)"})
            out.append(row)
            print(f"{qid}: not judged ({final['status']})", flush=True)
            continue
        cids = r["contract_ids"]
        texts: dict[str, str] = {}
        headings: dict[str, str] = {}
        for cid in cids:
            if cid not in corpus:
                corpus[cid] = load_contract(cid)
            c = corpus[cid]
            ids = [i for e in r["evidence"] if e["contract_id"] == cid for i in e["clause_ids"]]
            texts.update(clause_texts(ids, c.clauses, c.text))
            headings.update({k.clause_id: " > ".join(k.heading_path) for k in c.clauses})
        start = time.perf_counter()
        verdict = judge.judge(gold[qid]["question"], final, texts, headings, cids)
        latency = (time.perf_counter() - start) * 1000
        blocked = [i for i, v in verdict.verdicts.items() if v["verdict"] in BLOCKING]
        row.update(
            {
                "judged": True,
                "outcome": "block" if verdict.failures else "pass",
                "blocking_items": blocked,
                "partial_items": [
                    i for i, v in verdict.verdicts.items() if v["verdict"] == "partially_supported"
                ],
                "verdicts": verdict.verdicts,
                "items": [i.__dict__ for i in verdict.items],
                "failures": verdict.failures,
                "cost_usd": verdict.usage.cost_usd if verdict.usage else 0.0,
                "tokens": [verdict.usage.input_tokens, verdict.usage.output_tokens]
                if verdict.usage
                else [0, 0],
                "latency_ms": round(latency, 1),
                "judge_model": verdict.usage.model if verdict.usage else None,
            }
        )
        out.append(row)
        print(f"{qid}: {row['outcome']} {blocked}", flush=True)
    dest = RESULTS / args.out_name
    dest.mkdir(parents=True, exist_ok=True)
    with (dest / "per_question.jsonl").open("w", encoding="utf-8") as fh:
        for row in out:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    judged = [r for r in out if r["judged"]]
    summary = {
        "config": str(args.config),
        "judge_model": jc["model"],
        "prompt": jc["prompt"],
        "rows": len(out),
        "judged": len(judged),
        "blocked": sum(r["outcome"] == "block" for r in judged),
        "cost_usd": round(sum(r["cost_usd"] for r in judged), 4),
        "cost_usd_per_judged": round(sum(r["cost_usd"] for r in judged) / len(judged), 5),
        "latency_ms_mean": round(sum(r["latency_ms"] for r in judged) / len(judged), 1),
        "latency_ms_max": max(r["latency_ms"] for r in judged),
        "tokens_in": sum(r["tokens"][0] for r in judged),
        "tokens_out": sum(r["tokens"][1] for r in judged),
    }
    (dest / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
