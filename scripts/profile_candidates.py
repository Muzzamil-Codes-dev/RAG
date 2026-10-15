"""Profile CUAD candidate contracts for corpus selection.

Reads master_clauses.csv and the PDFs for the target contract types, and writes one
row per candidate with page count, register-field coverage (per CUAD annotations),
redaction signals and rough formatting signals. Output: data/candidates.csv.

Usage: uv run python scripts/profile_candidates.py
"""

from __future__ import annotations

import csv
import re
import statistics
from collections import Counter
from pathlib import Path

import pymupdf

CUAD = Path("data/raw/zenodo/CUAD_v1")
OUT = Path("data/candidates.csv")

# Folder names vary across Part_I/II/III; match on the normalised type name.
TARGET_TYPES = {"supply", "maintenance", "service", "outsourcing"}

# Register field -> CUAD master_clauses columns that evidence it.
# CUAD has no plain "termination notice" category: non-renewal notice and termination
# for convenience are the nearest, so either counts.
REGISTER_FIELDS: dict[str, list[str]] = {
    "counterparty": ["Parties"],
    "effective_date": ["Effective Date", "Agreement Date"],
    "expiry": ["Expiration Date"],
    "renewal_type": ["Renewal Term"],
    "termination_notice": ["Notice Period To Terminate Renewal", "Termination For Convenience"],
    "liability_cap": ["Cap On Liability"],
    "governing_law": ["Governing Law"],
}

REDACTION_PATTERNS = [
    r"\[\s*\*[\s*]*\]",  # [***], [*], [ * * * ]
    r"\*{3,}",  # *****
    r"\[REDACTED\]",
    r"CONFIDENTIAL TREATMENT (?:HAS BEEN )?REQUESTED",
    r"\[\s*\.\.\.\s*\]",
    r"Confidential Information has been omitted",
]
REDACTION_RE = re.compile("|".join(REDACTION_PATTERNS), re.IGNORECASE)

# Lines that open a numbered clause: "1.", "14.2", "Section 3", "Article IV", "(a)".
CLAUSE_START_RE = re.compile(
    r"^\s*(?:(?:Section|SECTION|Article|ARTICLE)\s+[\dIVXLC]+|\d{1,2}(?:\.\d{1,2})*\.?\s+[A-Z(])"
)


def annotated(value: str) -> bool:
    v = value.strip()
    return v not in ("", "[]")


def type_of(folder: str) -> str | None:
    name = folder.lower().replace("_", " ")
    for t in TARGET_TYPES:
        if name.startswith(t):
            return t
    return None


def profile_pdf(path: Path) -> dict[str, object]:
    doc = pymupdf.open(path)
    pages = [page.get_text() for page in doc]
    doc.close()
    text = "\n".join(pages)
    lines = [ln for ln in text.splitlines() if ln.strip()]
    lengths = [len(ln) for ln in lines] or [0]

    # Repeated first/last lines across pages suggest running headers/footers.
    edges = Counter()
    for p in pages:
        plines = [ln.strip() for ln in p.splitlines() if ln.strip()]
        if plines:
            edges[re.sub(r"\d+", "#", plines[0])] += 1
            edges[re.sub(r"\d+", "#", plines[-1])] += 1
    repeated_edge = max(edges.values(), default=0) / max(len(pages), 1)

    return {
        "pages": len(pages),
        "chars": len(text),
        "chars_per_page": round(len(text) / max(len(pages), 1)),
        "redaction_hits": len(REDACTION_RE.findall(text)),
        "clause_starts": sum(1 for ln in lines if CLAUSE_START_RE.match(ln)),
        "median_line_len": statistics.median(lengths),
        "short_line_frac": round(sum(1 for n in lengths if n < 25) / len(lengths), 2),
        "repeated_edge_frac": round(repeated_edge, 2),
    }


def main() -> None:
    rows = list(csv.DictReader((CUAD / "master_clauses.csv").open(encoding="utf-8")))
    by_name = {r["Filename"]: r for r in rows}

    out = []
    for pdf in sorted((CUAD / "full_contract_pdf").glob("*/*/*")):
        ctype = type_of(pdf.parent.name)
        if ctype is None or not pdf.is_file():
            continue
        ann = by_name.get(pdf.name)
        if ann is None:
            print(f"no annotation row for {pdf.name}")
            continue
        row: dict[str, object] = {
            "filename": pdf.name,
            "path": pdf.as_posix(),
            "type": ctype,
            "part": pdf.parent.parent.name,
        }
        for field, cols in REGISTER_FIELDS.items():
            hits = [c for c in cols if annotated(ann[c])]
            row[field] = "|".join(hits) if hits else ""
        row["n_fields"] = sum(1 for f in REGISTER_FIELDS if row[f])
        row["uncapped_liability"] = ann["Uncapped Liability-Answer"].strip()
        row.update(profile_pdf(pdf))
        out.append(row)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(out[0]))
        writer.writeheader()
        writer.writerows(out)
    print(f"wrote {len(out)} candidates to {OUT}")


if __name__ == "__main__":
    main()
