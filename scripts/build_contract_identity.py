"""Add contract identity columns to data/manifest.csv from CUAD annotations.

    uv run python scripts/build_contract_identity.py

title: CUAD "Document Name" answers (';'-separated). party_names: CUAD "Parties" answers
turned into strippable names by contract_intel.retrieval.query.derive_party_names, using
token document frequency over all 510 CUAD contracts (excluding the contract itself).
Used only for deterministic within-contract query normalisation (R0q). The rule is fixed
in code; names are never added by hand.
"""

from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

from contract_intel.retrieval.query import derive_party_names

CUAD = Path("data/raw/zenodo/CUAD_v1/CUAD_v1.json")
MANIFEST = Path("data/manifest.csv")


def main() -> int:
    docs = {d["title"]: d for d in json.loads(CUAD.read_text(encoding="utf-8"))["data"]}
    token_sets = {
        t: set(re.findall(r"[a-z0-9&]+", d["paragraphs"][0]["context"].lower()))
        for t, d in docs.items()
    }
    df_counts: Counter[str] = Counter()
    for toks in token_sets.values():
        df_counts.update(toks)
    n_docs = len(token_sets)

    with MANIFEST.open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        fields = list(reader.fieldnames or [])
        rows = list(reader)
    for col in ("title", "party_names"):
        if col not in fields:
            fields.append(col)

    for row in rows:
        title = row["cuad_filename"].rsplit(".", 1)[0]
        qas = {q["id"].split("__")[-1]: q for q in docs[title]["paragraphs"][0]["qas"]}
        own = token_sets[title]

        def df(token: str, own: set[str] = own) -> float:
            return (df_counts[token] - (token in own)) / (n_docs - 1)

        names = derive_party_names([a["text"] for a in qas["Parties"]["answers"]], df)
        titles = sorted(
            {re.sub(r"[^\w\s&-]+$", "", a["text"]).strip() for a in qas["Document Name"]["answers"]}
        )
        row["title"] = ";".join(titles)
        row["party_names"] = ";".join(names)
        print(f"{row['contract_id']}: {row['title']} | {row['party_names']}")

    with MANIFEST.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return 0


if __name__ == "__main__":
    sys.exit(main())
