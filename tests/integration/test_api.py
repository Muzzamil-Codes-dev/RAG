"""/ask for each route and /health, with fake services and a mocked LLM (no network)."""

import json
import logging
import sqlite3
from dataclasses import dataclass
from typing import Any

import pytest
from fastapi.testclient import TestClient

from contract_intel.api.app import create_app
from contract_intel.domain.models import Clause
from contract_intel.providers.base import StructuredResult, Usage
from contract_intel.retrieval.chunking import Chunk
from contract_intel.serving.services import Services
from contract_intel.storage.repository import ContractRepository

TEXTS = {
    "C001": "1. Term. Two years.\n2. Payment. Payable within thirty (30) days.\n",
    "C002": "1. Term. Three years.\n2. Payment. Payable within sixty (60) days.\n",
}


def clause(cid: str, n: str, marker: str, end: str | None) -> Clause:
    text = TEXTS[cid]
    s, e = text.index(marker), (text.index(end) if end else len(text) - 1)
    return Clause(
        clause_id=f"{cid}:{n}", document_id=f"{cid}:base", contract_id=cid, number=n,
        heading=None, heading_path=[n], parent_id=None, level=1, text=text[s:e],
        page_start=1, page_end=1, char_start=s, char_end=e, is_redacted=False,
    )  # fmt: skip


@dataclass
class FakeContract:
    contract_id: str
    text: str
    clauses: list[Clause]


CORPUS = {
    cid: FakeContract(
        cid,
        TEXTS[cid],
        [clause(cid, "1", "1. Term", "2. Payment"), clause(cid, "2", "2. Payment", None)],
    )
    for cid in TEXTS
}


def retrieve(query: str, k: int, contract_id: str | None) -> list[tuple[Chunk, float]]:
    assert contract_id is not None  # contract routes always filter
    out = []
    for i, c in enumerate(reversed(CORPUS[contract_id].clauses)):  # payment clause first
        chunk = Chunk(
            chunk_id=f"{contract_id}:clause:{i:04d}", contract_id=contract_id, text=c.text,
            char_start=c.char_start, char_end=c.char_end, token_count=5, strategy="clause_500",
        )  # fmt: skip
        out.append((chunk, 1.0 - i / 10))
    return out[:k]


def answer(cites: list[tuple[str, str]], text: str) -> dict[str, Any]:
    return {
        "status": "answered",
        "answer": text,
        "claims": [{"text": text, "citations": [{"clause_id": c, "quote": q} for c, q in cites]}],
        "missing_information": "",
    }


class FakeLLM:
    """Answers the answer schema with `reply`, and the portfolio template schema with `template`."""

    model = "fake"

    def __init__(
        self, reply: dict[str, Any] | None = None, template: dict[str, Any] | None = None
    ) -> None:
        self.reply, self.template, self.prompts = reply, template, []

    def generate_structured(
        self, system: str, prompt: str, schema: dict[str, Any], max_tokens: int = 4000
    ) -> StructuredResult:
        self.prompts.append(prompt)
        data = self.template if "fits" in schema["properties"] else self.reply
        return StructuredResult(data, json.dumps(data), Usage(200, 40, 0.0007, 5.0, "fake", "stop"))


def services(llm: FakeLLM) -> Services:
    repo = ContractRepository(sqlite3.connect(":memory:", check_same_thread=False))
    repo.create_schema()
    for cid, law, auto in (
        ("C001", "laws of the State of Delaware", "automatic"),
        ("C002", "laws of Germany", "none"),
    ):
        repo.save_register(
            cid,
            [
                {
                    "field": "governing_law",
                    "value": law,
                    "basis": "stated",
                    "clause_id": f"{cid}:2",
                    "quote": "Payable",
                    "page": 1,
                    "validation": "",
                },
                {
                    "field": "renewal_type",
                    "value": auto,
                    "basis": "stated" if auto != "none" else "derived",
                    "clause_id": f"{cid}:1" if auto != "none" else "",
                    "quote": "Term" if auto != "none" else "",
                    "page": 1,
                    "validation": "",
                },
            ],
        )
    return Services(
        corpus=CORPUS, retrieve=retrieve, generator=llm, system_prompt="system", register=repo,
        portfolio_prompt="portfolio", versions={"git_sha": "test", "config_hash": "h"},
        index_info={"loaded": True, "chunks": 4, "contracts": 2},
    )  # fmt: skip


