"""Parity of the served baseline path with the evaluated G0.2 runs (dev only).

    uv run python evaluation/graph_parity.py replay
    uv run python evaluation/graph_parity.py live --run-id graph_parity_live

replay: every stored G0.2_dev attempt output is fed back as the model's reply, so the
check is deterministic. The graph must reproduce the stored evidence (chunk IDs), final
answer, retry and abstention for all 90 non-portfolio dev questions.

live: the graph runs with the real generator (temperature 0, seed 20261017) over the same
90 questions, and status, answer text and citations are compared with G0.2_dev. A
difference is classed as run-to-run noise when the same field also differs between G0.2_dev
and G0.2_dev_rerun. Q153 to Q155 then run through the portfolio route and are scored
against the approved per-contract gold. Results go to evaluation/results/<run_id>/.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from contract_intel.evaluation.gold import load_gold
from contract_intel.providers.base import StructuredResult, Usage
from contract_intel.serving.answering import QuestionAnswerer
from contract_intel.serving.services import git_state, load_services

RESULTS = Path("evaluation/results")
GOLD = Path("evaluation/gold/questions.csv")
DRAFTS = Path("evaluation/gold/drafts/portfolio_dev_drafts.json")
PORTFOLIO = {  # question -> (draft, gold membership rule), as in evaluation/score_register.py
    "Q153": ("PD1", lambda v: "delaware" in v.lower()),
    "Q154": ("PD2", lambda v: v.lower().startswith("automatic")),
    "Q155": ("PD3", lambda v: v.lower().startswith("no ")),
}


def stored(run: str) -> dict[str, dict[str, Any]]:
    lines = (RESULTS / run / "per_question.jsonl").read_text(encoding="utf-8").splitlines()
    return {r["question_id"]: r for r in map(json.loads, lines)}


def citations(final: dict[str, Any]) -> list[tuple[str, str]]:
    return sorted((c["clause_id"], c["quote"]) for cl in final["claims"] for c in cl["citations"])


FIELDS: dict[str, Callable[[dict[str, Any]], Any]] = {
    "status": lambda f: f["status"],
    "answer": lambda f: f["answer"],
    "citations": citations,
}


class Replay:
    """Returns the stored attempt outputs of the current question, in order."""

    model = "replay"

    def __init__(self) -> None:
        self.queue: list[tuple[dict[str, Any] | None, str]] = []

    def load(self, row: dict[str, Any]) -> None:
        self.queue = list(zip(row["attempt_outputs"], row["stop_reasons"], strict=True))

    def generate_structured(
        self, system: str, prompt: str, schema: dict[str, Any], max_tokens: int = 4000
    ) -> StructuredResult:
        data, stop = self.queue.pop(0)
        return StructuredResult(data, json.dumps(data), Usage(0, 0, 0.0, 0.0, "replay", stop))


def questions() -> dict[str, dict[str, Any]]:
    recs = {r["question_id"]: r for r in load_gold(GOLD)}
    if any(recs[q]["split"] != "dev" for q in stored("G0.2_dev")):
        raise SystemExit("parity runs on dev questions only")
    return recs


def run_graph(graph: QuestionAnswerer, rec: dict[str, Any]) -> dict[str, Any]:
    return graph.baseline(rec["question"], list(rec["contract_ids"]))


def replay() -> int:
    g02, recs = stored("G0.2_dev"), questions()
    provider = Replay()
    services = load_services(generator=provider, adaptive_config=None)
    graph = QuestionAnswerer(services)
    mismatches = []
    for qid in sorted(g02):
        row = g02[qid]
        provider.load(row)
        state = run_graph(graph, recs[qid])
        checks = {
            "evidence": [e["chunk_id"] for e in state["evidence"]]
            == [e["chunk_id"] for e in row["evidence"]],
            "final": state["final"] == row["final"],
            "retried": state["retried"] == row["retried"],
            "abstained_by_validation": state["abstained_by_validation"]
            == row["abstained_by_validation"],
            "all_replies_used": not provider.queue,
        }
        if not all(checks.values()):
            mismatches.append({"question_id": qid, **checks})
    report = {
        "mode": "replay",
        "questions": len(g02),
        "exact": len(g02) - len(mismatches),
        "mismatches": mismatches,
        **git_state(),
        "versions": services.versions,
    }
    out = RESULTS / "graph_parity_replay"
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"replay: {report['exact']}/{report['questions']} exact; mismatches {mismatches}")
    return 0


def live(run_id: str) -> int:
    g02, rerun, recs = stored("G0.2_dev"), stored("G0.2_dev_rerun"), questions()
    services = load_services(adaptive_config=None)
    graph = QuestionAnswerer(services)
    out = RESULTS / run_id
    out.mkdir(parents=True, exist_ok=True)
    rows, diffs = [], []
    for qid in sorted(g02):
        state = run_graph(graph, recs[qid])
        usage = [a["usage"] for a in state["attempts"]]
        row = {
            "question_id": qid,
            "route": state["route"],
            "final": state["final"],
            "evidence": state["evidence"],
            "retried": state["retried"],
            "abstained_by_validation": state["abstained_by_validation"],
            "attempt_failures": [a["failures"] for a in state["attempts"]],
            "tokens_in": sum(u["input_tokens"] for u in usage),
            "tokens_out": sum(u["output_tokens"] for u in usage),
            "cost_usd": sum(u["cost_usd"] for u in usage),
            "system_fingerprints": [u.get("extra", {}).get("system_fingerprint") for u in usage],
        }
        rows.append(row)
        same_evidence = [e["chunk_id"] for e in state["evidence"]] == [
            e["chunk_id"] for e in g02[qid]["evidence"]
        ]
        for name, fn in FIELDS.items():
            if fn(state["final"]) != fn(g02[qid]["final"]):
                noisy = fn(g02[qid]["final"]) != fn(rerun[qid]["final"])
                diffs.append(
                    {
                        "question_id": qid,
                        "field": name,
                        "noise_in_g02": noisy,
                        "same_evidence": same_evidence,
                        "graph": fn(state["final"]),
                        "g0.2_dev": fn(g02[qid]["final"]),
                        "g0.2_dev_rerun": fn(rerun[qid]["final"]),
                    }
                )
        print(f"{qid}: {state['final']['status']}", flush=True)
    with (out / "per_question.jsonl").open("w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    differing = sorted({d["question_id"] for d in diffs})
    portfolio = score_portfolio(graph, recs)
    report = {
        "mode": "live",
        "run_id": run_id,
        **git_state(),
        "versions": services.versions,
        "questions": len(rows),
        "evidence_identical": sum(
            [e["chunk_id"] for e in r["evidence"]]
            == [e["chunk_id"] for e in g02[r["question_id"]]["evidence"]]
            for r in rows
        ),
        "exact_match_all_fields": len(rows) - len(differing),
        "by_field": {
            name: {
                "differs": sum(d["field"] == name for d in diffs),
                "of_which_also_differ_between_g02_runs": sum(
                    d["field"] == name and d["noise_in_g02"] for d in diffs
                ),
            }
            for name in FIELDS
        },
        "g02_run_to_run_reference": {
            name: sum(fn(g02[q]["final"]) != fn(rerun[q]["final"]) for q in g02)
            for name, fn in FIELDS.items()
        },
        "differences": diffs,
        "generation_cost_usd": round(sum(r["cost_usd"] for r in rows), 4),
        "portfolio": portfolio,
    }
    (out / "report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(
        json.dumps(
            {k: v for k, v in report.items() if k not in ("differences", "versions")}, indent=1
        )
    )
    return 0


def score_portfolio(graph: QuestionAnswerer, recs: dict[str, dict[str, Any]]) -> dict[str, Any]:
    drafts = {d["draft_id"]: d for d in json.loads(DRAFTS.read_text(encoding="utf-8"))}
    out: dict[str, Any] = {}
    for qid, (did, member) in PORTFOLIO.items():
        rec = recs[qid]
        if rec["split"] != "dev" or rec["category"] != "portfolio":
            raise SystemExit(f"{qid} is not a dev portfolio question")
        gold = {p["contract_id"] for p in drafts[did]["per_contract"] if member(p["value"])}
        state = run_graph(graph, rec)
        got = {r["contract_id"] for r in state["portfolio"]["rows"]}
        tp = gold & got
        out[qid] = {
            "template": state["portfolio"]["template"],
            "status": state["final"]["status"],
            "register_contracts": sorted(got),
            "gold": sorted(gold),
            "precision": len(tp) / len(got) if got else None,
            "recall": len(tp) / len(gold) if gold else None,
            "false_positives": sorted(got - gold),
            "false_negatives": sorted(gold - got),
            "cost_usd": sum(a["usage"]["cost_usd"] for a in state["attempts"]),
        }
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["replay", "live"])
    ap.add_argument("--run-id", default="graph_parity_live")
    args = ap.parse_args()
    return replay() if args.mode == "replay" else live(args.run_id)


if __name__ == "__main__":
    sys.exit(main())
