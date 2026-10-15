"""Write reports/failures/<run_id>.md for a retrieval run.

    uv run python evaluation/failures.py RUN_ID

Lists every failed unit (a gold clause missing from the within-contract top 5) with the
gold clause text, the top 5 retrieved chunks with scores, retrieval signals and its
failure_category. Labels live in reports/failures/<run_id>.labels.yaml; a missing label
file is created with signal-based suggestions marked "suggested", which must be reviewed
and replaced by a one-line reason before the report is final.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import yaml

from contract_intel.evaluation.failures import (
    FAILURE_CATEGORIES,
    best_rank,
    failed_rows,
    hittable,
    validate_labels,
)
from contract_intel.evaluation.gold import load_gold
from contract_intel.evaluation.retrieval_eval import build_units
from contract_intel.evaluation.retrieval_metrics import Retrieved
from contract_intel.retrieval.corpus import load_contract

RESULTS = Path("evaluation/results")
REPORTS = Path("reports/failures")
GOLD = Path("evaluation/gold/questions.csv")
SILVER = Path("evaluation/silver/questions.jsonl")
CLAUSE_CHARS, CHUNK_CHARS = 1200, 400


def _clip(text: str, n: int) -> str:
    text = " ".join(text.split())
    return text if len(text) <= n else text[:n] + " [...]"


def _suggest(signals: dict[str, Any]) -> str:
    if not all(signals["hittable"].values()):
        return "chunking"
    rank = signals["best_rank_within"]
    return "ranking" if rank is not None and rank <= 10 else "embedding"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("run_id")
    args = ap.parse_args()
    run_dir = RESULTS / args.run_id
    run = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    rows = [json.loads(x) for x in (run_dir / "per_question.jsonl").read_text("utf-8").splitlines()]
    chunks = [json.loads(x) for x in (run_dir / "chunks.jsonl").read_text("utf-8").splitlines()]
    if run["dataset"] == "silver":
        lines = SILVER.read_text(encoding="utf-8").splitlines()
        records = [json.loads(x) for x in lines if x.strip()]
    else:
        records = [r for r in load_gold(GOLD) if r["split"] == run["split"]]
    by_qid = {r["question_id"]: r for r in records}

    failures = failed_rows(rows)
    failed_records = [by_qid[q] for q in sorted({r["question_id"] for r in failures})]
    contracts = {cid for rec in failed_records for cid in rec["contract_ids"]}
    corpus = {cid: load_contract(cid) for cid in sorted(contracts)}
    units = {u.unit_id: u for u in build_units(failed_records, corpus)}
    chunk_by_id = {c["chunk_id"]: c for c in chunks}
    per_contract: dict[str, list[Retrieved]] = {}
    for c in chunks:
        per_contract.setdefault(c["contract_id"], []).append(
            Retrieved(
                c["chunk_id"], c["contract_id"], (c["char_start"], c["char_end"]), c["token_count"]
            )
        )

    signals: dict[str, dict[str, Any]] = {}
    for r in failures:
        unit = units[r["unit_id"]]
        signals[r["unit_id"]] = {
            "best_rank_within": best_rank(r),
            "best_rank_corpus": best_rank(r, "corpus"),
            "hittable": {
                t.clause_id: hittable(t, per_contract[unit.contract_id]) for t in unit.targets
            },
            "contract_chunks": len(per_contract[unit.contract_id]),
        }

    REPORTS.mkdir(parents=True, exist_ok=True)
    labels_path = REPORTS / f"{args.run_id}.labels.yaml"
    if labels_path.exists():
        labels = yaml.safe_load(labels_path.read_text(encoding="utf-8")) or {}
    else:
        labels = {
            u: {"failure_category": _suggest(s), "reason": "suggested from signals; review"}
            for u, s in signals.items()
        }
        labels_path.write_text(yaml.safe_dump(labels, sort_keys=True, width=1000), encoding="utf-8")
    problems = validate_labels(labels, [r["unit_id"] for r in failures])

    counts = Counter(str(labels.get(r["unit_id"], {}).get("failure_category")) for r in failures)
    by_q_category = Counter(r["category"] for r in failures)
    scored = sum(1 for r in rows if r["scored"])
    out = [
        f"# Retrieval failures: {args.run_id}",
        "",
        f"Dataset {run['dataset']}, split {run['split']}, git {run['git_sha'][:7]}, "
        f"index {run['index_version'][:32]}...",
        "",
        f"A failure is a scored unit with within-contract Recall@5 < 1. "
        f"{len(failures)} of {scored} scored units failed.",
        "",
        "| failure_category | count |",
        "|-|-|",
        *[f"| {c} | {counts.get(c, 0)} |" for c in FAILURE_CATEGORIES],
        "",
        "| question category | failures |",
        "|-|-|",
        *[f"| {c} | {n} |" for c, n in sorted(by_q_category.items())],
        "",
    ]
    if problems:
        out += ["**Label problems:**", "", *[f"- {p}" for p in problems], ""]
    for r in failures:
        uid = r["unit_id"]
        unit = units[uid]
        rec = by_qid[r["question_id"]]
        contract = corpus[unit.contract_id]
        sig = signals[uid]
        label = labels.get(uid, {})
        category = label.get("failure_category", "UNLABELLED")
        out += [
            f"## {uid} ({r['category']}, {r['answer_type']})",
            "",
            f"**failure_category: {category}** - {label.get('reason', '')}",
            "",
            f"- Question: {rec['question']}",
            f"- Gold answer: {rec.get('answer') or '(none)'}",
            f"- Recall@5 within {r['within']['recall@5']:.2f}; best gold rank within "
            f"{sig['best_rank_within'] or '>10'}, corpus {sig['best_rank_corpus'] or '>10'}; "
            f"{sig['contract_chunks']} chunks in {unit.contract_id}",
            f"- Hittable by any chunk: {', '.join(f'{k} {v}' for k, v in sig['hittable'].items())}",
            "",
        ]
        for t in unit.targets:
            text = contract.text[t.span[0] : t.span[1]]
            out += [
                f"Gold {t.clause_id} ({t.span[1] - t.span[0]} chars):",
                "",
                f"> {_clip(text, CLAUSE_CHARS)}",
                "",
            ]
        out += ["Top 5 within the contract:", ""]
        for rank, item in enumerate(r["within"]["ranked"][:5], 1):
            c = chunk_by_id[item["chunk_id"]]
            hits = ", ".join(item["hits"]) or "no hit"
            excerpt = _clip(contract.text[c["char_start"] : c["char_end"]], CHUNK_CHARS)
            out.append(
                f"{rank}. `{item['chunk_id']}` score {item['score']:.4f} ({hits}): {excerpt}"
            )
        out.append("")
    path = REPORTS / f"{args.run_id}.md"
    path.write_text("\n".join(out), encoding="utf-8")
    print(f"{len(failures)} failures -> {path}; labels {labels_path}")
    for p in problems:
        print(f"  {p}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
