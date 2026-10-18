"""Build the contract register for the dev contracts (no hold-out register yet).

    uv run python scripts/build_register.py experiments/configs/register_v1.yaml \
        --run-id register_dev_v1

With split: holdout (the blind build of the 5 hold-out contracts) only counts are printed
and written; values stay in SQLite, never in the results folder or the output.

Extracts the 7 register fields per contract with the generator model (see
contract_intel.ingestion.register), stores them in SQLite (table contract_register) and
writes evaluation/results/<run_id>/ with register.jsonl (the rows), meta.jsonl (per
contract: retries, failures, tokens, cost) and run.json. Refuses hold-out contracts.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import yaml
from dotenv import load_dotenv

from contract_intel.ingestion.register import extract_register
from contract_intel.ingestion.version import PARSER_VERSION
from contract_intel.providers.openai_provider import OpenAIProvider
from contract_intel.retrieval.corpus import load_contract, split_contracts
from contract_intel.storage.repository import ContractRepository

RESULTS = Path("evaluation/results")
DB = Path("data/contract_intel.sqlite")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("config", type=Path)
    ap.add_argument("--run-id", required=True)
    args = ap.parse_args()
    load_dotenv()
    cfg = yaml.safe_load(args.config.read_text(encoding="utf-8"))
    split = cfg["split"]
    if split not in ("dev", "holdout"):
        raise SystemExit(f"unknown register split {split!r}")
    blind = split == "holdout"
    contracts = split_contracts("test" if blind else "dev")
    if not blind and set(split_contracts("test")) & set(contracts):
        raise SystemExit("hold-out contract in the dev list")
    g = cfg["extractor"]
    provider = OpenAIProvider(
        g["model"],
        g["price_in_per_mtok"],
        g["price_out_per_mtok"],
        temperature=g.get("temperature"),
        seed=g.get("seed"),
    )
    system_prompt = Path(g["prompt"]).read_text(encoding="utf-8")
    prov = {
        "model": g["model"],
        "prompt_sha256": hashlib.sha256(system_prompt.encode()).hexdigest(),
        "parser_version": PARSER_VERSION,
        "extracted_at": datetime.now(UTC).isoformat(timespec="seconds"),
    }
    repo = ContractRepository(sqlite3.connect(DB))
    repo.create_schema()
    out = RESULTS / args.run_id
    out.mkdir(parents=True, exist_ok=True)
    all_rows, metas = [], []
    started = time.perf_counter()
    for cid in contracts:
        contract = load_contract(cid)
        rows, meta = extract_register(
            cid, contract.clauses, provider, system_prompt, g["max_tokens"]
        )
        repo.save_register(cid, rows, prov, split=split)
        all_rows += [{"contract_id": cid, **r} for r in rows]
        if blind:
            # Hold-out: keep counts only. No values, quotes or failure messages leave SQLite.
            meta = {
                "contract_id": cid,
                "retried": meta["retried"],
                "failing_fields_per_attempt": [
                    sum(bool(v) for v in f.values()) for f in meta["attempt_failures"]
                ],
                **{k: meta[k] for k in ("tokens_in", "tokens_out", "cost_usd", "latency_ms")},
                "model": meta["model"],
            }
            print(f"{cid}: done cost={meta['cost_usd']:.4f}", flush=True)
        else:
            unknown = sum(r["basis"] == "unknown" for r in rows)
            print(
                f"{cid}: retried={meta['retried']} unknown={unknown} cost={meta['cost_usd']:.4f}",
                flush=True,
            )
        metas.append(meta)
    if not blind:
        with (out / "register.jsonl").open("w", encoding="utf-8") as fh:
            for r in all_rows:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    with (out / "meta.jsonl").open("w", encoding="utf-8") as fh:
        for m in metas:
            fh.write(json.dumps(m, ensure_ascii=False) + "\n")
    sha = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout
    dirty = subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=no"], capture_output=True, text=True
    ).stdout
    run = {
        "run_id": args.run_id,
        "git_sha": sha.strip(),
        "git_dirty": bool(dirty.strip()),
        "config_hash": hashlib.sha256(json.dumps(cfg, sort_keys=True).encode()).hexdigest(),
        **prov,
        "split": split,
        "contracts": len(contracts),
        "rows": len(all_rows),
        # Share of fields whose final value passed every check (quote substring, numbers,
        # flags); a field still failing after the retry is stored as unknown and counts here.
        "quote_check_pass_rate": round(
            sum(not r["validation"] for r in all_rows) / len(all_rows), 3
        ),
        "first_attempt_failing_fields": sum(
            m["failing_fields_per_attempt"][0]
            if blind
            else sum(bool(v) for v in m["attempt_failures"][0].values())
            for m in metas
        ),
        "validation_fallbacks": sum(bool(r["validation"]) for r in all_rows),
        "retried_contracts": sum(m["retried"] for m in metas),
        "tokens_in": sum(m["tokens_in"] for m in metas),
        "tokens_out": sum(m["tokens_out"] for m in metas),
        "cost_usd": round(sum(m["cost_usd"] for m in metas), 4),
        "elapsed_seconds": round(time.perf_counter() - started, 1),
        "db": str(DB),
    }
    if not blind:
        run["by_basis"] = {
            b: sum(r["basis"] == b for r in all_rows) for b in ("stated", "derived", "unknown")
        }
        run["none_values"] = sum(r["value"].lower() == "none" for r in all_rows)
    (out / "run.json").write_text(json.dumps(run, indent=2), encoding="utf-8")
    print(json.dumps(run, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
