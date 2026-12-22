"""Load the committed dev register into SQLite without paying to extract it again.

    uv run python scripts/restore_register.py

The rows are evaluation/results/register_dev_v1/register.jsonl, the ones every portfolio
result was measured on. scripts/build_register.py extracts a new register with an LLM.
"""

from __future__ import annotations

import json
import sqlite3
from collections import defaultdict
from pathlib import Path
from typing import Any

from contract_intel.ingestion.version import PARSER_VERSION
from contract_intel.retrieval.corpus import split_contracts
from contract_intel.storage.repository import ContractRepository

RUN = Path("evaluation/results/register_dev_v1")
DB = Path("data/contract_intel.sqlite")


def main() -> None:
    run = json.loads((RUN / "run.json").read_text(encoding="utf-8"))
    if run["parser_version"] != PARSER_VERSION:
        raise SystemExit(f"register is for parser {run['parser_version']}, not {PARSER_VERSION}")
    rows: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for line in (RUN / "register.jsonl").read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        rows[row.pop("contract_id")].append(row)
    if set(rows) - set(split_contracts("dev")):
        raise SystemExit("the register holds a contract outside the dev split")
    repo = ContractRepository(sqlite3.connect(DB))
    repo.create_schema()
    for contract_id, contract_rows in rows.items():
        repo.save_register(contract_id, contract_rows, run, split="dev")
    print(f"restored {repo.register_counts()} register rows")


if __name__ == "__main__":
    main()
