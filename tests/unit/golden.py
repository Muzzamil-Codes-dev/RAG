"""Shared helpers for the parser golden tests (expectations are read from the PDFs)."""

from __future__ import annotations

import re
from functools import cache
from pathlib import Path

from contract_intel.domain.models import Clause
from contract_intel.ingestion.clause_tree import ParseResult, build_clause_tree
from contract_intel.ingestion.extract import ExtractedDocument, extract_pdf

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "contracts"


@cache
def parse(contract_id: str) -> tuple[ExtractedDocument, ParseResult]:
    doc = extract_pdf(FIXTURES / f"{contract_id}.pdf")
    return doc, build_clause_tree(contract_id, doc.content)


def clause(contract_id: str, key: str) -> Clause:
    _, result = parse(contract_id)
    wanted = f"{contract_id}:{key}"
    for c in result.clauses:
        if c.clause_id == wanted:
            return c
    raise AssertionError(f"{wanted} not found")


def squash(text: str) -> str:
    return " ".join(text.split())


def numbered(contract_id: str, style_prefix: str = "") -> list[Clause]:
    _, result = parse(contract_id)
    return [c for c in result.clauses if c.number is not None]


PAGE_NUMBER_LINE = re.compile(r"^\s*(page\s+)?\d{1,3}(\s+of\s+\d+)?\s*$", re.IGNORECASE)
