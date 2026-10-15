"""Parse one contract PDF into domain records plus the stats the parse report needs."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from contract_intel.domain.models import Clause, Contract, Definition, Document
from contract_intel.ingestion.clause_tree import build_clause_tree
from contract_intel.ingestion.definitions import extract_definitions
from contract_intel.ingestion.extract import ExtractedDocument, extract_pdf
from contract_intel.ingestion.version import PARSER_VERSION
from contract_intel.storage.repository import ContractRepository

_TITLE_SEARCH_LINES = 15
_TITLE_MAX_WORDS = 12


@dataclass
class ParsedContract:
    contract: Contract
    documents: list[Document]
    clauses: list[Clause]
    definitions: list[Definition]
    styles: Counter[str]
    warnings: list[str]
    table_pages: list[int]
    removed: Counter[str] = field(default_factory=Counter)

    parser_version: str = PARSER_VERSION

    @property
    def numbered_share(self) -> float:
        total = sum(len(c.text) for c in self.clauses)
        numbered = sum(len(c.text) for c in self.clauses if c.number is not None)
        return numbered / total if total else 0.0

    @property
    def redacted_clauses(self) -> int:
        return sum(c.is_redacted for c in self.clauses)

    def stats(self) -> dict[str, Any]:
        return {
            "max_clause_length": max((len(c.text) for c in self.clauses), default=0),
            "long_clauses": [
                {
                    "clause_id": c.clause_id,
                    "length": len(c.text),
                    "page_start": c.page_start,
                    "page_end": c.page_end,
                }
                for c in self.clauses
                if len(c.text) > 4000
            ],
            "clauses": len(self.clauses),
            "numbered_clauses": sum(c.number is not None for c in self.clauses),
            "numbered_share": round(self.numbered_share, 3),
            "styles": dict(self.styles.most_common()),
            "definitions": len(self.definitions),
            "redacted_clauses": self.redacted_clauses,
            "table_pages": self.table_pages,
            "removed_lines": dict(self.removed),
            "warnings": self.warnings,
        }

    def to_json(self) -> dict[str, Any]:
        return {
            "parser_version": self.parser_version,
            "contract": self.contract.model_dump(),
            "documents": [d.model_dump() for d in self.documents],
            "clauses": [c.model_dump() for c in self.clauses],
            "definitions": [d.model_dump() for d in self.definitions],
            "stats": self.stats(),
        }

    def save(self, repo: ContractRepository) -> None:
        repo.save_contract(self.contract, self.documents, self.clauses, self.definitions)


def _title(doc: ExtractedDocument, fallback: str) -> str:
    for pl in doc.content.lines[:_TITLE_SEARCH_LINES]:
        text = pl.line.text.strip()
        if "agreement" in text.lower() and len(text.split()) <= _TITLE_MAX_WORDS:
            return text
    return fallback


def parse_contract(contract_id: str, pdf: Path, contract_type: str) -> ParsedContract:
    doc = extract_pdf(pdf)
    tree = build_clause_tree(contract_id, doc.content)
    contract = Contract(
        contract_id=contract_id,
        title=_title(doc, pdf.stem),
        counterparty=None,  # filled by the contract register step, not the parser
        contract_type=contract_type,
        source_file=pdf.name,
        page_count=len(doc.pages),
    )
    document = Document(document_id=f"{contract_id}:base", contract_id=contract_id, role="base")
    return ParsedContract(
        contract=contract,
        documents=[document],
        clauses=tree.clauses,
        definitions=extract_definitions(tree.clauses),
        styles=tree.styles,
        warnings=tree.warnings,
        table_pages=doc.table_pages,
        removed=Counter(r.reason for r in doc.removed),
    )
