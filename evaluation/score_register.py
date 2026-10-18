"""Score the dev contract register against the dev portfolio questions by SQL only.

    uv run python evaluation/score_register.py

No retrieval and no LLM: each portfolio question is answered by one SQL query over
contract_register (split='dev') and compared with the approved per-contract gold in
evaluation/gold/drafts/portfolio_dev_drafts.json (the table behind Q153 to Q155 in
questions.csv, including Ras's decisions). Precision and recall are over the 20 dev
contracts. Q153 also asks what law governs each of the others, so per-contract governing-law
agreement is reported too. The register is never edited to match gold.
Writes evaluation/results/register_dev_v1_portfolio/score.json.
"""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path
from typing import Any

DB = Path("data/contract_intel.sqlite")
DRAFTS = Path("evaluation/gold/drafts/portfolio_dev_drafts.json")
OUT = Path("evaluation/results/register_dev_v1_portfolio/score.json")

# question -> (draft id, register field, SQL that answers it, gold membership rule)
QUESTIONS: dict[str, tuple[str, str, str, Any]] = {
    "Q153": (
        "PD1",
        "governing_law",
        "SELECT contract_id FROM contract_register WHERE split = 'dev'"
        " AND field = 'governing_law' AND value LIKE '%delaware%'",
        lambda v: "delaware" in v.lower(),
    ),
    "Q154": (
        "PD2",
        "renewal_type",
        "SELECT contract_id FROM contract_register WHERE split = 'dev'"
        " AND field = 'renewal_type' AND value = 'automatic'",
        lambda v: v.lower().startswith("automatic"),
    ),
    "Q155": (
        "PD3",
        "liability_cap",
        "SELECT contract_id FROM contract_register WHERE split = 'dev'"
        " AND field = 'liability_cap' AND lower(value) = 'none'",
        lambda v: v.lower().startswith("no "),
    ),
}


def law_key(gold_value: str) -> str:
    """'Germany (Federal Republic of Germany)' -> 'germany'; 'none found' -> ''."""
    v = gold_value.split(" (", 1)[0].strip().lower()
    return "" if v == "none found" else v


def row(c: str, kind: str, per: dict[str, Any], reg: dict[str, Any]) -> dict[str, Any]:
    return {"contract_id": c, "kind": kind, "gold_value": per[c]["value"], **reg[c]}


def show(m: dict[str, Any]) -> str:
    return (
        f"   {m['kind']}: {m['contract_id']} gold={m['gold_value']!r} register={m['value']!r}"
        f" [{m['basis']}] {m['clause_id']} | {m['quote'][:140]!r}"
    )


def main() -> int:
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    drafts = {d["draft_id"]: d for d in json.loads(DRAFTS.read_text(encoding="utf-8"))}
    dev = {
        r[0]
        for r in conn.execute(
            "SELECT DISTINCT contract_id FROM contract_register WHERE split = 'dev'"
        )
    }
    report: dict[str, Any] = {"db": str(DB), "dev_contracts": len(dev), "questions": {}}
    for qid, (did, field, sql, member) in QUESTIONS.items():
        per = {p["contract_id"]: p for p in drafts[did]["per_contract"]}
        if set(per) != dev:
            raise SystemExit(f"{qid}: gold contracts differ from the dev register")
        gold = {c for c, p in per.items() if member(p["value"])}
        got = {r[0] for r in conn.execute(sql)}
        reg = {
            r["contract_id"]: dict(r)
            for r in conn.execute(
                "SELECT contract_id, value, basis, clause_id, quote FROM contract_register"
                " WHERE split = 'dev' AND field = ?",
                (field,),
            )
        }

        tp = gold & got
        result: dict[str, Any] = {
            "sql": sql,
            "gold": sorted(gold),
            "register": sorted(got),
            "precision": len(tp) / len(got) if got else None,
            "recall": len(tp) / len(gold) if gold else None,
            "mismatches": [row(c, "false positive", per, reg) for c in sorted(got - gold)]
            + [row(c, "false negative", per, reg) for c in sorted(gold - got)],
        }
        if qid == "Q153":
            agree, differ = [], []
            for c in sorted(dev):
                key, value = law_key(per[c]["value"]), reg[c]["value"].lower()
                ok = (key in value) if key else value in ("unknown", "none")
                (agree if ok else differ).append(c)
            result["per_contract_law"] = {
                "agree": len(agree),
                "of": len(dev),
                "mismatches": [row(c, "governing law differs", per, reg) for c in differ],
            }
        report["questions"][qid] = result
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    for qid, r in report["questions"].items():
        print(f"{qid}: precision {r['precision']}, recall {r['recall']}")
        print(f"   gold {r['gold']}; register {r['register']}")
        for m in r["mismatches"]:
            print(show(m))
        if "per_contract_law" in r:
            pl = r["per_contract_law"]
            print(f"   per-contract governing law: {pl['agree']}/{pl['of']} agree")
            for m in pl["mismatches"]:
                print(show(m))
    return 0


if __name__ == "__main__":
    sys.exit(main())
