"""Copy the manifest's PDFs to data/contracts/<contract_id>.pdf for labelling.

Usage: uv run python scripts/copy_contracts.py
"""

from __future__ import annotations

import csv
import shutil
from pathlib import Path

MANIFEST = Path("data/manifest.csv")
DEST = Path("data/contracts")


def main() -> None:
    DEST.mkdir(parents=True, exist_ok=True)
    rows = list(csv.DictReader(MANIFEST.open(encoding="utf-8")))
    for row in rows:
        shutil.copyfile(row["cuad_path"], DEST / f"{row['contract_id']}.pdf")
    print(f"copied {len(rows)} PDFs to {DEST}")


if __name__ == "__main__":
    main()
