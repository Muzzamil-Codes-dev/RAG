"""Classify a run's validation failures as numbers-check bug vs genuine, without API calls.

    uv run python evaluation/rescore_numbers_check.py G0_dev

G0 stored each attempt's failure messages but not its raw output, so the fixed validator
cannot be re-run on the abstained attempts. Instead each "number not quoted: N" message is
classified from what N is:

- bug (certain): N is the digits of a contract ID in the request ("002" from C002), or a
  dotted or suffixed number that is an evidence clause number ("2.1", "12.1").
- bug (probable): N is a plain integer equal to the top-level number of an evidence clause
  ("6" with clause 6(b) in evidence). It could also be a real count or duration, so it is
  reported separately.
- genuine: anything else, and every non-number failure (bad quote, status, schema).

An attempt is rescued when all its failures are bugs. Runs from G0.1 on also store raw
outputs per attempt (attempt_outputs) and can be re-validated exactly.
Writes evaluation/results/<run>_rescored/numbers_check.json; the run itself is not touched.
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

from contract_intel.validation.answer_checks import clause_number

RESULTS = Path("evaluation/results")
_NUMBER_MSG = re.compile(r"^number not quoted: (\S+) ")


def classify(msg: str, contract_ids: list[str], evidence_ids: list[str]) -> str:
    m = _NUMBER_MSG.match(msg)
    if not m:
        return "genuine"
    n = m.group(1)
    if n in {cid[1:] for cid in contract_ids}:
        return "bug_certain"
    numbers = {clause_number(e) for e in evidence_ids}
    heads = {re.match(r"\d+(?:\.\d+)*", x).group() for x in numbers if re.match(r"\d", x)}  # type: ignore[union-attr]
    if "." in n and n in heads:
        return "bug_certain"
    if n in {h.split(".")[0] for h in heads}:
        return "bug_probable"
    return "genuine"


def main() -> int:
    run = sys.argv[1]
    lines = (RESULTS / run / "per_question.jsonl").read_text(encoding="utf-8").splitlines()
    rows = [json.loads(line) for line in lines]
    messages: Counter[str] = Counter()
    per_question = []
    for r in rows:
        if not any(r["attempt_failures"]):
            continue
        ev = [i for e in r["evidence"] for i in e["clause_ids"]]
        attempts = []
        for fails in r["attempt_failures"]:
            kinds = [classify(f, r["contract_ids"], ev) for f in fails]
            messages.update(kinds)
            if not fails:
                verdict = "passed"
            elif all(k == "bug_certain" for k in kinds):
                verdict = "rescued_certain"
            elif all(k.startswith("bug") for k in kinds):
                verdict = "rescued_probable"
            else:
                verdict = "genuine_failure"
            attempts.append({"verdict": verdict, "failures": dict(zip(fails, kinds, strict=True))})
        per_question.append(
            {
                "question_id": r["question_id"],
                "category": r["category"],
                "abstained_by_validation": r["abstained_by_validation"],
                "attempts": attempts,
            }
        )
    abstained = [q for q in per_question if q["abstained_by_validation"]]

    def first_failure(q: dict[str, Any]) -> str:
        return str(q["attempts"][0]["verdict"])

    summary = {
        "run": run,
        "questions_with_any_failure": len(per_question),
        "failure_messages": dict(messages),
        "first_attempt_verdicts": dict(Counter(first_failure(q) for q in per_question)),
        "abstained_by_validation": len(abstained),
        "abstained_by_validation_first_attempt": {
            q["question_id"]: first_failure(q) for q in abstained
        },
        "per_question": per_question,
    }
    out = RESULTS / f"{run}_rescored"
    out.mkdir(parents=True, exist_ok=True)
    (out / "numbers_check.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "per_question"}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
