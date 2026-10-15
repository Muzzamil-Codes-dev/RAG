"""Write data/manifest.csv for the 25 selected CUAD contracts.

Selection was made by hand from data/candidates.csv (scripts/profile_candidates.py)
and a read of each PDF. Rules from CLAUDE.md:
- supply / maintenance / service / outsourcing only (CUAD has no lease category);
- mix of clean and messy formatting;
- together they cover the 7 register fields, with some contracts where a field is absent;
- some with redactions;
- 5 parser hold-outs, spread across types and formatting quality.

Excluded on inspection: contracts split across several PDFs (Cardlytics, Federated, Kubient),
executive employment "service agreements" (WPP, Bicycle, Theravance, ScoutCam) and a
power of attorney filed under Service.

"Absent" means CUAD did not annotate the field. That is not proof the contract lacks it;
confirm against the PDF while labelling.

Usage: uv run python scripts/build_manifest.py
"""

from __future__ import annotations

import csv
from pathlib import Path

CANDIDATES = Path("data/candidates.csv")
OUT = Path("data/manifest.csv")

FIELDS = [
    "counterparty",
    "effective_date",
    "expiry",
    "renewal_type",
    "termination_notice",
    "liability_cap",
    "governing_law",
]

# (filename prefix, hold-out, formatting note). Order fixes contract_id.
SELECTION: list[tuple[str, bool, str]] = [
    # supply
    (
        "FLOTEKINDUSTRIESINCCN",
        False,
        "Clean: numbered clauses with (a)/(i) sub-items; [***] redactions",
    ),
    (
        "ULTRAGENYXPHARMACEUTICALINC",
        False,
        "Medium: 'Article N' headings with 1) sub-items, heavy nbsp; [***] redactions",
    ),
    ("BELLRINGBRANDS", False, "Clean: decimal numbering (6.4) on own lines; [***] redactions"),
    (
        "AgapeAtpCorp",
        False,
        "Messy: lettered recitals, many unnumbered paragraphs, short broken lines",
    ),
    (
        "FUSIONPHARMACEUTICALSINC",
        False,
        "Medium: decimal numbering, (a)/(b) on own lines; [***] redacts notice periods",
    ),
    ("SEASPINEHOLDINGSCORP", False, "Clean: decimal numbering; bare *** redactions"),
    (
        "HEMISPHERX",
        True,
        "Messy: nbsp throughout, 'Page X of 28' footers, legal legends; *** redactions",
    ),
    # maintenance
    (
        "TRIZETTOGROUPINC",
        False,
        "Messy: fixed-width ASCII with deep indentation, i)/ii) items; [*] redactions",
    ),
    ("IMAGEWARESYSTEMSINC", False, "Medium: fixed-width ASCII indentation, short contract"),
    (
        "SPARKLINGSPRINGWATERHOLDINGSLTD",
        False,
        "Medium: fixed-width ASCII, nbsp padding, 'NN. CAPS' headings",
    ),
    ("UAGHINC", True, "Clean: decimal numbering (5.3.) inline with headings; nbsp"),
    ("VERTICALNETINC", False, "Medium: deep nested numbering (6.1.1) with nbsp indentation"),
    ("SPIENERGYCO", False, "Medium: repeated page headers, short lines; [*] redactions"),
    # outsourcing
    ("OASYSMOBILE", False, "Medium: fixed-width ASCII with nbsp; terms spread across Order Forms"),
    ("BNLFINANCIALCORP", True, "Medium: running headers/footers on most pages; nbsp"),
    (
        "FerroglobePlc",
        False,
        "Messy: clause numbers on their own lines (9.5.1.), nbsp, translated drafting",
    ),
    (
        "TRICITYBANKSHARESCORP",
        False,
        "Clean: fixed-width ASCII, consistent numbering, large schedule tables",
    ),
    ("NICELTD", False, "Messy: fixed-width ASCII with heavy nbsp padding, roman sub-items (viii)"),
    (
        "ELANDIAINTERNATIONALINC",
        False,
        "Very messy: [*****] blocks, running headers/footers, numbers on own lines, long schedules",
    ),
    # service
    (
        "TALCOTTRESOLUTIONLIFEINSURANCECO",
        False,
        "Clean: numbered paragraphs with inline headings ('5. Maintenance of Records.')",
    ),
    ("OPERALTD", False, "Medium: decimal numbering on own lines, non-native English drafting"),
    (
        "PAXMEDICA",
        True,
        "Messy: numbers split from text, gaps in numbering (2.2 then 2.4); [***] redactions",
    ),
    (
        "MERITLIFEINSURANCECO",
        False,
        "Clean: numbered paragraphs with (a)-(d) items, 'Page X of 10' headers",
    ),
    ("ABILITYINC", True, "Clean: decimal numbering; spaced [ * * * ] redaction markers"),
    (
        "BLACKSTONEGSOLONG-SHORTCREDITINCOMEFUND",
        False,
        "Medium: transfer-agent form agreement, bullet lists, revision footer",
    ),
]


def main() -> None:
    candidates = list(csv.DictReader(CANDIDATES.open(encoding="utf-8")))

    rows = []
    for i, (prefix, holdout, note) in enumerate(SELECTION, start=1):
        matches = [c for c in candidates if c["filename"].startswith(prefix)]
        if len(matches) != 1:
            raise SystemExit(f"{prefix!r} matched {len(matches)} candidates")
        c = matches[0]
        if "_Part" in c["filename"]:
            raise SystemExit(f"{c['filename']} is one part of a split contract")

        present = [f for f in FIELDS if c[f]]
        absent = [f for f in FIELDS if not c[f]]
        tn = c["termination_notice"]
        tn_basis = {
            "": "",
            "Notice Period To Terminate Renewal": "non_renewal",
            "Termination For Convenience": "convenience",
        }.get(tn, "both")

        rows.append(
            {
                "contract_id": f"C{i:03d}",
                "cuad_filename": c["filename"],
                "contract_type": c["type"],
                "pages": c["pages"],
                "cuad_fields_present": ";".join(present),
                "cuad_fields_absent": ";".join(absent),
                "termination_notice_basis": tn_basis,
                "redactions": "yes" if int(c["redaction_hits"]) > 0 else "no",
                "holdout": "yes" if holdout else "no",
                "formatting_note": note,
                "cuad_path": c["path"],
            }
        )

    if sum(r["holdout"] == "yes" for r in rows) != 5:
        raise SystemExit("expected exactly 5 hold-outs")
    for f in FIELDS:
        if not any(f in r["cuad_fields_present"].split(";") for r in rows):
            raise SystemExit(f"no selected contract covers {f}")

    with OUT.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {len(rows)} contracts to {OUT}")


if __name__ == "__main__":
    main()
