"""How long does a reader wait? Times real answers from a running server. Costs money.

    uv run python scripts/time_answers.py --only Q031,Q136

Dev questions only, one at a time, about $0.01 each and up to $0.05 if the agent is needed.
`readable` is when the first answer can be read, which is before its check. `final` is when
the checked answer arrives, which is also when it could first be read before this was built.
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
import time
from pathlib import Path
from typing import Any

import httpx

from contract_intel.evaluation.freeze import add_final_flag, guard_final
from contract_intel.evaluation.gold import load_gold

GOLD = Path("evaluation/gold/questions.csv")


def time_one(client: httpx.Client, question: str, contract_ids: list[str]) -> dict[str, Any]:
    # fresh: a saved answer would measure the cache.
    body = {"question": question, "contract_ids": contract_ids, "mode": "adaptive", "fresh": True}
    start, readable, event = time.perf_counter(), None, ""
    with client.stream("POST", "/ask/stream", json=body) as response:
        response.raise_for_status()
        for line in response.iter_lines():
            if line.startswith("event: "):
                event = line[7:]
            elif line.startswith("data: ") and event != "step":
                at = round(time.perf_counter() - start, 2)
                if event == "first_answer":
                    readable = at
                    continue
                data = json.loads(line[6:])
                if event == "error":
                    raise SystemExit(data["message"])
                path = (data["verification"] or {}).get("path", data["mode"])
                return {
                    "readable_s": at if readable is None else readable,
                    "final_s": at,
                    "path": path,
                    "cost_usd": data["cost_usd"],
                }
    raise SystemExit("the stream ended without an answer")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", required=True, help="comma-separated dev question IDs")
    parser.add_argument("--url", default="http://localhost:8000")
    parser.add_argument("--out", type=Path, help="write the rows here as JSON")
    add_final_flag(parser)
    args = parser.parse_args()
    guard_final(args.final)
    gold = {r["question_id"]: r for r in load_gold(GOLD)}
    wanted = args.only.split(",")
    if args.final or any(q not in gold or gold[q]["split"] != "dev" for q in wanted):
        raise SystemExit("this script times dev questions only")

    rows = []
    # A session from: python -m contract_intel.accounts.admin token <email of an admin>
    session = os.environ.get("CONTRACT_SESSION", "")
    if not session:
        raise SystemExit("set CONTRACT_SESSION first, see the README")
    with httpx.Client(base_url=args.url, timeout=120, cookies={"session": session}) as client:
        for q in wanted:
            rows.append(
                {"question_id": q}
                | time_one(client, gold[q]["question"], list(gold[q]["contract_ids"]))
            )
            print(rows[-1])
    for name in ("readable_s", "final_s"):
        print(f"{name}: median {statistics.median(r[name] for r in rows):.2f}")
    print(f"cost: ${sum(r['cost_usd'] for r in rows):.3f}")
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
