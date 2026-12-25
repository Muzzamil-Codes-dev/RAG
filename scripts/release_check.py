"""May a new version ship? Compares two saved dev runs against metrics/release_limits.json.

    uv run python scripts/release_check.py G0.2_dev A2_dev

Exits 0 to ship, 1 not to ship, 2 without enough data to say, and 3 if the runs cannot be
compared (different questions, not a dev run, missing files). It calls no model. --write also
saves the result to evaluation/results/release_check.json, which GET /release-check serves.
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any, NoReturn

from contract_intel.evaluation.release import RESULT, BadInput, release_check

EXIT = {"ship": 0, "dont_ship": 1, "not_enough_data": 2}
BAD_INPUT = 3
WORDS = {"ship": "SHIP", "dont_ship": "DO NOT SHIP", "not_enough_data": "NOT ENOUGH DATA"}
MARKS = {"pass": "pass", "fail": "FAIL", "not_measured": "not measured"}


class Parser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:  # argparse exits 2, which has a meaning here
        self.print_usage(sys.stderr)
        self.exit(BAD_INPUT, f"{self.prog}: {message}\n")


def shown(value: float | None, unit: str) -> str:
    if value is None:
        return "-"
    return {"questions": f"{value:g}", "usd": f"${value:.4f}", "ms": f"{value:,.0f} ms"}[unit]


def table(result: dict[str, Any]) -> str:
    rows = [("Check", result["baseline"], result["candidate"], "Limit", "Result", "Why")]
    for c in result["checks"]:
        before, after = shown(c["baseline"], c["unit"]), shown(c["candidate"], c["unit"])
        rows.append((c["label"], before, after, c["limit"], MARKS[c["status"]], c["reason"]))
    widths = [max(map(len, column)) for column in zip(*rows, strict=True)]
    lines = ["  ".join(map(str.ljust, row, widths)).rstrip() for row in rows]
    return "\n".join([*lines, "", f"{result['questions']} questions: {WORDS[result['verdict']]}"])


def main() -> int:
    parser = Parser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("baseline")
    parser.add_argument("candidate")
    parser.add_argument("--write", action="store_true", help=f"save the result to {RESULT}")
    args = parser.parse_args()
    try:
        result = release_check(args.baseline, args.candidate)
    except BadInput as err:
        print(f"cannot compare: {err}", file=sys.stderr)
        return BAD_INPUT
    print(table(result))
    if args.write:
        RESULT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return EXIT[result["verdict"]]


if __name__ == "__main__":
    sys.exit(main())