def client(llm: FakeLLM) -> TestClient:
    return TestClient(create_app(services=services(llm)))


def test_single_route_answers_with_g02_validation() -> None:
    llm = FakeLLM(answer([("C001:2", "within thirty (30) days")], "Within 30 days."))
    with client(llm) as c:
        r = c.post("/ask", json={"question": "When is payment due?", "contract_ids": ["C001"]})
    body = r.json()
    assert r.status_code == 200 and body["route"] == "single" and body["status"] == "answered"
    assert body["evidence_clause_ids"] == ["C001:2", "C001:1"]
    assert body["validation"]["outcome"] == "accepted" and body["retry_used"] is False
    assert body["claims"][0]["citations"][0]["clause_id"] == "C001:2"
    assert set(body["node_latency_ms"]) == {"route", "retrieve", "generate_validate"}


def test_single_route_retries_then_abstains_with_closest_clauses() -> None:
    wrong = answer([("C001:2", "within thirty (30) days")], "Within 45 days.")  # number check fails
    with client(FakeLLM(wrong)) as c:
        body = c.post(
            "/ask", json={"question": "When is payment due?", "contract_ids": ["C001"]}
        ).json()
    assert body["status"] == "insufficient_evidence" and body["abstained"] is True
    assert body["retry_used"] is True and body["validation"]["outcome"] == "abstained_by_validation"
    assert body["validation"]["failures_first_attempt"] == ["number not quoted"]
    assert body["closest_clauses"] == ["C001:2", "C001:1"]


def test_generator_abstention_also_returns_closest_clauses() -> None:
    abstain = {
        "status": "insufficient_evidence",
        "answer": "",
        "claims": [],
        "missing_information": "No termination for convenience is stated.",
    }
    with client(FakeLLM(abstain)) as c:
        body = c.post(
            "/ask", json={"question": "Can it end for convenience?", "contract_ids": ["C001"]}
        ).json()
    assert body["abstained"] is True and body["retry_used"] is False
    assert body["validation"]["outcome"] == "model_abstained"
    assert body["closest_clauses"] == ["C001:2", "C001:1"]
    assert body["clause_headings"]["C001:1"] == "1"


def test_comparison_route_is_one_call_over_evidence_grouped_by_contract() -> None:
    reply = answer(
        [("C001:2", "thirty (30) days"), ("C002:2", "sixty (60) days")],
        "C001: 30 days; C002: 60 days.",
    )
    llm = FakeLLM(reply)
    with client(llm) as c:
        body = c.post(
            "/ask", json={"question": "Compare payment terms.", "contract_ids": ["C001", "C002"]}
        ).json()
    assert body["route"] == "comparison" and body["status"] == "answered"
    assert len(llm.prompts) == 1  # not a fan-out
    assert "## Contract C001" in llm.prompts[0] and "## Contract C002" in llm.prompts[0]
    assert body["evidence_clause_ids"] == ["C001:2", "C001:1", "C002:2", "C002:1"]


def test_portfolio_route_answers_from_the_register_by_template() -> None:
    t = {"fits": True, "field": "renewal_type", "operator": "equals", "value": "automatic"}
    with client(FakeLLM(template=t)) as c:
        body = c.post(
            "/ask", json={"question": "Which contracts renew automatically?", "contract_ids": []}
        ).json()
    assert body["route"] == "portfolio" and body["status"] == "answered"
    assert [r["contract_id"] for r in body["portfolio"]["rows"]] == ["C001"]
    assert body["portfolio"]["split"] == "dev" and body["validation"]["outcome"] == "register"
    assert body["claims"][0]["citations"] == [{"clause_id": "C001:1", "quote": "Term"}]


