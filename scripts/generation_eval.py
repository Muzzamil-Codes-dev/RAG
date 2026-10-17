"""G0 generation evaluation on the dev split.

    uv run python scripts/generation_eval.py experiments/configs/G0.yaml --run-id G0_dev

Needs the selected provider's API key (OPENAI_API_KEY or ANTHROPIC_API_KEY) in .env,
which is gitignored. Retrieval is frozen
retrieval v1; the top-5 evidence for every question is checked against the committed R3b
run before any API call. Writes evaluation/results/<run_id>/ with per_question.jsonl,
metrics.json, run.json and, unless --skip-grading, LLM grades. The test split runs only
with --final (and generation is not run on test before the final write-up).
Logs carry IDs, statuses, token counts and latency, never question or clause text.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import logging
import random
import subprocess
import sys
import time
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

from contract_intel.evaluation.freeze import add_final_flag, guard_final
from contract_intel.evaluation.generation_metrics import (
    ABSTAIN_STATUS,
    abstention,
    citation_scores,
    gold_coverage,
    redacted_handled,
)
from contract_intel.evaluation.gold import load_gold
from contract_intel.evaluation.grader import grade
from contract_intel.evaluation.retrieval_eval import build_units
from contract_intel.generation.context import clause_texts, evidence_unit
from contract_intel.generation.pipeline import answer_question
from contract_intel.providers.anthropic_provider import AnthropicProvider
from contract_intel.providers.base import LLMProvider
from contract_intel.providers.openai_provider import OpenAIProvider
from contract_intel.retrieval.corpus import load_contract, split_contracts
from contract_intel.retrieval.system import RetrievalV1
from contract_intel.validation.entailment import EntailmentJudge

GOLD = Path("evaluation/gold/questions.csv")
RESULTS = Path("evaluation/results")
CACHE = Path("data/cache/embeddings")
log = logging.getLogger("generation_eval")


def _git() -> dict[str, Any]:
    sha = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout
    dirty = subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=no"], capture_output=True, text=True
    ).stdout
    return {"git_sha": sha.strip(), "git_dirty": bool(dirty.strip())}


def _provider(c: dict[str, Any]) -> LLMProvider:
    if c["provider"] == "anthropic":
        return AnthropicProvider(
            c["model"], c["effort"], c["thinking"], c["price_in_per_mtok"], c["price_out_per_mtok"]
        )
    if c["provider"] == "openai":
        return OpenAIProvider(
            c["model"],
            c["price_in_per_mtok"],
            c["price_out_per_mtok"],
            temperature=c.get("temperature"),
            seed=c.get("seed"),
            reasoning_effort=c.get("reasoning_effort"),
        )
    raise SystemExit(f"unknown provider {c['provider']!r}")


def check_retrieval(rows: Sequence[dict[str, Any]], run: str) -> list[str]:
    """Mismatches between generation evidence and the committed retrieval run's top 5."""
    ref = {
        r["unit_id"]: [i["chunk_id"] for i in r["within"]["ranked"][:5]]
        for r in map(
            json.loads, (RESULTS / run / "per_question.jsonl").read_text("utf-8").splitlines()
        )
    }
    bad = []
    for row in rows:
        for cid in row["contract_ids"]:
            unit = (
                row["question_id"]
                if len(row["contract_ids"]) == 1
                else f"{row['question_id']}:{cid}"
            )
            got = [e["chunk_id"] for e in row["evidence"] if e["contract_id"] == cid]
            if unit in ref and ref[unit] != got:
                bad.append(unit)
    return bad


