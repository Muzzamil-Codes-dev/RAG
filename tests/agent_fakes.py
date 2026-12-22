"""Two tiny contracts and scripted models, shared by the agent tests. No network."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

from agents import Usage as SdkUsage
from agents.testing import ScriptedModel, function_call

from contract_intel.agent.adaptive import AdaptiveAnswerer
from contract_intel.agent.budget import Price, SpendLedger
from contract_intel.agent.researcher import AgentConfig, Researcher
from contract_intel.agent.toolbox import ContractToolbox
from contract_intel.agent.verifier import Verifier
from contract_intel.domain.models import Clause
from contract_intel.providers.base import StructuredResult, Usage
from contract_intel.retrieval.chunking import Chunk
from contract_intel.storage.repository import ContractRepository

SECTIONS = {
    "C001": [
        ("1", "1. Term. The term is two years, subject to Section 3 and Section 9."),
        ("2", "2. Payment. Invoices are payable within thirty (30) days."),
        ("3", "3. Termination. Either party may end this Agreement on ninety (90) days notice."),
    ],
    "C002": [
        ("1", "1. Term. The term is three years."),
        ("2", "2. Payment. Invoices are payable within sixty (60) days."),
    ],
}


@dataclass
class FakeContract:
    contract_id: str
    text: str
    clauses: list[Clause]
    parsed: dict[str, Any] = field(default_factory=dict)


def _contract(cid: str) -> FakeContract:
    text, clauses = "", []
    for number, body in SECTIONS[cid]:
        start = len(text)
        text += body + "\n"
        clauses.append(
            Clause(
                clause_id=f"{cid}:{number}", document_id=f"{cid}:base", contract_id=cid,
                number=number, heading=None, heading_path=[number], parent_id=None, level=1,
                text=body, page_start=1, page_end=1, char_start=start, char_end=start + len(body),
                is_redacted=False,
            )
        )  # fmt: skip
    definition = {"contract_id": cid, "term": "Agreement", "definition_text": "this contract",
                  "source_clause_id": f"{cid}:1"}  # fmt: skip
    return FakeContract(cid, text, clauses, {"definitions": [definition]})


CORPUS = {cid: _contract(cid) for cid in SECTIONS}


def retrieve(query: str, k: int, contract_id: str | None) -> list[tuple[Chunk, float]]:
    """Clauses that share a word with the query first, then the rest in order."""
    words = set(query.lower().split())
    clauses = [c for cid in ([contract_id] if contract_id else CORPUS) for c in CORPUS[cid].clauses]
    clauses.sort(key=lambda c: -len(words & set(c.text.lower().replace(".", "").split())))
    return [
        (
            Chunk(
                chunk_id=c.clause_id, contract_id=c.contract_id, text=c.text,
                char_start=c.char_start, char_end=c.char_end, token_count=9, strategy="clause",
            ),
            1.0,
        )
        for c in clauses[:k]
    ]  # fmt: skip


def register(rows: dict[str, dict[str, str]] | None = None) -> ContractRepository:
    repo = ContractRepository(sqlite3.connect(":memory:", check_same_thread=False))
    repo.create_schema()
    for cid, values in (rows or {}).items():
        repo.save_register(
            cid,
            [
                {
                    "field": name, "value": value, "basis": "stated", "page": 1, "validation": "",
                    "clause_id": "" if value == "none" else f"{cid}:1",
                    "quote": "" if value == "none" else "The term is",
                }
                for name, value in values.items()
            ],
        )  # fmt: skip
    return repo


def toolbox(*scope: str, portfolio: bool = False) -> ContractToolbox:
    return ContractToolbox(CORPUS, retrieve, register(), scope or ("C001",), portfolio=portfolio)


def answer(clause_id: str, quote: str, text: str, status: str = "answered") -> dict[str, Any]:
    return {
        "status": status,
        "answer": text,
        "claims": [{"text": text, "citations": [{"clause_id": clause_id, "quote": quote}]}],
        "missing_information": "",
    }


NOTICE = answer("C001:3", "ninety (90) days notice", "Ninety (90) days notice is needed.")
PAYMENT = answer("C001:2", "within thirty (30) days", "Payment is due within thirty (30) days.")
NO_ANSWER = {"status": "insufficient_evidence", "answer": "", "claims": [],
             "missing_information": "No cap was found."}  # fmt: skip


class Replies:
    """An LLMProvider that returns the given objects in order. An exception is raised."""

    model = "fake"

    def __init__(self, *replies: dict[str, Any] | Exception) -> None:
        self.replies, self.prompts = list(replies), []

    def generate_structured(
        self, system: str, prompt: str, schema: dict[str, Any], max_tokens: int = 4000
    ) -> StructuredResult:
        self.prompts.append(prompt)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return StructuredResult(reply, json.dumps(reply), Usage(100, 20, 0.001, 1, "fake", "stop"))


def verdict(issue: str = "none", *better: str) -> dict[str, Any]:
    return {"issue": issue, "reason": "because", "better_clause_ids": list(better)}


def scripted(*calls: tuple[str, dict[str, Any]]) -> ScriptedModel:
    """An agent model that makes these tool calls, one per turn."""
    usage = SdkUsage(requests=1, input_tokens=1000, output_tokens=100, total_tokens=1100)
    return ScriptedModel(
        [[function_call(name, args, call_id=f"call_{i}")] for i, (name, args) in enumerate(calls)],
        default_usage=usage,
    )


def submit(data: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return ("submit_answer", {"answer": data})


def adaptive(
    model: ScriptedModel,
    verdicts: Sequence[dict[str, Any] | Exception],
    limit_usd: float = 1.0,
    max_usd: float = 0.5,
    max_turns: int = 6,
    conclude: bool = False,
) -> tuple[AdaptiveAnswerer, Replies, SpendLedger]:
    ledger, judge = SpendLedger(limit_usd), Replies(*verdicts)
    cfg = AgentConfig(
        "fake", Price(2.0, 8.0, 0.5), max_usd=max_usd, max_turns=max_turns, conclude=conclude
    )
    return AdaptiveAnswerer(Verifier(judge), Researcher(cfg, ledger, model)), judge, ledger