def test_portfolio_route_without_a_fitting_template_is_insufficient_evidence() -> None:
    t = {"fits": False, "field": "governing_law", "operator": "list", "value": ""}
    with client(FakeLLM(template=t)) as c:
        body = c.post("/ask", json={"question": "What is the weather?", "contract_ids": []}).json()
    assert body["status"] == "insufficient_evidence" and body["portfolio"]["rows"] == []
    assert body["portfolio"]["rejected_template"] == {
        **t,
        "reasons": ["no register query template fits the question"],
    }


def test_rejected_template_reaches_the_json_log(caplog: pytest.LogCaptureFixture) -> None:
    t = {"fits": False, "field": "governing_law", "operator": "list", "value": ""}
    with (
        caplog.at_level(logging.INFO, logger="contract_intel.request"),
        client(FakeLLM(template=t)) as c,
    ):
        c.post("/ask", json={"question": "Which X, and what about the others?", "contract_ids": []})
    [line] = [r.getMessage() for r in caplog.records if r.name == "contract_intel.request"]
    rejected = json.loads(line)["portfolio"]["rejected_template"]
    assert rejected["fits"] is False and rejected["operator"] == "list"
    assert rejected["reasons"] == ["no register query template fits the question"]


@pytest.mark.parametrize("ids", [["C999"], ["C001", "C002", "C003"], ["C001", "C001"]])
def test_unknown_contracts_or_bad_counts_are_422(ids: list[str]) -> None:
    with client(FakeLLM()) as c:
        r = c.post("/ask", json={"question": "Q?", "contract_ids": ids})
    assert r.status_code == 422


def test_health_reports_versions_index_and_register_counts() -> None:
    with client(FakeLLM()) as c:
        body = c.get("/health").json()
    assert body["status"] == "ok" and body["index_loaded"] is True
    assert body["register_rows"] == {"dev": 4} and body["versions"]["git_sha"] == "test"


def test_degraded_start_still_answers_health_and_refuses_ask() -> None:
    def broken() -> Services:
        raise FileNotFoundError("data/parsed missing")

    with TestClient(create_app(loader=broken)) as c:
        health = c.get("/health")
        ask = c.post("/ask", json={"question": "Q?", "contract_ids": []})
    assert health.status_code == 200 and health.json()["status"] == "degraded"
    assert "data/parsed missing" in health.json()["error"]
    assert ask.status_code == 503


def test_request_is_logged_as_json_without_question_or_text(
    caplog: pytest.LogCaptureFixture,
) -> None:
    llm = FakeLLM(answer([("C001:2", "within thirty (30) days")], "Within 30 days."))
    question = "When exactly is payment due under this agreement?"
    with caplog.at_level(logging.INFO, logger="contract_intel.request"), client(llm) as c:
        c.post("/ask", json={"question": question, "contract_ids": ["C001"]})
    [line] = [r.getMessage() for r in caplog.records if r.name == "contract_intel.request"]
    rec = json.loads(line)
    assert rec["route"] == "single" and rec["evidence"][0]["chunk_id"] == "C001:clause:0000"
    assert question not in line and "thirty (30)" not in line and "Within 30 days" not in line


def test_responses_carry_heading_paths_for_cited_closest_and_register_clauses() -> None:
    llm = FakeLLM(answer([("C001:2", "within thirty (30) days")], "Within 30 days."))
    with client(llm) as c:
        single = c.post("/ask", json={"question": "When is payment due?", "contract_ids": ["C001"]})
    assert single.json()["clause_headings"]["C001:2"] == "2"
    wrong = answer([("C001:2", "within thirty (30) days")], "Within 45 days.")
    with client(FakeLLM(wrong)) as c:
        abstained = c.post("/ask", json={"question": "Q?", "contract_ids": ["C001"]}).json()
    assert set(abstained["closest_clauses"]) <= set(abstained["clause_headings"])
    t = {"fits": True, "field": "renewal_type", "operator": "equals", "value": "automatic"}
    with client(FakeLLM(template=t)) as c:
        portfolio = c.post("/ask", json={"question": "Which renew?", "contract_ids": []}).json()
    assert portfolio["clause_headings"] == {"C001:1": "1"}
