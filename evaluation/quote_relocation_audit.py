"""Offline audit: failed quotes that appear verbatim in a different evidence clause.

    uv run python evaluation/quote_relocation_audit.py RUN=PARSED_DIR [RUN=PARSED_DIR ...]

For every stored attempt (attempt_outputs, G0.1 onwards) and every citation whose quote is
not a normalised substring of its cited clause, look for the quote in the other clauses of
the evidence the model was given. PARSED_DIR must hold the parse the run used (G0.1 ran on
parser 2.0.0, G0.2 on 2.1.0); the version check is bypassed deliberately for that reason.
No API calls. Writes evaluation/results/quote_relocation_audit.json.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from contract_intel.domain.models import Clause
from contract_intel.evaluation.gold import normalise_for_match
from contract_intel.generation.context import clause_texts
from contract_intel.ingestion.extract import extract_pdf

RESULTS = Path("evaluation/results")
PDF_DIR = Path("data/contracts")


def load(contract_id: str, parsed_dir: Path) -> tuple[str, list[Clause], str]:
    parsed = json.loads((parsed_dir / f"{contract_id}.json").read_text(encoding="utf-8"))
    text = extract_pdf(PDF_DIR / f"{contract_id}.pdf").content.text
    return text, [Clause.model_validate(c) for c in parsed["clauses"]], parsed["parser_version"]


def main() -> int:
    report: dict[str, Any] = {"runs": {}}
    for arg in sys.argv[1:]:
        run, parsed_dir = arg.split("=", 1)
        cache: dict[str, tuple[str, list[Clause], str]] = {}
        lines = (RESULTS / run / "per_question.jsonl").read_text(encoding="utf-8").splitlines()
        attempts, failed_quotes, found = 0, 0, []
        for r in map(json.loads, lines):
            texts: dict[str, str] = {}
            for cid in r["contract_ids"]:
                if cid not in cache:
                    cache[cid] = load(cid, Path(parsed_dir))
                text, clauses, _ = cache[cid]
                ids = [i for e in r["evidence"] if e["contract_id"] == cid for i in e["clause_ids"]]
                texts.update(clause_texts(ids, clauses, text))
            norm = {k: normalise_for_match(v) for k, v in texts.items()}
            for k, data in enumerate(r["attempt_outputs"]):
                if not data:
                    continue
                attempts += 1
                for claim in data["claims"]:
                    for c in claim["citations"]:
                        q = normalise_for_match(c["quote"])
                        if c["clause_id"] in norm and q in norm[c["clause_id"]]:
                            continue
                        failed_quotes += 1
                        elsewhere = sorted(i for i, t in norm.items() if q in t)
                        if elsewhere:
                            # clause_texts include descendants: the shortest holder is the
                            # most specific clause that contains the quote.
                            best = min(elsewhere, key=lambda i: len(norm[i]))
                            found.append(
                                {
                                    "question_id": r["question_id"],
                                    "attempt": k,
                                    "cited": c["clause_id"],
                                    "found_in": elsewhere,
                                    "most_specific": best,
                                    "gold": r["gold_clause_ids"],
                                    "attempt_final": k == len(r["attempt_outputs"]) - 1,
                                    "outcome": r["final"]["status"],
                                    "quote": c["quote"][:120],
                                }
                            )
        versions = sorted({v for _, _, v in cache.values()})
        report["runs"][run] = {
            "parser_versions": versions,
            "attempts": attempts,
            "failed_quotes": failed_quotes,
            "relocatable_quotes": len(found),
            "attempts_with_relocatable_quote": len(
                {(f["question_id"], f["attempt"]) for f in found}
            ),
            "questions": sorted({f["question_id"] for f in found}),
            "cases": found,
        }
    out = RESULTS / "quote_relocation_audit.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    for run, v in report["runs"].items():
        print(
            f"{run} (parser {v['parser_versions']}): {v['attempts']} attempts, "
            f"{v['failed_quotes']} failed quotes, {v['relocatable_quotes']} relocatable in "
            f"{v['attempts_with_relocatable_quote']} attempts {v['questions']}"
        )
        for f in v["cases"]:
            print(
                f"   {f['question_id']} attempt {f['attempt']}: cited {f['cited']} -> found in "
                f"{f['found_in']} (gold {f['gold']}; final status {f['outcome']})"
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())
