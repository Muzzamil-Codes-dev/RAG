"""Build evaluation/silver/questions.jsonl from CUAD annotations (dev contracts only).

    uv run python scripts/build_silver.py

Silver questions sanity-check the retrieval harness. They are never a headline result.
Hold-out contracts are never read.
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

from contract_intel.evaluation.silver import build_silver
from contract_intel.ingestion.version import PARSER_VERSION
from contract_intel.retrieval.corpus import MANIFEST, load_contract, split_contracts

CUAD = Path("data/raw/zenodo/CUAD_v1/CUAD_v1.json")
OUT = Path("evaluation/silver/questions.jsonl")


def main() -> int:
    dev = set(split_contracts("dev"))
    titles = {
        r["cuad_filename"].rsplit(".", 1)[0]: r["contract_id"]
        for r in csv.DictReader(MANIFEST.open(encoding="utf-8"))
        if r["contract_id"] in dev
    }
    docs = json.loads(CUAD.read_text(encoding="utf-8"))["data"]

    def corpus(cid: str):  # type: ignore[no-untyped-def]
        assert cid in dev, f"{cid} is a hold-out"
        c = load_contract(cid)
        return c.content, c.clauses

    records, stats = build_silver(docs, titles, corpus)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8") as fh:
        for r in records:
            fh.write(json.dumps({**r, "parser_version": PARSER_VERSION}, ensure_ascii=False) + "\n")
    per_cat: dict[str, int] = {}
    for r in records:
        per_cat[r["cuad_category"]] = per_cat.get(r["cuad_category"], 0) + 1
    print(f"{len(records)} silver questions -> {OUT}")
    print(f"spans: {stats}")
    for cat, n in sorted(per_cat.items()):
        print(f"  {cat:<36} {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
