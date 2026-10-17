"""Random spot-check sample of register values, for checking by hand against the PDFs.

    uv run python evaluation/register_spotcheck.py register_dev_v1 reports/register_spotcheck.csv

Samples `spotcheck.sample` rows (seed `spotcheck.seed`, from the run's config) uniformly from
all register rows, including unknown and none values, sorted by contract and field. Writes
contract, field, value, basis, clause_id, quote and page, plus empty columns for the check.
"""

from __future__ import annotations

import csv
import json
import random
import sys
from pathlib import Path

import yaml

RESULTS = Path("evaluation/results")
COLUMNS = [
    "contract_id",
    "field",
    "value",
    "basis",
    "clause_id",
    "quote",
    "page",
    "human_check",
    "human_notes",
]


def main() -> int:
    run, out = sys.argv[1], Path(sys.argv[2])
    lines = (RESULTS / run / "register.jsonl").read_text(encoding="utf-8").splitlines()
    rows = sorted(map(json.loads, lines), key=lambda r: (r["contract_id"], r["field"]))
    spec = yaml.safe_load(Path("experiments/configs/register_v1.yaml").read_text())["spotcheck"]
    picked = sorted(
        random.Random(spec["seed"]).sample(rows, spec["sample"]),
        key=lambda r: (r["contract_id"], r["field"]),
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        for r in picked:
            w.writerow(
                {
                    **r,
                    "page": r["page"] if r["page"] is not None else "",
                    "human_check": "",
                    "human_notes": "",
                }
            )
    print(f"{len(picked)} rows -> {out}")
    for r in picked:
        print(f"  {r['contract_id']} {r['field']}: {r['value'][:70]} [{r['basis']}]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
