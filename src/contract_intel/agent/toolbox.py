"""The contract tools, with no agent framework in sight.

One toolbox serves one request. It holds the contracts the request may read and remembers
every clause it has shown, because an answer may cite only what was shown. The Agents SDK
agent and the MCP server are both thin adapters over this class.
"""

from __future__ import annotations

import re
import threading
from collections.abc import Mapping, Sequence
from typing import Any

from contract_intel.domain.models import Clause
from contract_intel.evaluation.gold import normalise_for_match, subtree_span
from contract_intel.generation.context import EvidenceUnit, clause_texts, evidence_unit
from contract_intel.generation.evidence import Retrieve
from contract_intel.ingestion.register import FIELDS
from contract_intel.storage.repository import ContractRepository
from contract_intel.validation.answer_checks import validate_answer

MAX_RESULTS = 8
SEARCH_POOL = 40  # how deep a search looks past units that were already shown
MAX_CLAUSE_CHARS = 6000
MAX_REFERENCE_CHARS = 1500

_REFERENCE = re.compile(
    r"\b(?P<kind>section|clause|article|paragraph|exhibit|schedule|annex|appendix|attachment)s?"
    r"\s+(?P<ref>\d+(?:\.\d+)*(?:\([a-z0-9]{1,4}\))*|[IVXLC]+\b|[A-Z]\b)",
    re.IGNORECASE,
)


class ToolError(ValueError):
    """A request the tools refuse. The message is safe to show to the model."""


