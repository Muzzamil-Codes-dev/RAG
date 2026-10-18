"""Write and read contracts, documents, clauses and definitions in SQLite."""

from __future__ import annotations

import json
import sqlite3
from importlib.resources import files
from typing import Any

from contract_intel.domain.models import Clause, Contract, Definition, Document

_SCHEMA = files("contract_intel.storage").joinpath("schema.sql").read_text(encoding="utf-8")


class ContractRepository:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")

    def create_schema(self) -> None:
        self._conn.executescript(_SCHEMA)
        # Registers built before the split column existed are all dev rows.
        cols = {row[1] for row in self._conn.execute("PRAGMA table_info(contract_register)")}
        if "split" not in cols:
            with self._conn:
                self._conn.execute(
                    "ALTER TABLE contract_register ADD COLUMN split TEXT NOT NULL DEFAULT 'dev'"
                )

    def save_contract(
        self,
        contract: Contract,
        documents: list[Document],
        clauses: list[Clause],
        definitions: list[Definition],
    ) -> None:
        """Replace everything stored for this contract in one transaction."""
        with self._conn:
            self._conn.execute(
                "DELETE FROM contracts WHERE contract_id = ?", (contract.contract_id,)
            )
            self._conn.execute(
                "INSERT INTO contracts VALUES (:contract_id, :title, :counterparty,"
                " :contract_type, :source_file, :page_count)",
                contract.model_dump(),
            )
            self._conn.executemany(
                "INSERT INTO documents VALUES (:document_id, :contract_id, :role,"
                " :effective_date, :supersedes)",
                [d.model_dump() for d in documents],
            )
            self._conn.executemany(
                "INSERT INTO clauses VALUES (:clause_id, :document_id, :contract_id, :ordinal,"
                " :number, :heading, :heading_path, :parent_id, :level, :text, :page_start,"
                " :page_end, :char_start, :char_end, :is_redacted, :node_type)",
                [
                    c.model_dump() | {"ordinal": i, "heading_path": json.dumps(c.heading_path)}
                    for i, c in enumerate(clauses)
                ],
            )
            self._conn.executemany(
                "INSERT INTO definitions VALUES (:contract_id, :term, :definition_text,"
                " :source_clause_id)",
                [d.model_dump() for d in definitions],
            )

    def get_contract(self, contract_id: str) -> Contract | None:
        row = self._conn.execute(
            "SELECT * FROM contracts WHERE contract_id = ?", (contract_id,)
        ).fetchone()
        return Contract.model_validate(dict(row)) if row else None

    def get_documents(self, contract_id: str) -> list[Document]:
        rows = self._conn.execute(
            "SELECT * FROM documents WHERE contract_id = ? ORDER BY document_id", (contract_id,)
        )
        return [Document.model_validate(dict(r)) for r in rows]

    def get_clauses(self, contract_id: str) -> list[Clause]:
        rows = self._conn.execute(
            "SELECT * FROM clauses WHERE contract_id = ? ORDER BY ordinal", (contract_id,)
        )
        out = []
        for r in rows:
            d = dict(r)
            d.pop("ordinal")
            d["heading_path"] = json.loads(d["heading_path"])
            d["is_redacted"] = bool(d["is_redacted"])
            out.append(Clause.model_validate(d))
        return out

    def get_definitions(self, contract_id: str) -> list[Definition]:
        rows = self._conn.execute(
            "SELECT contract_id, term, definition_text, source_clause_id FROM definitions"
            " WHERE contract_id = ? ORDER BY rowid",
            (contract_id,),
        )
        return [Definition.model_validate(dict(r)) for r in rows]

    def save_register(
        self,
        contract_id: str,
        rows: list[dict[str, Any]],
        provenance: dict[str, Any] | None = None,
        split: str = "dev",
    ) -> None:
        """Replace the register rows for one contract in one transaction."""
        if split not in ("dev", "holdout"):
            raise ValueError(f"unknown register split {split!r}")
        prov = provenance or {}
        with self._conn:
            self._conn.execute(
                "DELETE FROM contract_register WHERE contract_id = ?", (contract_id,)
            )
            self._conn.executemany(
                "INSERT INTO contract_register (contract_id, field, value, basis, clause_id,"
                " quote, page, validation, model, prompt_sha256, parser_version, extracted_at,"
                " split) VALUES (:contract_id, :field, :value, :basis, :clause_id, :quote,"
                " :page, :validation, :model, :prompt_sha256, :parser_version, :extracted_at,"
                " :split)",
                [
                    {
                        "contract_id": contract_id,
                        **r,
                        "model": prov.get("model"),
                        "prompt_sha256": prov.get("prompt_sha256"),
                        "parser_version": prov.get("parser_version"),
                        "extracted_at": prov.get("extracted_at"),
                        "split": split,
                    }
                    for r in rows
                ],
            )

    def query_register(
        self, field: str, operator: str, value: str, split: str
    ) -> list[dict[str, Any]]:
        """Register rows for one portfolio query template, inside one split only."""
        conditions = {
            "equals": ("lower(value) = lower(?)", (value,)),
            "contains": ("lower(value) LIKE '%' || lower(?) || '%'", (value,)),
            "is_none": ("lower(value) = 'none'", ()),
            "is_unknown": ("lower(value) = 'unknown'", ()),
            "list": ("1 = 1", ()),
        }
        if operator not in conditions:
            raise ValueError(f"unknown register operator {operator!r}")
        cond, extra = conditions[operator]
        sql = (
            "SELECT contract_id, field, value, basis, clause_id, quote, page"
            f" FROM contract_register WHERE split = ? AND field = ? AND {cond}"
            " ORDER BY contract_id"
        )
        return [dict(r) for r in self._conn.execute(sql, (split, field, *extra))]

    def register_counts(self) -> dict[str, int]:
        rows = self._conn.execute(
            "SELECT split, COUNT(*) FROM contract_register GROUP BY split"
        ).fetchall()
        return {r[0]: r[1] for r in rows}

    def get_register(
        self, contract_id: str | None = None, split: str | None = None
    ) -> list[dict[str, Any]]:
        where, args = [], []
        if contract_id is not None:
            where.append("contract_id = ?")
            args.append(contract_id)
        if split is not None:
            where.append("split = ?")
            args.append(split)
        sql = "SELECT * FROM contract_register" + (" WHERE " + " AND ".join(where) if where else "")
        return [dict(r) for r in self._conn.execute(sql + " ORDER BY contract_id, field", args)]
