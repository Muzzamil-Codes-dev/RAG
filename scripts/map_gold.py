"""Map gold quotes to clause IDs for the current parser version.

    uv run python scripts/map_gold.py [evaluation/gold/questions.csv]

Writes data/gold/clause_map.jsonl: one row per question with gold_clause_ids (from
evidence; the retrieval and citation targets) and distractor_clause_ids (from
distractor_evidence; near-miss trap clauses that never count as a hit) and answer_type
(answered and redacted count for retrieval and citation scoring; only absent is used for
abstention metrics and threshold calibration). Clause IDs depend
on parser_version, so this runs after every parse and each row records that version.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from validate_gold import clauses_for, text_for

from contract_intel.evaluation.gold import load_gold, map_gold
from contract_intel.ingestion.version import PARSER_VERSION

OUT = Path("data/gold/clause_map.jsonl")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("path", nargs="?", type=Path, default=Path("evaluation/gold/questions.csv"))
    args = ap.parse_args()

    mapped = map_gold(load_gold(args.path), text_for, clauses_for)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8") as fh:
        for row in mapped:
            fh.write(json.dumps({**row, "parser_version": PARSER_VERSION}) + "\n")

    unmapped = [r for r in mapped if r["unmapped"]]
    print(f"{len(mapped)} questions mapped with parser {PARSER_VERSION} -> {OUT}")
    for r in unmapped:
        print(f"  {r['question_id']}: unmapped {r['unmapped']}")
    return 1 if unmapped else 0


if __name__ == "__main__":
    sys.exit(main())