class ContractToolbox:
    def __init__(
        self,
        corpus: Mapping[str, Any],
        retrieve: Retrieve,
        register: ContractRepository,
        scope: Sequence[str],
        register_split: str = "dev",
        portfolio: bool = False,
    ) -> None:
        """`portfolio` means the scope is a collection to search, not contracts to compare."""
        unknown = [cid for cid in scope if cid not in corpus]
        if unknown or not scope:
            raise ToolError(f"unknown contracts: {unknown}" if unknown else "empty scope")
        self.scope = tuple(scope)
        self.portfolio = portfolio
        self._corpus, self._retrieve = corpus, retrieve
        self._register, self._split = register, register_split
        self._lock = threading.RLock()
        self.units: list[EvidenceUnit] = []
        self.clause_text: dict[str, str] = {}

    # What has been shown

    def show(self, units: Sequence[EvidenceUnit]) -> None:
        """Record evidence the model has seen, which makes its clauses citable."""
        with self._lock:
            known = {(u.contract_id, u.text) for u in self.units}
            for unit in units:
                if (unit.contract_id, unit.text) in known:
                    continue
                known.add((unit.contract_id, unit.text))
                self.units.append(unit)
                contract = self._corpus[unit.contract_id]
                self.clause_text.update(
                    clause_texts(unit.clause_ids, contract.clauses, contract.text)
                )

    # Tools

    def list_contracts(self) -> list[dict[str, Any]]:
        out = []
        for cid in self.scope:
            contract = self._corpus[cid]
            meta = getattr(contract, "parsed", {}).get("contract", {})
            out.append(
                {
                    "contract_id": cid,
                    "title": meta.get("title", cid),
                    "type": meta.get("contract_type", ""),
                    "clauses": len(contract.clauses),
                }
            )
        return out

    def search_clauses(
        self, query: str, contract_id: str | None = None, limit: int = 5
    ) -> list[dict[str, Any]]:
        """The best matching clauses that have not been shown yet."""
        if not query.strip():
            raise ToolError("the search query is empty")
        limit = max(1, min(limit, MAX_RESULTS))
        targets: list[str | None]
        if contract_id is not None:
            targets = [self._in_scope(contract_id)]
        elif self.portfolio:
            targets = [None]
        else:
            targets = list(self.scope)
        with self._lock:
            shown = {(u.contract_id, u.text) for u in self.units}
            fresh: list[EvidenceUnit] = []
            for target in targets:
                found = 0
                for chunk, _ in self._retrieve(query, SEARCH_POOL, target):
                    if chunk.contract_id not in self.scope or found == limit:
                        continue
                    unit = self._unit(chunk.contract_id, (chunk.char_start, chunk.char_end))
                    if (unit.contract_id, unit.text) in shown:
                        continue
                    fresh.append(unit)
                    found += 1
            self.show(fresh)
        return [self._describe(u) for u in fresh]

    def read_clause(self, clause_id: str) -> dict[str, Any]:
        """One clause in full with its sub-clauses, and the clauses around it."""
        contract, clause = self._clause(clause_id)
        ordered = sorted(contract.clauses, key=lambda c: c.char_start)
        at = next(i for i, c in enumerate(ordered) if c.clause_id == clause_id)
        text = clause_texts([clause_id], contract.clauses, contract.text)[clause_id]
        shown = text[:MAX_CLAUSE_CHARS]
        self._show_clause(clause_id)
        return {
            "clause_id": clause_id,
            "heading": " > ".join(clause.heading_path),
            "pages": [clause.page_start, clause.page_end],
            "text": shown,
            "truncated": len(shown) < len(text),
            "parent": clause.parent_id,
            "children": [c.clause_id for c in ordered if c.parent_id == clause_id],
            "previous": ordered[at - 1].clause_id if at else None,
            "next": ordered[at + 1].clause_id if at + 1 < len(ordered) else None,
        }

    def lookup_definition(self, term: str, contract_id: str | None = None) -> list[dict[str, Any]]:
        """How a contract defines a capitalised term, with the clause that defines it."""
        wanted = term.strip().strip("\"'\u201c\u201d\u2018\u2019").casefold()
        if not wanted:
            raise ToolError("the term is empty")
        targets = [self._in_scope(contract_id)] if contract_id else list(self.scope)
        out = []
        for cid in targets:
            for d in getattr(self._corpus[cid], "parsed", {}).get("definitions", []):
                if d["term"].casefold() not in (wanted, wanted.removesuffix("s"), wanted + "s"):
                    continue
                out.append(
                    {
                        "contract_id": cid,
                        "term": d["term"],
                        "definition": d["definition_text"][:MAX_CLAUSE_CHARS],
                        "clause_id": d["source_clause_id"],
                    }
                )
                self._show_clause(d["source_clause_id"])
        return out

    def follow_references(self, clause_id: str) -> dict[str, Any]:
        """The clauses this clause points to. References that lead nowhere are reported.

        A printed cross-reference can be wrong (docs/LIMITATIONS.md section 7), so nothing
        is guessed: a target either exists in the clause tree or is listed as unresolved.
        """
        contract, clause = self._clause(clause_id)
        text = clause_texts([clause_id], contract.clauses, contract.text)[clause_id]
        by_key = {c.clause_id.split(":", 1)[1].casefold(): c for c in contract.clauses}
        resolved: dict[str, str] = {}
        unresolved: list[str] = []
        for m in _REFERENCE.finditer(text):
            label = " ".join(m.group().split())
            kind, ref = m["kind"].casefold(), m["ref"].casefold()
            target = by_key.get(ref) or by_key.get(f"{kind}{ref}")
            if target is None:
                if label not in unresolved:
                    unresolved.append(label)
            elif target.clause_id != clause.clause_id:
                resolved.setdefault(target.clause_id, label)
        followed = []
        for target_id, label in list(resolved.items())[:MAX_RESULTS]:
            read = self.read_clause(target_id)
            followed.append(
                {
                    "reference": label,
                    "clause_id": target_id,
                    "heading": read["heading"],
                    "text": read["text"][:MAX_REFERENCE_CHARS],
                }
            )
        return {"resolved": followed, "unresolved": unresolved}

    def query_register(self, field: str, operator: str, value: str = "") -> list[dict[str, Any]]:
        """Contracts in scope whose register value for one field matches."""
        if field not in FIELDS:
            raise ToolError(f"unknown field {field!r}; use one of {', '.join(FIELDS)}")
        try:
            rows = self._register.query_register(field, operator, value, self._split)
        except ValueError as err:
            raise ToolError(str(err)) from err
        rows = [r for r in rows if r["contract_id"] in self.scope]
        for r in rows:
            if r["clause_id"]:
                self._show_clause(r["clause_id"])
        return rows

    def check_answer(self, answer: Mapping[str, Any]) -> list[str]:
        """The G0.2 deterministic checks, against exactly the clauses that were shown."""
        named = () if self.portfolio else self.scope
        with self._lock:
            return validate_answer(answer, self.clause_text, named, absence_rule=True)

    def has_quote(self, clause_id: str, quote: str) -> bool:
        """Whether the quote appears in the clause, by the same rule the answer checks use."""
        contract, _ = self._clause(clause_id)
        text = clause_texts([clause_id], contract.clauses, contract.text)[clause_id]
        wanted = normalise_for_match(quote)
        return bool(wanted) and wanted in normalise_for_match(text)

    # Internals

    def _in_scope(self, contract_id: str) -> str:
        if contract_id not in self.scope:
            raise ToolError(
                f"{contract_id} is not part of this request; use {', '.join(self.scope)}"
            )
        return contract_id

    def _clause(self, clause_id: str) -> tuple[Any, Clause]:
        contract = self._corpus[self._in_scope(clause_id.split(":", 1)[0])]
        clause = next((c for c in contract.clauses if c.clause_id == clause_id), None)
        if clause is None:
            raise ToolError(f"there is no clause {clause_id}")
        return contract, clause

    def _show_clause(self, clause_id: str) -> None:
        contract, clause = self._clause(clause_id)
        start, end = subtree_span(clause, list(contract.clauses))
        with self._lock:
            unit = self._unit(clause.contract_id, (start, min(end, start + MAX_CLAUSE_CHARS)))
            self.show([unit])
            self.clause_text.setdefault(clause_id, contract.text[start:end])

    def _unit(self, contract_id: str, span: tuple[int, int]) -> EvidenceUnit:
        contract = self._corpus[contract_id]
        return evidence_unit(
            f"E{len(self.units) + 1}", contract_id, span, contract.text, contract.clauses
        )

    @staticmethod
    def _describe(unit: EvidenceUnit) -> dict[str, Any]:
        return {
            "contract_id": unit.contract_id,
            "clause_ids": list(unit.clause_ids),
            "heading": unit.heading_path,
            "text": unit.text.strip(),
        }
