"""Does the agent help? Compare the agent with the stored G0.2 dev run on the same questions.

    uv run python scripts/agent_eval.py --only Q009,Q053,Q144   # a cheap first look
    uv run python scripts/agent_eval.py                         # the rest

Dev split only. The first answers and their grades come from evaluation/results/G0.2_dev, so
this pays only for the verifier, the agent and the grading of answers that changed. Every
finished question is saved at once and never paid for twice: run it again to resume. It stops
before the spending limit in the config, and writes comparison.json either way.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from dataclasses import replace
from pathlib import Path
from typing import Any

import yaml

from contract_intel.agent.budget import MeteredProvider, SpendLedger
from contract_intel.evaluation.freeze import add_final_flag, guard_final
from contract_intel.evaluation.gold import load_gold
from contract_intel.evaluation.grader import grade
from contract_intel.evaluation.paired_run import (
    fingerprint,
    needs_grading,
    summarise,
)
from contract_intel.providers.base import LLMProvider
from contract_intel.providers.factory import provider_from_config
from contract_intel.providers.replay import Replay
from contract_intel.serving.answering import QuestionAnswerer
from contract_intel.serving.services import (
    AGENT_CONFIG,
    G02_CONFIG,
    Services,
    git_state,
    load_services,
    price_of,
    read_config,
)

RESULTS = Path("evaluation/results")
GOLD = Path("evaluation/gold/questions.csv")
SRC = Path("src/contract_intel")
PARALLEL = 3
# The most one question can reserve: two checks, the agent's own cap and one grading call.
WORST_CASE_USD = 0.25


def read_rows(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def system_fingerprint() -> str:
    """Any code, prompt or config change makes a new system, so a resumed run cannot mix two."""
    code = [p for p in SRC.rglob("*") if p.suffix in (".py", ".md")]
    retrieval = Path(read_config(G02_CONFIG)["retrieval_config"])
    return fingerprint([*code, AGENT_CONFIG, G02_CONFIG, retrieval])


def reused(cfg: dict[str, Any], baseline: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Rows of an earlier run whose first answer the same verifier accepted.

    The agent never saw those questions, so a change to the agent cannot affect them.
    """
    source = cfg.get("reuse_accepted_from")
    if not source:
        return {}
    earlier = AGENT_CONFIG.with_name(source.removesuffix("_dev") + ".yaml")
    if read_config(earlier)["verifier"] != cfg["verifier"]:
        raise SystemExit(f"the verifier changed since {source}: its verdicts cannot be reused")
    rows = read_rows(RESULTS / source / "per_question.jsonl")
    return {
        r["question_id"]: r | {"reused_from": source}
        for r in rows
        if r["path"] == "accepted" and r["question_id"] in baseline
    }


async def run_question(
    services: Services, grader: LLMProvider, record: dict[str, Any], before: dict[str, Any]
) -> dict[str, Any] | None:
    """One finished row, or None when an outage stopped it and it should be tried again."""
    stored = Replay()
    stored.load(before)
    answerer = QuestionAnswerer(replace(services, generator=stored))
    state = await answerer.answer(record["question"], list(before["contract_ids"]))
    check, final = state["verification"], state["final"]
    if check["interrupted"]:
        return None
    if check["path"] == "accepted" and final != before["final"]:
        raise RuntimeError(f"{before['question_id']}: replay differs from the stored first answer")
    row = {
        "question_id": before["question_id"],
        "path": check["path"],
        "verification": check,
        "final": final,
        "grade": before["grade"],
        "grade_reason": before["grade_reason"],
        "cost_usd": state["cost_usd"],
        # The first answer is replayed here, so only verify_research is a real time.
        "node_latency_ms": state["node_latency_ms"],
        "grader_cost_usd": 0.0,
    }
    if needs_grading(before["final"], final):
        data, usage = await asyncio.to_thread(
            grade, grader, record["question"], record["answer"], final
        )
        if data["grade"] == "ungraded":
            return None
        row |= {
            "grade": data["grade"],
            "grade_reason": data["reason"],
            "grader_cost_usd": usage.cost_usd,
        }
    return row


