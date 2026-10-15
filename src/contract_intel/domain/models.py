"""Core records: a contract, its documents, the clause tree and defined terms.

Clause IDs are stable only within a parser_version and unchanged source PDF:
"<contract_id>:<numbering key>" for numbered
clauses (e.g. "C014:14.2", "C014:14.2(a)") and "<contract_id>:p<NNNN>" for unnumbered
paragraphs, where NNNN is the paragraph's ordinal among unnumbered paragraphs.
"""

from __future__ import annotations

from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, model_validator

DocumentRole = Literal["base", "amendment", "schedule"]
NodeType = Literal["clause", "paragraph", "table"]


def numbered_clause_id(contract_id: str, key: str) -> str:
    return f"{contract_id}:{''.join(key.split())}"


def paragraph_clause_id(contract_id: str, ordinal: int) -> str:
    return f"{contract_id}:p{ordinal:04d}"


class _Record(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class Contract(_Record):
    contract_id: str
    title: str
    counterparty: str | None
    contract_type: str
    source_file: str
    page_count: int


class Document(_Record):
    document_id: str
    contract_id: str
    role: DocumentRole
    effective_date: str | None = None
    supersedes: str | None = None


class Clause(_Record):
    clause_id: str
    document_id: str
    contract_id: str
    number: str | None
    heading: str | None
    heading_path: list[str]
    parent_id: str | None
    level: int
    text: str
    page_start: int
    page_end: int
    char_start: int
    char_end: int
    is_redacted: bool
    node_type: NodeType = "clause"  # paragraph = unnumbered text; table = rendered rows

    @model_validator(mode="after")
    def _check_spans(self) -> Self:
        if not self.clause_id.startswith(f"{self.contract_id}:"):
            raise ValueError(f"{self.clause_id} does not belong to {self.contract_id}")
        if self.page_end < self.page_start:
            raise ValueError("page_end before page_start")
        if self.char_end < self.char_start:
            raise ValueError("char_end before char_start")
        return self


class Definition(_Record):
    contract_id: str
    term: str
    definition_text: str
    source_clause_id: str
