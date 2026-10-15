"""Snapshot existing hold-out metrics and compare after ONE separately authorised parse.

This command never invokes the parser. Snapshot refuses to overwrite its baseline.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

from contract_intel.ingestion.version import PARSER_VERSION

REPORTS = Path("reports/parse")
BASELINE = REPORTS / "holdout_before.json"


def metrics() -> dict[str, Any]:
    out = {}
    with Path("data/manifest.csv").open(encoding="utf-8") as f:
        ids = [r["contract_id"] for r in csv.DictReader(f) if r["holdout"] == "yes"]
    for cid in ids:
        e = json.loads((Path("data/parsed") / f"{cid}.json").read_text(encoding="utf-8"))
        s = e["stats"]
        largest = max(e["clauses"], key=lambda c: len(c["text"]))
        out[cid] = {
            "parser_version": e.get("parser_version", "legacy-unversioned"),
            "clauses": s["clauses"],
            "numbered_clauses": s["numbered_clauses"],
            "definitions": s["definitions"],
            "warnings": len(s["warnings"]),
            "largest_chars": len(largest["text"]),
            "largest_id": largest["clause_id"],
            "tables": sum(c.get("node_type") == "table" for c in e["clauses"]),
            "numbered_share": s["numbered_share"],
            "duplicate_keys": sum("duplicate clause key" in w for w in s["warnings"]),
        }
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action", choices=["snapshot", "compare"])
    ap.add_argument("--parser-git-sha", default="")
    args = ap.parse_args()
    after = metrics()
    if args.action == "snapshot":
        with BASELINE.open("x", encoding="utf-8") as f:
            json.dump(after, f, indent=2)
        print(f"Saved baseline for {len(after)} hold-outs without running the parser.")
        return
    before = json.loads(BASELINE.read_text(encoding="utf-8"))
    if set(before) != set(after) or any(
        a["parser_version"] != PARSER_VERSION for a in after.values()
    ):
        raise ValueError("All hold-outs must have one current-version result before comparison")
    lines = [
        "## Hold-out before/after (Phase 1 step 7)",
        "",
        "Before: saved legacy parse outputs, not a rerun. After: each of the five hold-outs "
        "parsed exactly once with parser 2.0.0 after the tuning tests passed.",
        "",
        f"Frozen parser revision: `{args.parser_git_sha}`.",
        "",
        "C007 and C015 exposed the roman-section and exhibit-heading failure classes, "
        "but were not used to develop the fixes. Roman development used the external CUAD "
        "F001 fixture; heading development used synthetic tests and C016's PDF. "
        "No parser changes were made after this hold-out run.",
        "",
        "Each cell is **before → after**. These are structural diagnostics, not an "
        "accuracy score: more nodes or fewer warnings alone do not prove better parsing.",
        "",
        "| Contract | Clauses | Numbered | Definitions | Tables | Warnings | Duplicate keys "
        "| Largest clause (chars) |",
        "|-|-|-|-|-|-|-|-|",
    ]
    keys = [
        "clauses",
        "numbered_clauses",
        "definitions",
        "tables",
        "warnings",
        "duplicate_keys",
        "largest_chars",
    ]
    for cid, a in after.items():
        b = before[cid]
        lines.append("| " + cid + " | " + " | ".join(f"{b[k]} → {a[k]}" for k in keys) + " |")
    lines += [
        "",
        "### Largest citation units",
        "",
        "| Contract | Before ID | After ID |",
        "|-|-|-|",
    ]
    for cid, a in after.items():
        lines.append(f"| {cid} | {before[cid]['largest_id']} | {a['largest_id']} |")
    (REPORTS / "holdout_comparison.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (REPORTS / "holdout_after.json").write_text(json.dumps(after, indent=2), encoding="utf-8")
    print("Wrote hold-out comparison from saved outputs; no parser invocation.")


if __name__ == "__main__":
    main()
