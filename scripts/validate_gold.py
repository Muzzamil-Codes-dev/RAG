"""Check a gold-question file against evaluation/gold/schema.json and the contracts.

    uv run python scripts/validate_gold.py [evaluation/gold/questions.csv]

Checks required fields and enums, contract IDs against data/manifest.csv, split values,
category and split counts against the CLAUDE.md targets, and that every quote appears in
the contract's extracted text (whitespace and typography normalised). Quotes it cannot
find are reported with the closest match. Exits 1 if any error is found.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from functools import cache
from pathlib import Path

from contract_intel.domain.models import Clause
from contract_intel.evaluation.gold import (
    SPLIT_TARGETS,
    Issue,
    category_counts,
    check_clause_numbers,
    check_quotes,
    load_gold,
    validate_records,
)
from contract_intel.ingestion.extract import ExtractedText, extract_pdf
from contract_intel.ingestion.pipeline import parse_contract

GOLD_DIR = Path("evaluation/gold")
SCHEMA = GOLD_DIR / "schema.json"
MANIFEST = Path("data/manifest.csv")
PDFS = Path("data/contracts")


@cache
def _manifest() -> dict[str, dict[str, str]]:
    return {r["contract_id"]: r for r in csv.DictReader(MANIFEST.open(encoding="utf-8"))}


@cache
def clauses_for(contract_id: str) -> list[Clause]:
    row = _manifest()[contract_id]
    return parse_contract(contract_id, PDFS / f"{contract_id}.pdf", row["contract_type"]).clauses


@cache
def text_for(contract_id: str) -> ExtractedText:
    return extract_pdf(PDFS / f"{contract_id}.pdf").content


def _default_path() -> Path:
    for name in ("questions.csv", "gold.csv", "gold.jsonl"):
        if (GOLD_DIR / name).exists():
            return GOLD_DIR / name
    return GOLD_DIR / "gold.jsonl"


def _print_issues(title: str, issues: list[Issue]) -> None:
    print(f"\n{title}: {len(issues)}")
    for i in issues:
        print(f"  [{i.level}] {i.question_id}: {i.message}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("path", nargs="?", type=Path, default=None)
    args = ap.parse_args()
    path: Path = args.path or _default_path()
    if not path.exists():
        print(f"{path} not found")
        return 1

    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    manifest_ids = {r["contract_id"] for r in csv.DictReader(MANIFEST.open(encoding="utf-8"))}
    records = load_gold(path)
    print(f"{path}: {len(records)} questions")

    structure = validate_records(records, schema, manifest_ids)
    _print_issues("Structure", structure)

    print("\nCategory counts (dev / test / total vs target)")
    for row in category_counts(records):
        flag = "" if row.total == row.target else f"  <- {row.total - row.target:+d}"
        counts = f"{row.dev:>3} / {row.test:>3} / {row.total:>3}"
        print(f"  {row.category:<14} {counts} vs {row.target}{flag}")
    for split, target in SPLIT_TARGETS.items():
        n = sum(1 for r in records if r.get("split") == split)
        print(
            f"  split {split:<8} {n:>3} vs {target}"
            + ("" if n == target else f"  <- {n - target:+d}")
        )
    no_answer = [r for r in records if r.get("category") == "no_answer"]
    near = sum(1 for r in no_answer if r.get("near_miss") is True)
    print(f"  no_answer near-miss {near} of {len(no_answer)} (target: half)")

    bad = {i.question_id for i in structure if i.level == "error"}
    checkable = [r for r in records if r.get("question_id") not in bad]
    quotes = check_quotes(checkable, text_for)
    _print_issues("Quotes", quotes)
    numbers = check_clause_numbers(checkable, text_for, clauses_for)
    _print_issues("Clause numbers (labelled vs parser at the quote)", numbers)

    holdouts = {cid for cid, r in _manifest().items() if r["holdout"] == "yes"}
    split_rule = []
    for r in records:
        if r.get("split") != "test":
            continue
        used = set(r.get("contract_ids") or []) | {
            e["contract_id"]
            for e in (r.get("evidence") or []) + (r.get("distractor_evidence") or [])
        }
        if not used <= holdouts:
            split_rule.append(
                Issue(
                    "error",
                    str(r.get("question_id")),
                    f"test question uses non-holdout {sorted(used - holdouts)}",
                )
            )
    _print_issues("Split rule (test questions use only holdout contracts)", split_rule)
    structure += split_rule
    if bad:
        print(f"  ({len(bad)} questions with structural errors were not quote-checked)")

    quotes = quotes + numbers
    errors = sum(1 for i in structure + quotes if i.level == "error")
    print(f"\n{errors} errors, {len(structure) + len(quotes) - errors} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