def _summary(rows: Sequence[dict[str, Any]]) -> dict[str, Any]:
    def mean(xs: Sequence[float | None]) -> float | None:
        vals = [x for x in xs if x is not None]
        return sum(vals) / len(vals) if vals else None

    def block(group: Sequence[dict[str, Any]]) -> dict[str, Any]:
        quotes = sum(r["quotes_first"] for r in group)
        graded = [
            r for r in group if r.get("grade") in ("correct", "partially_correct", "incorrect")
        ]
        scored = [r for r in group if r["answer_type"] != "absent"]
        return {
            "n": len(group),
            "schema_success_first": mean([float(r["schema_ok_first"]) for r in group]),
            "quote_validity_first": (sum(r["quotes_valid_first"] for r in group) / quotes)
            if quotes
            else None,
            "numeric_pass_first": mean([float(r["numeric_ok_first"]) for r in group]),
            "retry_rate": mean([float(r["retried"]) for r in group]),
            "abstention_rate": mean([float(r["abstained"]) for r in group]),
            "abstained_by_validation": sum(1 for r in group if r["abstained_by_validation"]),
            "citation_precision": mean([r["citation"]["precision"] for r in scored]),
            "citation_recall": mean([r["citation"]["recall"] for r in scored]),
            "citation_precision_lenient": mean(
                [r["citation"]["precision_lenient"] for r in scored]
            ),
            "citation_recall_lenient": mean([r["citation"]["recall_lenient"] for r in scored]),
            "gold_in_evidence": mean([float(r["gold_in_evidence"]) for r in scored]),
            "gold_all_in_evidence": mean(
                [float(r["gold_all_in_evidence"]) for r in scored if "gold_all_in_evidence" in r]
            ),
            "grades": {
                g: sum(1 for r in graded if r["grade"] == g)
                for g in ("correct", "partially_correct", "incorrect")
            },
            "tokens_in": sum(r["tokens_in"] for r in group),
            "tokens_out": sum(r["tokens_out"] for r in group),
            "cost_usd": round(sum(r["cost_usd"] for r in group), 4),
            "latency_ms_mean": mean([r["latency_ms"] for r in group]),
        }

    out: dict[str, Any] = {"overall": block(rows), "by_category": {}, "by_answer_type": {}}
    for key, name in (("category", "by_category"), ("answer_type", "by_answer_type")):
        for value in sorted({r[key] for r in rows}):
            out[name][value] = block([r for r in rows if r[key] == value])
    out["abstention"] = abstention(rows)
    red = [r for r in rows if r["answer_type"] == "redacted"]
    out["redacted_handled"] = {
        "n": len(red),
        "handled": sum(1 for r in red if r["redacted_handled"]),
    }
    return out


def run_questions(
    records: Sequence[dict[str, Any]],
    corpus: dict[str, Any],
    retrieve: Callable[[str, int, str | None], list[tuple[Any, float]]],
    generator: LLMProvider,
    system_prompt: str,
    top_units: int,
    grader: LLMProvider | None = None,
    absence_rule: bool = False,
    judge: EntailmentJudge | None = None,
) -> list[dict[str, Any]]:
    gold_targets = {u.unit_id: u for u in build_units(records, corpus)}
    rows = []
    for rec in records:
        qid, cids = rec["question_id"], list(rec["contract_ids"])
        units, evidence, spans = [], [], []
        for cid in cids:
            for chunk, score in retrieve(rec["question"], top_units, cid):
                label = f"E{len(units) + 1}"
                u = evidence_unit(
                    label,
                    cid,
                    (chunk.char_start, chunk.char_end),
                    corpus[cid].text,
                    corpus[cid].clauses,
                )
                units.append(u)
                spans.append((cid, (chunk.char_start, chunk.char_end)))
                evidence.append(
                    {
                        "label": label,
                        "contract_id": cid,
                        "chunk_id": chunk.chunk_id,
                        "score": round(score, 6),
                        "clause_ids": list(u.clause_ids),
                    }
                )
        texts: dict[str, str] = {}
        for cid in cids:
            ids = [c for u in units if u.contract_id == cid for c in u.clause_ids]
            texts.update(clause_texts(ids, corpus[cid].clauses, corpus[cid].text))
        headings = {
            c.clause_id: " > ".join(c.heading_path) for cid in cids for c in corpus[cid].clauses
        }
        start = time.perf_counter()
        out = answer_question(
            rec["question"],
            units,
            texts,
            generator,
            system_prompt,
            comparison=len(cids) > 1,
            absence_rule=absence_rule,
            judge=judge,
            clause_headings=headings,
        )
        first = out.attempts[0]
        first_data = first["data"] or {}
        quotes = [c for claim in first_data.get("claims", []) for c in claim.get("citations", [])]
        bad_quotes = sum(
            1
            for f in first["failures"]
            if f.startswith("quote not in") or f.startswith("unknown clause")
        )
        gold_by_contract: dict[str, list[str]] = {}
        for cid in cids:
            unit = qid if len(cids) == 1 else f"{qid}:{cid}"
            gold_by_contract[cid] = (
                [t.clause_id for t in gold_targets[unit].targets] if unit in gold_targets else []
            )
        gold = [g for cid in cids for g in gold_by_contract[cid]]
        coverage = gold_coverage(
            gold_by_contract,
            {cid: [s for c, s in spans if c == cid] for cid in cids},
            {c.clause_id: (c.char_start, c.char_end) for cid in cids for c in corpus[cid].clauses},
            {
                t.clause_id: list(t.quotes)
                for cid in cids
                for unit_id in (qid if len(cids) == 1 else f"{qid}:{cid}",)
                if unit_id in gold_targets
                for t in gold_targets[unit_id].targets
            },
        )
        parent = {c.clause_id: c.parent_id for cid in cids for c in corpus[cid].clauses}
        cited = [c["clause_id"] for claim in out.final["claims"] for c in claim["citations"]]
        row: dict[str, Any] = {
            "question_id": qid,
            "category": rec["category"],
            "answer_type": rec.get("answer_type", "answered"),
            "contract_ids": cids,
            "evidence": evidence,
            "gold_clause_ids": gold,
            # Own text of a gold clause inside a unit of its own contract (every contract with
            # gold for comparisons); ancestor headings and slivers do not count.
            "gold_in_evidence": coverage["each"],
            "gold_all_in_evidence": coverage["all"],
            "gold_covered": coverage["covered"],
            "final": out.final,
            "retried": out.retried,
            "abstained": out.final["status"] == ABSTAIN_STATUS,
            "abstained_by_validation": out.abstained_by_validation,
            "closest_clauses": out.closest_clauses,
            "attempt_failures": [a["failures"] for a in out.attempts],
            # Raw structured output per attempt, so a validator change can be re-scored offline.
            "attempt_outputs": [a["data"] for a in out.attempts],
            "attempt_judgements": [a.get("judge") for a in out.attempts],
            "attempt_statuses": [(a["data"] or {}).get("status") for a in out.attempts],
            "schema_ok_first": not any(f.startswith("schema") for f in first["failures"]),
            "quotes_first": len(quotes),
            "quotes_valid_first": len(quotes) - bad_quotes,
            "numeric_ok_first": not any(
                f.startswith("number not quoted") for f in first["failures"]
            ),
            "citation": citation_scores(cited, gold, parent)
            if gold
            else {
                "precision": None,
                "recall": None,
                "precision_lenient": None,
                "recall_lenient": None,
            },
            "redacted_handled": redacted_handled(out.final, gold, parent)
            if rec.get("answer_type") == "redacted"
            else None,
            "tokens_in": sum(a["usage"]["input_tokens"] for a in out.attempts),
            "tokens_out": sum(a["usage"]["output_tokens"] for a in out.attempts),
            "cost_usd": sum(a["usage"]["cost_usd"] for a in out.attempts),
            "judge_cost_usd": sum(
                (a.get("judge") or {}).get("usage", {}).get("cost_usd", 0.0)
                if (a.get("judge") or {}).get("usage")
                else 0.0
                for a in out.attempts
            ),
            "latency_ms": round((time.perf_counter() - start) * 1000, 1),
            "stop_reasons": [a["usage"]["stop_reason"] for a in out.attempts],
            "system_fingerprints": [
                a["usage"].get("extra", {}).get("system_fingerprint") for a in out.attempts
            ],
        }
        if grader is not None:
            g, usage = grade(grader, rec["question"], rec.get("answer"), out.final)
            row.update(
                {
                    "grade": g["grade"],
                    "grade_reason": g["reason"],
                    "grader_cost_usd": usage.cost_usd,
                    "grader_tokens": [usage.input_tokens, usage.output_tokens],
                }
            )
        log.info(
            "q %s status=%s retried=%s by_validation=%s tokens=%d/%d cost=%.4f ms=%.0f grade=%s",
            qid,
            out.final["status"],
            out.retried,
            out.abstained_by_validation,
            row["tokens_in"],
            row["tokens_out"],
            row["cost_usd"],
            row["latency_ms"],
            row.get("grade"),
        )
        rows.append(row)
    return rows


