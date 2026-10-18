"""Per-contract scoring of a portfolio answer against the question's evidence rows.

A portfolio question's scope is the set of contracts in its evidence rows (one row per
aggregated contract; for the test split these are the hold-outs). The route's register rows
are scored contract by contract:

- correct: the register row for the contract cites the gold clause (the clause ID the gold
  quote maps to) or its quote overlaps the gold quote (one contains the other, after
  normalisation), and the value is not "unknown";
- incorrect: wrong clause and non-overlapping quote, an unknown value, or the contract was
  not returned by the route.

A returned row for a contract outside the scope (for example a dev contract in a test
answer) raises ScopeError instead of being scored.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from contract_intel.evaluation.gold import normalise_for_match


class ScopeError(ValueError):
    """The answer contains a contract outside the question's scope."""


def score_per_contract(
    question: Mapping[str, Any],
    rows: Sequence[Mapping[str, Any]],
    gold_clause_ids: Mapping[str, Sequence[str]],
) -> dict[str, Any]:
    gold_quote = {e["contract_id"]: e["quote"] for e in question["evidence"]}
    scope = sorted(gold_quote)
    outside = sorted({r["contract_id"] for r in rows} - set(scope))
    if outside:
        raise ScopeError(f"{question['question_id']}: answer includes out-of-scope {outside}")
    gold_clause = {
        cid.split(":", 1)[0]: cid for cid in gold_clause_ids.get(question["question_id"], [])
    }
    by_contract = {r["contract_id"]: r for r in rows}
    per = []
    for cid in scope:
        r = by_contract.get(cid)
        if r is None:
            per.append(
                {"contract_id": cid, "correct": False, "reason": "not returned by the route"}
            )
            continue
        if str(r["value"]).strip().lower() == "unknown":
            per.append({"contract_id": cid, "correct": False, "reason": "register value unknown"})
            continue
        same_clause = bool(r["clause_id"]) and r["clause_id"] == gold_clause.get(cid)
        g, q = normalise_for_match(gold_quote[cid]).lower(), normalise_for_match(r["quote"]).lower()
        overlap = bool(q) and (q in g or g in q)
        per.append(
            {
                "contract_id": cid,
                "correct": same_clause or overlap,
                "reason": "gold clause" if same_clause else ("quote overlap" if overlap else
                          "different clause and quote"),
                "register_clause_id": r["clause_id"],
                "gold_clause_id": gold_clause.get(cid),
            }
        )  # fmt: skip
    return {
        "question_id": question["question_id"],
        "scope": scope,
        "returned": sorted(by_contract),
        "per_contract": per,
        "correct": sum(p["correct"] for p in per),
        "of": len(scope),
    }