async def run_all(
    services: Services,
    grader: LLMProvider,
    ledger: SpendLedger,
    work: list[tuple[dict[str, Any], dict[str, Any]]],
    out: Path,
    system: str,
) -> str:
    """Runs questions in small groups. Returns why it stopped."""
    for_later = list(work)
    while for_later:
        room = int((ledger.limit_usd - ledger.spent_usd) / WORST_CASE_USD)
        if room < 1:
            return "stopped before the spending limit"
        group, for_later = for_later[: min(PARALLEL, room)], for_later[min(PARALLEL, room) :]
        rows = await asyncio.gather(
            *(run_question(services, grader, rec, before) for rec, before in group),
            return_exceptions=True,
        )
        with out.open("a", encoding="utf-8") as fh:
            for row in rows:
                if isinstance(row, dict):
                    fh.write(json.dumps(row | {"system": system}, sort_keys=True) + "\n")
                    print(f"{row['question_id']}  {row['path']:<16} {row['grade']}")
        errors = [r for r in rows if isinstance(r, BaseException)]
        if errors:
            return f"stopped on an error: {type(errors[0]).__name__}: {errors[0]}"
        if None in rows:
            return "stopped because the model API was not available"
    return "finished"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", help="comma-separated question IDs")
    parser.add_argument("--run-id", help="a folder name for a repeat; default <run_name>_dev")
    add_final_flag(parser)
    args = parser.parse_args()
    guard_final(args.final)
    if args.final:
        raise SystemExit("the test split is spent: this comparison is dev only")

    cfg = read_config(AGENT_CONFIG)
    state = git_state()
    if state["git_dirty"]:
        raise SystemExit("commit your changes first: a run records the commit it measured")
    gold = {r["question_id"]: r for r in load_gold(GOLD)}
    baseline = {
        r["question_id"]: r for r in read_rows(RESULTS / cfg["baseline_run"] / "per_question.jsonl")
    }
    if any(gold[q]["split"] != "dev" for q in baseline):
        raise SystemExit("this comparison runs on dev questions only")

    services = load_services()
    ledger = services.ledger
    assert ledger is not None
    first = yaml.safe_load(Path(cfg["baseline_config"]).read_text(encoding="utf-8"))
    judge = first["grader"]
    grader = MeteredProvider(provider_from_config(judge), ledger, price_of(judge), "grader")

    run_id = args.run_id or f"{cfg['run_name']}_dev"
    folder = RESULTS / run_id
    folder.mkdir(parents=True, exist_ok=True)
    out, system = folder / "per_question.jsonl", system_fingerprint()
    stale = [r for r in read_rows(out) if r["system"] != system]
    if stale:
        raise SystemExit(f"{out} holds {len(stale)} answers from other code. Move it away first.")
    done = {r["question_id"] for r in read_rows(out)}
    if not done:
        with out.open("w", encoding="utf-8") as fh:
            for row in reused(cfg, baseline).values():
                fh.write(json.dumps(row | {"system": system}, sort_keys=True) + "\n")
                done.add(row["question_id"])
    wanted = args.only.split(",") if args.only else sorted(baseline)
    if unknown := set(wanted) - set(baseline):
        raise SystemExit(f"not in the baseline run: {', '.join(sorted(unknown))}")
    work = [(gold[q], baseline[q]) for q in wanted if q not in done]

    why = asyncio.run(run_all(services, grader, ledger, work, out, system))
    rows = read_rows(out)
    result = summarise(run_id, baseline, rows) | {
        "versions": services.versions,
        "system": system,
        "grader": judge["model"],
    }
    (folder / "comparison.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(
        f"\n{why}. {result['questions']} of {len(baseline)} questions: "
        f"{result['grades_baseline']['correct']} correct before, "
        f"{result['grades_agent']['correct']} after "
        f"({result['wins']} gained, {result['losses']} lost, p = {result['mcnemar_p']:.3f}). "
        f"Spent so far: ${ledger.spent_usd:.2f} of ${ledger.limit_usd:.2f}."
    )
    return 0 if why == "finished" else 1


if __name__ == "__main__":
    sys.exit(main())