def write_human_sample(
    rows: Sequence[dict[str, Any]], records: dict[str, Any], n: int, seed: int, path: Path
) -> list[str]:
    ids = sorted(r["question_id"] for r in rows)
    pick = sorted(random.Random(seed).sample(ids, min(n, len(ids))))
    by_id = {r["question_id"]: r for r in rows}
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(
            [
                "question_id",
                "category",
                "answer_type",
                "question",
                "gold_answer",
                "system_status",
                "system_answer",
                "system_claims_with_citations",
                "human_grade",
                "human_notes",
            ]
        )
        for qid in pick:
            r, rec = by_id[qid], records[qid]
            claims = " | ".join(
                f"{c['text']} ["
                + "; ".join(f'{x["clause_id"]}: "{x["quote"]}"' for x in c["citations"])
                + "]"
                for c in r["final"]["claims"]
            )
            w.writerow(
                [
                    qid,
                    r["category"],
                    r["answer_type"],
                    rec["question"],
                    rec.get("answer") or "(no answer: not in the contract)",
                    r["final"]["status"],
                    r["final"]["answer"],
                    claims,
                    "",
                    "",
                ]
            )
    return pick


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("config", type=Path)
    ap.add_argument("--run-id")
    ap.add_argument("--skip-grading", action="store_true")
    ap.add_argument("--human-sample", type=Path, help="write the blind hand-grading CSV here")
    add_final_flag(ap)
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    guard_final(args.final)
    cfg = yaml.safe_load(args.config.read_text(encoding="utf-8"))
    split = "test" if args.final else cfg["split"]
    if split != "dev" and not args.final:
        raise SystemExit("the test split runs only with --final")

    from dotenv import load_dotenv

    load_dotenv()
    git = _git()
    rcfg = yaml.safe_load(Path(cfg["retrieval_config"]).read_text(encoding="utf-8"))
    corpus = {cid: load_contract(cid) for cid in split_contracts(split)}
    retrieval = RetrievalV1(corpus, rcfg, CACHE)
    records = [r for r in load_gold(GOLD) if r["split"] == split and r["category"] != "portfolio"]
    system_prompt = Path(cfg["generator"]["prompt"]).read_text(encoding="utf-8")
    generator = _provider(cfg["generator"])
    grader = None if args.skip_grading else _provider(cfg["grader"])
    judge_cfg = cfg.get("validation", {}).get("entailment_judge")
    if judge_cfg and not judge_cfg.get("enabled", False):
        judge_cfg = None  # present but disabled (G0.3 not retained)
    judge = (
        EntailmentJudge(
            _provider(judge_cfg),
            Path(judge_cfg["prompt"]).read_text(encoding="utf-8"),
            int(judge_cfg.get("max_tokens", 4000)),
        )
        if judge_cfg
        else None
    )

    # Fail fast if generation would not see the evaluated retrieval: compare before any API call.
    probe = []
    for rec in records:
        ev = [
            {"contract_id": cid, "chunk_id": c.chunk_id}
            for cid in rec["contract_ids"]
            for c, _ in retrieval.retrieve(rec["question"], cfg["context"]["top_units"], cid)
        ]
        probe.append(
            {
                "question_id": rec["question_id"],
                "contract_ids": list(rec["contract_ids"]),
                "evidence": ev,
            }
        )
    mismatch = check_retrieval(probe, cfg["retrieval_check_run"])
    if mismatch:
        raise SystemExit(f"retrieval differs from {cfg['retrieval_check_run']} for {mismatch[:10]}")
    log.info("retrieval matches %s for %d questions", cfg["retrieval_check_run"], len(probe))

    started = time.perf_counter()
    rows = run_questions(
        records,
        corpus,
        retrieval.retrieve,
        generator,
        system_prompt,
        cfg["context"]["top_units"],
        grader,
        absence_rule=bool(cfg.get("validation", {}).get("absence_rule", False)),
        judge=judge,
    )
    metrics = _summary(rows)
    run_id = (
        args.run_id or f"{cfg['run_name']}_{split}_{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}"
    )
    out = RESULTS / run_id
    out.mkdir(parents=True, exist_ok=True)
    (out / "metrics.json").write_text(
        json.dumps(metrics, indent=2, sort_keys=True), encoding="utf-8"
    )
    with (out / "per_question.jsonl").open("w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")
    (out / "config.resolved.yaml").write_text(yaml.safe_dump(cfg, sort_keys=True), encoding="utf-8")
    prompt_hash = hashlib.sha256(system_prompt.encode()).hexdigest()
    run = {
        "run_id": run_id,
        **git,
        "config_hash": hashlib.sha256(json.dumps(cfg, sort_keys=True).encode()).hexdigest(),
        "prompt_sha256": prompt_hash,
        "generator_model": cfg["generator"]["model"],
        "absence_rule": bool(cfg.get("validation", {}).get("absence_rule", False)),
        "grader_model": None if args.skip_grading else cfg["grader"]["model"],
        "judge_model": judge_cfg["model"] if judge_cfg else None,
        "judge_cost_usd": round(sum(r.get("judge_cost_usd", 0.0) for r in rows), 4),
        "embedding_revision": retrieval.model_revision,
        "split": split,
        "questions": len(rows),
        "elapsed_seconds": round(time.perf_counter() - started, 1),
        "generation_cost_usd": round(sum(r["cost_usd"] for r in rows), 4),
        "grading_cost_usd": round(sum(r.get("grader_cost_usd", 0.0) for r in rows), 4),
    }
    (out / "run.json").write_text(json.dumps(run, indent=2), encoding="utf-8")
    if args.human_sample:
        by_id = {r["question_id"]: r for r in records}
        hs = cfg["human_grading"]
        picked = write_human_sample(rows, by_id, hs["sample"], hs["seed"], args.human_sample)
        log.info("human-grading sample of %d written to %s", len(picked), args.human_sample)
    o, ab = metrics["overall"], metrics["abstention"]
    cost = f"${run['generation_cost_usd']} (+ grading ${run['grading_cost_usd']})"
    print(f"{run_id}: {len(rows)} questions, cost {cost}")
    print(f"  retry {o['retry_rate']:.3f}, abstention {o['abstention_rate']:.3f}")
    print(f"  abstention precision {ab['precision']}, recall {ab['recall']}")
    print(f"  -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
