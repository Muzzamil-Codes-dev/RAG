"""Contract text and clause tree for retrieval, from the PDFs and the stored parse.

Chunk and clause offsets both index the parser's extracted text (extract_pdf(...).content),
so chunk-to-clause overlap and gold-span hits are computed in one coordinate system.
"""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from contract_intel.domain.models import Clause
from contract_intel.ingestion.extract import ExtractedText, extract_pdf
from contract_intel.ingestion.version import PARSER_VERSION

MANIFEST = Path("data/manifest.csv")
PDF_DIR = Path("data/contracts")
PARSED_DIR = Path("data/parsed")


@dataclass(frozen=True)
class CorpusContract:
    contract_id: str
    content: ExtractedText
    clauses: list[Clause]
    parsed: dict[str, Any]

    @property
    def text(self) -> str:
        return self.content.text


def split_contracts(split: str, manifest: Path = MANIFEST) -> list[str]:
    """dev = non-hold-out contracts, test = hold-outs (CLAUDE.md two-way split rule)."""
    if split not in ("dev", "test"):
        raise ValueError(f"unknown split {split!r}")
    want = "yes" if split == "test" else "no"
    rows = csv.DictReader(manifest.open(encoding="utf-8"))
    return sorted(r["contract_id"] for r in rows if r["holdout"] == want)


def load_contract(
    contract_id: str, pdf_dir: Path = PDF_DIR, parsed_dir: Path = PARSED_DIR
) -> CorpusContract:
    parsed = json.loads((parsed_dir / f"{contract_id}.json").read_text(encoding="utf-8"))
    if parsed.get("parser_version") != PARSER_VERSION:
        raise ValueError(
            f"{contract_id}: parsed with {parsed.get('parser_version')}, current {PARSER_VERSION}"
        )
    content = extract_pdf(pdf_dir / f"{contract_id}.pdf").content
    clauses = [Clause.model_validate(c) for c in parsed["clauses"]]
    if clauses and max(c.char_end for c in clauses) > len(content.text):
        raise ValueError(f"{contract_id}: clause offsets exceed the extracted text")
    return CorpusContract(contract_id, content, clauses, parsed)


def contract_identity(contract_id: str, manifest: Path = MANIFEST) -> tuple[list[str], list[str]]:
    """(titles, party names) from the manifest, for deterministic query normalisation."""

    def values(cell: str | None) -> list[str]:
        return [x for x in (cell or "").split(";") if x.strip()]

    for row in csv.DictReader(manifest.open(encoding="utf-8")):
        if row["contract_id"] == contract_id:
            return values(row.get("title")), values(row.get("party_names"))
    raise KeyError(contract_id)
